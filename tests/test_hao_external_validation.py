"""Hao 2021 external validation: label map, gene order, filled genes and saved scores.

The first group uses only files tracked in git. The rest need the notebooks'
outputs (./reproduce.sh) or the Hao dataset and results (run order in
scripts/hao_common.py), and skip if those are missing. No Hao predictions are made.
"""

import sys

import anndata as ad
import joblib
import numpy as np
import pandas as pd
import pytest

from conftest import MODELS_DIR, PROJECT_ROOT, RAW_PATH

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
import hao_common as hao  # noqa: E402


def require_hao(path):
    if not path.exists():
        pytest.skip(f"{hao.display_path(path)} not found; see the run order in scripts/hao_common.py")
    return path


@pytest.fixture(scope="module")
def alias():
    return pd.read_csv(hao.ALIAS, keep_default_na=False)


@pytest.fixture(scope="module")
def matched(alias):
    return alias[alias["status"] != "missing"]


@pytest.fixture(scope="module")
def hao_backed():
    return ad.read_h5ad(require_hao(hao.HAO_H5AD), backed="r")


@pytest.fixture(scope="module")
def validation():
    """The validation script as a module (importing it runs nothing)."""
    import run_hao_external_validation
    return run_hao_external_validation


@pytest.fixture(scope="module")
def saved(validation):
    for path in validation.LOGGED_SHA256:
        require_hao(path)
    return validation.SavedModels()


# Tracked files only

def test_label_map_is_complete_and_unambiguous():
    mapped = [label for labels in hao.LABEL_MAP.values() for label in labels]
    assert len(mapped) == len(set(mapped)) == 23
    assert len(hao.LABEL_MAP) == 8
    assert len(hao.UNSCORED) == 8 and not set(hao.UNSCORED) & set(mapped)
    assert set(hao.SUBTYPES) <= set(mapped)
    assert sum(day0 for day0, _ in hao.PLAN_COUNTS.values()) == 50_832
    assert sum(total for _, total in hao.PLAN_COUNTS.values()) == 153_460


def test_alias_table_counts_and_one_to_one(alias, matched):
    assert alias["status"].value_counts().to_dict() == {"direct": 11_771, "alias": 1_666, "missing": 255}
    model = alias[alias["model_gene"]]
    assert model["status"].value_counts().to_dict() == {"direct": 1_787, "alias": 190, "missing": 23}
    assert matched["our_symbol"].is_unique and matched["hao_ensembl"].is_unique


def test_tracked_day0_scores_agree_with_confusion_matrices():
    folder = hao.TRACKED_SCORES / "main_day0"
    scores = pd.read_csv(folder / "scores.csv").set_index("model")
    matrices = pd.read_csv(folder / "confusion_matrices.csv")
    for model in hao.MODELS:
        matrix = matrices[matrices["model"] == model].set_index("true").drop(columns="model")
        assert list(matrix.index) == list(matrix.columns)
        assert matrix.sum(axis=1).to_dict() == {c: n for c, (n, _) in hao.PLAN_COUNTS.items()}
        counts = matrix.to_numpy()
        f1 = 2 * np.diag(counts) / (counts.sum(axis=0) + counts.sum(axis=1))
        assert np.trace(counts) / counts.sum() == pytest.approx(scores.loc[model, "accuracy"], abs=1e-12)
        assert f1.mean() == pytest.approx(scores.loc[model, "macro_f1"], abs=1e-12)


# Need the notebooks' outputs

def test_alias_table_follows_our_gene_order(alias, annotated_adata):
    assert list(alias["our_symbol"]) == list(annotated_adata.raw.var_names)
    assert list(alias["our_ensembl"]) == list(annotated_adata.raw.var["gene_ids"])


def test_model_gene_flags_match_the_saved_gene_list(alias):
    genes = joblib.load(require_hao(MODELS_DIR / "gene_names.pkl"))
    assert set(alias.loc[alias["model_gene"], "our_symbol"]) == set(genes)


def test_filled_genes_equal_training_mean(validation, saved, alias, matched):
    """Any 30 PBMC3K cells through the pipeline with only the matched genes."""
    raw = ad.read_h5ad(require_hao(RAW_PATH))[:30]
    columns = pd.Index(raw.var["gene_ids"]).get_indexer(matched["our_ensembl"])
    X, filled = validation.external_pipeline(raw.X[:, columns], matched["our_symbol"], saved)

    missing = set(alias.loc[alias["status"] == "missing", "our_symbol"])
    assert {g for g, f in zip(saved.genes, filled) if f} == missing & set(saved.genes)
    assert filled.sum() == 23
    training_mean = np.load(MODELS_DIR / "X_train_unscaled.npy").mean(axis=0, dtype=np.float64)
    np.testing.assert_allclose(X[:, filled], np.tile(training_mean[filled], (30, 1)), atol=1e-6)
    np.testing.assert_allclose(saved.scaler.transform(X)[:, filled], 0, atol=1e-4)


def test_pipeline_with_all_genes_reproduces_nb05_input(validation, saved, alias, split, annotated_adata):
    """Same values in the same gene order as the notebook's test matrix."""
    raw = ad.read_h5ad(require_hao(RAW_PATH))
    cells = raw.obs_names.get_indexer(annotated_adata.obs_names[split["idx_test"]])
    columns = pd.Index(raw.var["gene_ids"]).get_indexer(alias["our_ensembl"])
    X, filled = validation.external_pipeline(raw.X[cells][:, columns], alias["our_symbol"], saved)
    assert not filled.any()
    np.testing.assert_array_equal(X, split["X_test"])


# Need the Hao dataset or results

def test_hao_dataset_gene_order_and_labels(hao_backed, matched):
    assert list(hao_backed.var_names) == list(matched["our_symbol"])
    assert list(hao_backed.var["hao_symbol"]) == list(matched["hao_symbol"])
    labels = hao_backed.obs["celltype.l2"].astype(str)
    assert set(labels) == set(hao.HAO_TO_OURS) | set(hao.UNSCORED)
    classes = labels.map(hao.HAO_TO_OURS)
    day0 = hao_backed.obs["time"].astype(str) == "0"
    for name, (n_day0, n_all) in hao.PLAN_COUNTS.items():
        assert ((classes == name) & day0).sum() == n_day0
        assert (classes == name).sum() == n_all


def test_saved_results_match_the_tracked_scores():
    require_hao(hao.RESULTS / "error_analysis")
    assert hao.compare_with_tracked(hao.RESULTS, hao.TRACKED_SCORES) == []
