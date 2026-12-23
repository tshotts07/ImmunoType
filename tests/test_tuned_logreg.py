"""The saved tuned Logistic Regression reproduces the reported test metrics (05_machine_learning.ipynb cell 30)."""

import joblib
import pytest
from sklearn.metrics import accuracy_score, f1_score

from conftest import MODELS_DIR, require

# Reported in 05_machine_learning.ipynb cell 30 (eight-class labels)
EXPECTED_ACCURACY = 513 / 527  # 0.9734
EXPECTED_MACRO_F1 = 0.964592484158459
EXPECTED_WEIGHTED_F1 = 0.9734004515017043


@pytest.fixture(scope="module")
def tuned_logreg():
    return joblib.load(require(MODELS_DIR / "logreg_tuned_pipeline.pkl"))


def test_tuned_logreg_hyperparameters(tuned_logreg):
    classifier = tuned_logreg.named_steps["classifier"]
    assert classifier.C == 0.0001
    assert classifier.class_weight == "balanced"


def test_tuned_logreg_reproduces_test_metrics(tuned_logreg, split):
    y_pred = tuned_logreg.predict(split["X_test"])
    assert (y_pred == split["y_test"]).sum() == 513
    assert accuracy_score(split["y_test"], y_pred) == pytest.approx(EXPECTED_ACCURACY, abs=1e-12)
    assert f1_score(split["y_test"], y_pred, average="macro") == pytest.approx(EXPECTED_MACRO_F1, abs=1e-12)
    assert f1_score(split["y_test"], y_pred, average="weighted") == pytest.approx(EXPECTED_WEIGHTED_F1, abs=1e-12)
