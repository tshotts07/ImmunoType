"""External validation on Hao 2021 PBMC (GSE164378, 3' data).

Follows "External Validation Plan: Hao 2021 PBMC (2026-12-23)" in
docs/research_log.md, plus the PBMC3K control added before any Hao results.

Order: control -> main day 0 test -> all time points -> rescaling (day 0).
The script stops after the control if control (a) does not reproduce nb05.
Nothing is refitted.

Run scripts/download_hao.py and scripts/build_hao_dataset.py first, then:
  python scripts/run_hao_external_validation.py [--out FOLDER]

Results go to results/hao2021/ (not tracked by git: it holds per-cell
predictions). At the end, the score tables are compared with the tracked ones
in external_validation/scores/.
"""
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # same as nb05 cell 1

import argparse
import json
import platform
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import scanpy as sc
import scipy.sparse as sp
import sklearn
import xgboost

import joblib
import torch
import torch.nn as nn
torch.set_num_threads(1)
_ = torch.zeros(1) + torch.zeros(1)  # same thread-pool workaround as nb05 cell 1

from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split

from hao_common import (
    ALIAS, HAO_CONTENT_SHA256, HAO_H5AD, HAO_TO_OURS, LABEL_MAP, MODELS, PLAN_COUNTS, REPO,
    RESULTS, SUBTYPES, TRACKED_SCORES, UNSCORED, check, content_sha256, display_path,
    report_comparison, sha256,
)

OUT = RESULTS  # changed by --out

PBMC3K_RAW = REPO / "data/raw/pbmc3k/pbmc3k_raw.h5ad"
PBMC3K_RAW_SHA256 = "89a96f1beaa2dd83a687666d3f19a4513ac27a2a2d12581fcd77afed7ea653a1"

# Files built by the notebooks, with their checksums in the logged run. A rebuilt
# copy can hold the same contents in different bytes, so a different checksum is
# only reported. Control (a) decides whether the models are the same.
LOGGED_SHA256 = {
    REPO / "models/gene_names.pkl": "118ba634936dbf0f413afdb0060114443716d527493fa1f24167b8456fc3d75d",
    REPO / "models/label_encoder.pkl": "6ca9ce68219ce065b810aa6e52fe92d8c629fc9fd0a244fcf8ec101ed1ae0f6b",
    REPO / "models/logreg_tuned_pipeline.pkl": "96867e648a73e4d5a410a1e4ddf842072b2d34bfc05eb11e265bb24421fade73",
    REPO / "models/pytorch_nn.pt": "6a155e3ccf9c5698d1762582b1e7bfd4f54dc0c1116b38ea92600457d4c11666",
    REPO / "models/random_forest.pkl": "706a703d09f52c639be94dcea17b0cd42dca50a4022353f601546c2bf07fe149",
    REPO / "models/xgboost.pkl": "473a710b686d57f05a5155dc8b7fc34ba7b8475fd781bbc2060ca3119ed04d7f",
    REPO / "models/X_train_unscaled.npy": "9c29f204add690eaa0157161fe88265438f180f8189abab756eb5245c127967e",
    REPO / "models/y_train_encoded.npy": "ae1c188787f7112aae28262949c8f7693555aaff421516b7fcf338f3f3eb6e23",
    REPO / "data/processed/pbmc3k_clustered_annotated.h5ad": "5f98b78e2b2e8ceeb543a1865c01a962bedc5324fb50449c24003c8ea9905422",
}

# nb05 cell 38: accuracy, macro F1, weighted F1 (6 decimals, as printed)
NB05_SCORES = {
    "Logistic Regression": (0.973435, 0.964592, 0.973400),
    "PyTorch NN": (0.954459, 0.941083, 0.954014),
    "XGBoost": (0.963947, 0.897040, 0.963390),
    "Random Forest": (0.963947, 0.879962, 0.962238),
}
# Values written in the plan for prediction 2
PBMC3K_MACRO_F1 = {
    "Logistic Regression": 0.9646, "PyTorch NN": 0.9411,
    "XGBoost": 0.8970, "Random Forest": 0.8800,
}

# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------
class PBMCFeedforwardNN(nn.Module):
    """Copied from nb05 cell 24."""

    def __init__(self, input_dim, num_classes, hidden_dims=(256, 64), dropout=0.4):
        super().__init__()
        layers = []
        prev_dim = input_dim
        for hidden_dim in hidden_dims:
            layers += [
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
            ]
            prev_dim = hidden_dim
        layers.append(nn.Linear(prev_dim, num_classes))
        self.network = nn.Sequential(*layers)

    def forward(self, x):
        return self.network(x)


class SavedModels:
    def __init__(self):
        models = REPO / "models"
        self.genes = list(joblib.load(models / "gene_names.pkl"))
        self.encoder = joblib.load(models / "label_encoder.pkl")
        self.classes = list(self.encoder.classes_)
        self.logreg = joblib.load(models / "logreg_tuned_pipeline.pkl")
        self.scaler = self.logreg.named_steps["scaler"]  # the training scaler
        self.rf = joblib.load(models / "random_forest.pkl")
        self.rf.n_jobs = 1  # execution only: fixed summation order across trees
        self.xgb = joblib.load(models / "xgboost.pkl")

        saved = torch.load(models / "pytorch_nn.pt", map_location="cpu", weights_only=True)
        self.nn = PBMCFeedforwardNN(**saved["architecture"])
        self.nn.load_state_dict(saved["state_dict"])
        self.nn.eval()

        check(len(self.genes) == 2000 and len(set(self.genes)) == 2000, "model gene list is not 2,000 unique genes")
        check(set(self.classes) == set(LABEL_MAP), "label encoder classes differ from the label map")
        check(list(self.logreg.classes_) == self.classes, "Logistic Regression class order differs")
        check(list(self.rf.classes_) == self.classes, "Random Forest class order differs")
        check(list(self.xgb.classes_) == list(range(8)), "XGBoost classes are not 0 to 7")

    def predict(self, X, chunk=20000):
        """Predict from UNSCALED log1p values (cells x 2,000 genes, float32, dense).

        Logistic Regression scales inside its pipeline; the NN gets the
        training scaler here; the tree models use the unscaled values.
        """
        check(X.dtype == np.float32 and X.shape[1] == 2000 and np.isfinite(X).all(), "bad model input")
        parts = {m: [] for m in MODELS}
        for start in range(0, X.shape[0], chunk):
            block = X[start:start + chunk]
            parts["Logistic Regression"].append(self.logreg.predict(block))
            parts["Random Forest"].append(self.rf.predict(block))
            parts["XGBoost"].append(self.encoder.inverse_transform(self.xgb.predict(block)))
            scaled = torch.tensor(self.scaler.transform(block), dtype=torch.float32)
            with torch.no_grad():
                encoded = self.nn(scaled).argmax(dim=1).numpy()
            parts["PyTorch NN"].append(self.encoder.inverse_transform(encoded))
        return {m: np.concatenate(p).astype(str) for m, p in parts.items()}


# --------------------------------------------------------------------------
# Preprocessing (plan steps 3 to 6)
# --------------------------------------------------------------------------
def external_pipeline(counts, genes, saved):
    """Raw counts over the shared genes -> unscaled 2,000-gene model input.

    `genes` names the columns of `counts` with our (PBMC3K) symbols.
    Returns the matrix in gene_names.pkl order and a mask of filled genes.
    """
    genes = pd.Index(genes)
    check(genes.is_unique and counts.shape[1] == len(genes), "gene names do not match the count matrix")
    data = ad.AnnData(X=sp.csr_matrix(counts, dtype=np.float32, copy=True))
    sc.pp.normalize_total(data, target_sum=1e4)
    sc.pp.log1p(data)

    position = genes.get_indexer(saved.genes)
    missing = position < 0
    X = np.empty((data.n_obs, len(saved.genes)), dtype=np.float32)
    X[:, ~missing] = data.X[:, position[~missing]].toarray()
    X[:, missing] = saved.scaler.mean_[missing].astype(np.float32)  # training mean, log1p scale
    return X, missing


def check_filled(name, X, filled, saved):
    """Filled columns must equal the training mean and scale to about 0.

    The mean is recomputed from nb05's saved training matrix, not read from
    the scaler that was used to fill.
    """
    if not filled.any():
        return
    train_mean = np.load(REPO / "models/X_train_unscaled.npy").mean(axis=0, dtype=np.float64)
    error = np.abs(X[:, filled] - train_mean[filled]).max()
    z = np.abs((X[:, filled] - saved.scaler.mean_[filled]) / saved.scaler.scale_[filled]).max()
    check(error < 1e-6 and z < 1e-4, f"{name}: filled genes are not the training mean (error {error:.3g}, scaled {z:.3g})")
    print(f"{name}: {int(filled.sum())} filled genes equal the training mean")


def rescale_with_hao(X, missing, saved):
    """Standardize by Hao's own mean and SD, then return to the training scale.

    X must be every day 0 cell, scored or not; no labels are used. The training
    scaler turns the result back into the Hao z-scores for Logistic Regression
    and the NN. Missing and zero-variance genes are set to the training mean.
    """
    mean = X.mean(axis=0, dtype=np.float64)
    sd = X.std(axis=0, dtype=np.float64)  # ddof=0, as in StandardScaler
    fill = missing | (X.max(axis=0) == X.min(axis=0))
    sd[fill] = 1.0
    out = np.empty_like(X)
    for start in range(0, X.shape[0], 20000):
        z = (X[start:start + 20000] - mean) / sd
        z[:, fill] = 0.0
        out[start:start + 20000] = z * saved.scaler.scale_ + saved.scaler.mean_
    return out, fill


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
def score(y_true, y_pred, classes):
    """Overall scores, per-class scores and the confusion matrix (all 8 classes)."""
    p, r, f, n = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
    overall = {"n_cells": len(y_true), "accuracy": accuracy_score(y_true, y_pred), "macro_f1": f.mean()}
    per_class = pd.DataFrame({"class": classes, "precision": p, "recall": r, "f1": f, "n_cells": n})
    matrix = pd.DataFrame(confusion_matrix(y_true, y_pred, labels=classes), index=classes, columns=classes)
    return overall, per_class, matrix.rename_axis("true")


def call_table(labels, y_pred, wanted, classes):
    """For each Hao label: number of cells called each class."""
    table = pd.crosstab(pd.Series(labels, name="hao_label"), pd.Series(y_pred, name="predicted"))
    return table.reindex(index=wanted, columns=classes, fill_value=0)


def evaluate(name, obs, preds, classes):
    """Save every planned result for one analysis. obs and preds are row-aligned."""
    folder = OUT / name
    folder.mkdir()
    labels = obs["celltype.l2"].to_numpy()
    donors = obs["donor"].to_numpy()
    truth = obs["true_class"].to_numpy()
    scored = obs["scored"].to_numpy()

    overall_rows, class_rows, matrices = [], [], []
    donor_rows, donor_class_rows, donor_matrices = [], [], []
    subtype_rows, unscored_rows = [], []
    for model in MODELS:
        y_pred = preds[model]
        overall, per_class, matrix = score(truth[scored], y_pred[scored], classes)
        overall_rows.append({"model": model, **overall})
        class_rows.append(per_class.assign(model=model))
        matrices.append(matrix.reset_index().assign(model=model))

        for donor in sorted(set(donors)):
            keep = scored & (donors == donor)
            overall, per_class, matrix = score(truth[keep], y_pred[keep], classes)
            donor_rows.append({"model": model, "donor": donor, **overall})
            donor_class_rows.append(per_class.assign(model=model, donor=donor))
            donor_matrices.append(matrix.reset_index().assign(model=model, donor=donor))

        calls = call_table(labels, y_pred, SUBTYPES, classes)
        for subtype in SUBTYPES:
            n = int(calls.loc[subtype].sum())
            target = HAO_TO_OURS[subtype]
            subtype_rows.append({
                "model": model, "subtype": subtype, "our_class": target, "n_cells": n,
                "recall": calls.loc[subtype, target] / n,
                "most_common_call": calls.loc[subtype].idxmax(), **calls.loc[subtype].to_dict(),
            })
        unscored_rows.append(call_table(labels, y_pred, UNSCORED, classes).reset_index().assign(model=model))

    scores = pd.DataFrame(overall_rows)
    subtypes = pd.DataFrame(subtype_rows)
    scores.to_csv(folder / "scores.csv", index=False)
    pd.concat(class_rows).to_csv(folder / "per_class.csv", index=False)
    pd.concat(matrices).to_csv(folder / "confusion_matrices.csv", index=False)
    pd.DataFrame(donor_rows).to_csv(folder / "per_donor_scores.csv", index=False)
    pd.concat(donor_class_rows).to_csv(folder / "per_donor_per_class.csv", index=False)
    pd.concat(donor_matrices).to_csv(folder / "per_donor_confusion_matrices.csv", index=False)
    subtypes.to_csv(folder / "subtypes.csv", index=False)
    pd.concat(unscored_rows).to_csv(folder / "unscored_label_calls.csv", index=False)
    print(f"\n=== {name} ===\n{scores.to_string(index=False)}")
    return scores, subtypes


def save_cell_predictions(name, obs, preds):
    table = obs[["donor", "time", "celltype.l2", "true_class", "scored"]].copy()
    for model in MODELS:
        table[f"pred_{model}"] = preds[model]
    table.to_csv(OUT / f"{name}_cell_predictions.csv.gz", index_label="barcode")


# --------------------------------------------------------------------------
# Control: the 527 PBMC3K test cells through the external pipeline
# --------------------------------------------------------------------------
def run_control(saved, alias, matched_genes):
    adata = ad.read_h5ad(REPO / "data/processed/pbmc3k_clustered_annotated.h5ad")
    y = adata.obs["cell_type"].astype(str).to_numpy()
    all_genes = list(adata.raw.var_names)
    check(all_genes == list(alias["our_symbol"]), "alias table genes differ from adata.raw")

    # Same split as nb05 cell 4
    idx_train, idx_test, y_train, y_test = train_test_split(
        np.arange(adata.n_obs), y, test_size=0.20, random_state=42, stratify=y)
    check(len(idx_test) == 527, "test split is not 527 cells")
    model_columns = adata.raw.var_names.get_indexer(saved.genes)
    check((model_columns >= 0).all(), "a model gene is absent from adata.raw")
    nb05_train = adata.raw.X[idx_train][:, model_columns].toarray()
    check(np.array_equal(nb05_train, np.load(REPO / "models/X_train_unscaled.npy")), "training split differs from nb05")
    check(np.array_equal(saved.encoder.transform(y_train), np.load(REPO / "models/y_train_encoded.npy")), "training labels differ from nb05")
    nb05_test = adata.raw.X[idx_test][:, model_columns].toarray()

    # Raw counts for the test cells, genes in alias-table order (matched by Ensembl ID)
    raw = ad.read_h5ad(PBMC3K_RAW)
    cells = raw.obs_names.get_indexer(adata.obs_names[idx_test])
    columns = pd.Index(raw.var["gene_ids"]).get_indexer(alias["our_ensembl"])
    check((cells >= 0).all() and (columns >= 0).all(), "PBMC3K raw counts are incomplete")
    counts = sp.csr_matrix(raw.X)[cells][:, columns]

    X_a, filled_a = external_pipeline(counts, all_genes, saved)
    keep = pd.Index(all_genes).get_indexer(matched_genes)
    check((keep >= 0).all(), "a matched gene is absent from PBMC3K")
    X_b, filled_b = external_pipeline(counts[:, keep], matched_genes, saved)
    check(filled_a.sum() == 0 and filled_b.sum() == 23, "unexpected number of filled genes in the control")
    check_filled("control (b)", X_b, filled_b, saved)

    folder = OUT / "control_pbmc3k"
    folder.mkdir()
    preds = {"a_all_13692_genes": saved.predict(X_a), "b_matched_13437_genes": saved.predict(X_b)}
    rows, class_rows, matrices = [], [], []
    cell_table = pd.DataFrame({"true_class": y_test}, index=adata.obs_names[idx_test])
    for version, by_model in preds.items():
        for model in MODELS:
            overall, per_class, matrix = score(y_test, by_model[model], saved.classes)
            rows.append({
                "version": version, "model": model, **overall,
                "weighted_f1": f1_score(y_test, by_model[model], average="weighted"),
                "calls_changed_from_a": int((by_model[model] != preds["a_all_13692_genes"][model]).sum()),
            })
            class_rows.append(per_class.assign(version=version, model=model))
            matrices.append(matrix.reset_index().assign(version=version, model=model))
            cell_table[f"{version}|{model}"] = by_model[model]
    scores = pd.DataFrame(rows)
    scores.to_csv(folder / "scores.csv", index=False)
    pd.concat(class_rows).to_csv(folder / "per_class.csv", index=False)
    pd.concat(matrices).to_csv(folder / "confusion_matrices.csv", index=False)
    cell_table.to_csv(folder / "cell_predictions.csv", index_label="barcode")
    print(f"\n=== control ===\n{scores.to_string(index=False)}")

    failures = []
    if not np.array_equal(X_a, nb05_test):
        failures.append(f"model input differs from nb05 (max {np.abs(X_a - nb05_test).max():.3g})")
    version_a = scores[scores["version"] == "a_all_13692_genes"].set_index("model")
    for model, expected in NB05_SCORES.items():
        found = tuple(round(float(version_a.loc[model, c]), 6) for c in ("accuracy", "macro_f1", "weighted_f1"))
        if found != expected:
            failures.append(f"{model}: found {found}, nb05 has {expected}")
    check(not failures, "control (a) does not reproduce nb05. No Hao predictions made.\n  " + "\n  ".join(failures))
    print("Control (a) reproduces nb05. Continuing to Hao.")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    global OUT
    parser = argparse.ArgumentParser(description="External validation on Hao 2021 PBMC (GSE164378, 3' data).")
    parser.add_argument("--out", type=Path, default=RESULTS, help="new folder for the results")
    OUT = parser.parse_args().out.resolve()

    check(not OUT.exists(), f"{display_path(OUT)} already exists; results are never overwritten")
    for path in [*LOGGED_SHA256, PBMC3K_RAW, HAO_H5AD, ALIAS]:
        check(path.exists(), f"{display_path(path)} not found; see the run order in scripts/hao_common.py")
    check(sha256(PBMC3K_RAW) == PBMC3K_RAW_SHA256, "checksum differs: pbmc3k_raw.h5ad")
    found_sha256 = {path: sha256(path) for path in LOGGED_SHA256}
    for path, found in found_sha256.items():
        if found != LOGGED_SHA256[path]:
            print(f"NOTE: {display_path(path)} is not byte-identical to the logged run; control (a) will test the models")

    saved = SavedModels()
    alias = pd.read_csv(ALIAS, keep_default_na=False)
    matched = alias[alias["status"] != "missing"]
    missing_model_genes = [g for g in saved.genes if g not in set(matched["our_symbol"])]
    check(len(alias) == 13692 and len(matched) == 13437, "alias table counts differ from the log")
    check(len(missing_model_genes) == 23, "number of missing model genes is not 23")

    hao = ad.read_h5ad(HAO_H5AD)
    check(content_sha256(hao) == HAO_CONTENT_SHA256, "matched Hao dataset contents differ from the logged run")
    check(list(hao.var_names) == list(matched["our_symbol"]), "Hao gene order differs from the alias table")
    obs = hao.obs.copy()
    for column in ("donor", "time", "celltype.l2"):
        obs[column] = obs[column].astype(str)
    check(set(obs["celltype.l2"]) == set(HAO_TO_OURS) | set(UNSCORED), "Hao labels differ from the label map")
    obs["true_class"] = obs["celltype.l2"].map(HAO_TO_OURS).fillna("not scored")
    obs["scored"] = obs["celltype.l2"].isin(HAO_TO_OURS)
    day0 = (obs["time"] == "0").to_numpy()
    check(set(obs["time"]) == {"0", "2", "7"} and obs["donor"].nunique() == 8, "unexpected donors or time points")
    check(len(obs) == 161764 and day0.sum() == 53364, "cell counts differ from the plan")
    for ours, (n_day0, n_all) in PLAN_COUNTS.items():
        is_class = (obs["true_class"] == ours).to_numpy()
        check(is_class[day0].sum() == n_day0 and is_class.sum() == n_all, f"{ours} counts differ from the plan")

    OUT.mkdir(parents=True)
    (OUT / "run_info.json").write_text(json.dumps({
        "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
        "scanpy": sc.__version__, "anndata": ad.__version__, "sklearn": sklearn.__version__,
        "xgboost": xgboost.__version__, "torch": torch.__version__,
        "script_sha256": sha256(Path(__file__)),
        "input_sha256": {display_path(p): h for p, h in {**found_sha256, PBMC3K_RAW: PBMC3K_RAW_SHA256}.items()},
        "hao_content_sha256": HAO_CONTENT_SHA256,
        "model_genes_filled_with_training_mean": missing_model_genes,
    }, indent=2))

    # 1. Control (exits here if (a) does not reproduce nb05)
    run_control(saved, alias, list(hao.var_names))

    # 2. Main test: day 0
    X_day0, filled = external_pipeline(hao.X[day0], hao.var_names, saved)
    check([g for g, f in zip(saved.genes, filled) if f] == missing_model_genes, "filled genes differ from the alias table")
    check_filled("main day 0", X_day0, filled, saved)
    preds_day0 = saved.predict(X_day0)
    obs_day0 = obs[day0]
    save_cell_predictions("main_day0", obs_day0, preds_day0)
    main_scores, main_subtypes = evaluate("main_day0", obs_day0, preds_day0, saved.classes)

    # Planned predictions 1 and 2 (prediction 3 is descriptive: see per_class.csv)
    macro = main_scores.set_index("model")["macro_f1"]
    naive = main_subtypes[main_subtypes["subtype"] == "CD8 Naive"].set_index("model")["most_common_call"]
    verdicts = pd.DataFrame([{
        "model": m,
        "p1_cd8_naive_most_common_call": naive[m], "p1_supported": naive[m] == "CD4 T cells",
        "p2_day0_macro_f1": macro[m], "p2_pbmc3k_macro_f1": PBMC3K_MACRO_F1[m],
        "p2_supported": macro[m] < PBMC3K_MACRO_F1[m],
    } for m in MODELS])
    verdicts.to_csv(OUT / "planned_predictions.csv", index=False)
    print(f"\n{verdicts.to_string(index=False)}")

    # 3. Secondary: all time points (day 0 calls are reused; each cell is independent)
    X_later, filled_later = external_pipeline(hao.X[~day0], hao.var_names, saved)
    check_filled("later time points", X_later, filled_later, saved)
    preds_later = saved.predict(X_later)
    del X_later
    preds_all = {}
    for model in MODELS:
        merged = np.empty(len(obs), dtype=object)
        merged[day0] = preds_day0[model]
        merged[~day0] = preds_later[model]
        preds_all[model] = merged.astype(str)
    save_cell_predictions("all_time_points", obs, preds_all)
    evaluate("all_time_points", obs, preds_all, saved.classes)

    # 4. Secondary: rescale with Hao's own mean and SD (all day 0 cells, no labels)
    X_rescaled, filled = rescale_with_hao(X_day0, filled, saved)
    check(filled.sum() == 24, "rescaling should set 24 genes to the training mean (23 missing plus PDE4C)")
    check_filled("rescaled day 0", X_rescaled, filled, saved)
    preds_rescaled = saved.predict(X_rescaled)
    save_cell_predictions("rescaled_day0", obs_day0, preds_rescaled)
    evaluate("rescaled_day0", obs_day0, preds_rescaled, saved.classes)
    pd.Series([g for g, f in zip(saved.genes, filled) if f], name="gene").to_csv(
        OUT / "rescaled_day0" / "genes_set_to_training_mean.csv", index=False)

    print(f"\nDone. Results are in {display_path(OUT)}")
    report_comparison(OUT, TRACKED_SCORES, skip="error_analysis")  # that folder is from hao_error_analysis.py


if __name__ == "__main__":
    main()
