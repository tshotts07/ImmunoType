"""The saved Random Forest, XGBoost and PyTorch NN reproduce their PBMC3K test scores, and the McNemar results match.

The scores are from 05_machine_learning.ipynb cell 38, and the McNemar results from
"Model Comparison on the PBMC3K Test Cells" in docs/research_log.md. Logistic Regression
is covered in test_tuned_logreg.py. Nothing is refitted.
"""

import sys

import pytest
from sklearn.metrics import accuracy_score, f1_score

from conftest import MODELS_DIR, PROJECT_ROOT, require

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

MODEL_FILES = [
    "gene_names.pkl", "label_encoder.pkl", "logreg_tuned_pipeline.pkl",
    "random_forest.pkl", "xgboost.pkl", "pytorch_nn.pt",
]

# Correct cells out of 527, macro F1, weighted F1
EXPECTED_SCORES = {
    "Random Forest": (508, 0.8799620097712779, 0.9622375844570522),
    "XGBoost": (508, 0.8970399805163274, 0.9633896327263216),
    "PyTorch NN": (503, 0.9410828205961228, 0.9540139633050219),
}

# Cells only Logistic Regression got right, cells only the other model got right, exact p
EXPECTED_MCNEMAR = {
    "Random Forest": (12, 7, 0.359283447265625),
    "XGBoost": (12, 7, 0.359283447265625),
    "PyTorch NN": (16, 6, 0.052478790283203125),
}


@pytest.fixture(scope="module")
def predictions(split):
    for name in MODEL_FILES:
        require(MODELS_DIR / name)
    from run_hao_external_validation import SavedModels  # importing it runs nothing
    return SavedModels().predict(split["X_test"])


@pytest.mark.parametrize("model", EXPECTED_SCORES)
def test_saved_model_reproduces_test_scores(model, predictions, split):
    n_correct, macro_f1, weighted_f1 = EXPECTED_SCORES[model]
    y_test, y_pred = split["y_test"], predictions[model]
    assert (y_pred == y_test).sum() == n_correct
    assert accuracy_score(y_test, y_pred) == pytest.approx(n_correct / 527, abs=1e-12)
    assert f1_score(y_test, y_pred, average="macro") == pytest.approx(macro_f1, abs=1e-12)
    assert f1_score(y_test, y_pred, average="weighted") == pytest.approx(weighted_f1, abs=1e-12)


@pytest.mark.parametrize("model", EXPECTED_MCNEMAR)
def test_mcnemar_against_logistic_regression(model, predictions, split):
    from compare_models_pbmc3k import mcnemar_exact
    correct = {name: pred == split["y_test"] for name, pred in predictions.items()}
    only_logreg, only_other, p_value = mcnemar_exact(correct["Logistic Regression"], correct[model])
    expected_logreg, expected_other, expected_p = EXPECTED_MCNEMAR[model]
    assert (only_logreg, only_other) == (expected_logreg, expected_other)
    assert p_value == pytest.approx(expected_p, abs=1e-12)
