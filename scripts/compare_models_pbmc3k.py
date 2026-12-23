"""Exact McNemar tests on the 527 PBMC3K test cells.

Compares Logistic Regression with each other model, cell by cell. Chosen after
seeing the results, so it is not part of any plan; see docs/research_log.md.

Needs the models from ./reproduce.sh, not the Hao data. Nothing is refitted and
no files are written. From the repo root:
  python scripts/compare_models_pbmc3k.py
"""
# Imported first: it applies nb05's OpenMP and PyTorch thread settings.
from run_hao_external_validation import NB05_SCORES, SavedModels

import anndata as ad
import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

from hao_common import MODELS, REPO, check

REFERENCE = "Logistic Regression"
ANNOTATED = REPO / "data/processed/pbmc3k_clustered_annotated.h5ad"


def load_test_cells(saved):
    """Rebuild the nb05 cell 4 split and return the unscaled test matrix and labels."""
    adata = ad.read_h5ad(ANNOTATED)
    y = adata.obs["cell_type"].astype(str).to_numpy()
    idx_train, idx_test, _, y_test = train_test_split(
        np.arange(adata.n_obs), y, test_size=0.20, random_state=42, stratify=y)
    check(len(idx_test) == 527, "test split is not 527 cells")
    columns = adata.raw.var_names.get_indexer(saved.genes)
    check((columns >= 0).all(), "a model gene is absent from adata.raw")
    X_train = adata.raw.X[idx_train][:, columns].toarray()
    check(np.array_equal(X_train, np.load(REPO / "models/X_train_unscaled.npy")),
          "training split differs from nb05")
    return adata.raw.X[idx_test][:, columns].toarray(), y_test


def mcnemar_exact(correct_a, correct_b):
    """Cells only A got right, cells only B got right, and the two-sided exact p-value."""
    only_a = int((correct_a & ~correct_b).sum())
    only_b = int((~correct_a & correct_b).sum())
    n = only_a + only_b
    return only_a, only_b, binomtest(only_a, n, 0.5).pvalue if n else 1.0


def main():
    check(ANNOTATED.exists() and (REPO / "models/logreg_tuned_pipeline.pkl").exists(),
          "data or models not found; run ./reproduce.sh first")
    saved = SavedModels()
    X_test, y_test = load_test_cells(saved)
    preds = saved.predict(X_test)

    for model in MODELS:
        found = (accuracy_score(y_test, preds[model]), f1_score(y_test, preds[model], average="macro"),
                 f1_score(y_test, preds[model], average="weighted"))
        check(tuple(round(float(v), 6) for v in found) == NB05_SCORES[model], f"{model} does not reproduce nb05")
    print("All four models reproduce their nb05 test scores.\n")

    correct = {model: preds[model] == y_test for model in MODELS}
    print(f"{REFERENCE}: {correct[REFERENCE].sum()} of {len(y_test)} correct")
    for model in MODELS:
        if model == REFERENCE:
            continue
        only_ref, only_other, p = mcnemar_exact(correct[REFERENCE], correct[model])
        print(f"vs {model} ({correct[model].sum()} correct): only {REFERENCE} right {only_ref}, "
              f"only {model} right {only_other}, exact p = {p:.4f}")


if __name__ == "__main__":
    main()
