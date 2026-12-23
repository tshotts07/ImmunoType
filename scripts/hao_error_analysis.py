"""Day 0 error breakdown, CD8 subtype calls and merged T cell scores for the Hao 2021 validation.

NOT IN THE PLAN: all of these analyses were chosen after seeing the results. They
describe the errors and are not validation results. See docs/research_log.md,
"External Validation Results: Hao 2021 PBMC (2026-12-23)" and
"CD8 Subtype Calls on Hao Day 0 (2026-12-23)".

Uses only the saved per-cell predictions; no model is loaded. Run
scripts/run_hao_external_validation.py first, then:
  python scripts/hao_error_analysis.py [--results FOLDER]
"""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

from hao_common import (
    LABEL_MAP, MODELS, RESULTS, TRACKED_SCORES, check, display_path, report_comparison,
)

T_AND_NK = ["CD4 T cells", "CD8 T cells", "NK cells"]
MERGE = {"CD4 T cells": "T cells", "CD8 T cells": "T cells"}


def error_breakdown(cells):
    """Errors among CD4 T, CD8 T and NK cells, and CD8 T recall without CD8 Naive."""
    truth = cells["true_class"]
    cd8 = cells[truth == "CD8 T cells"]
    not_naive = cd8[cd8["celltype.l2"] != "CD8 Naive"]
    rows = []
    for model in MODELS:
        called = cells[f"pred_{model}"]
        wrong = called != truth
        among = wrong & truth.isin(T_AND_NK) & called.isin(T_AND_NK)
        rows.append({
            "model": model,
            "errors": int(wrong.sum()),
            "errors_among_cd4_cd8_nk": int(among.sum()),
            "share_of_errors": among.sum() / wrong.sum(),
            "cd8_t_cells": len(cd8),
            "cd8_t_recall": (cd8[f"pred_{model}"] == "CD8 T cells").mean(),
            "cd8_t_cells_without_naive": len(not_naive),
            "cd8_t_recall_without_naive": (not_naive[f"pred_{model}"] == "CD8 T cells").mean(),
        })
    return pd.DataFrame(rows)


def cd8_recall_by_label(cells):
    rows = []
    for model in MODELS:
        for label in LABEL_MAP["CD8 T cells"]:
            group = cells[cells["celltype.l2"] == label]
            rows.append({
                "model": model, "hao_label": label, "n_cells": len(group),
                "recall": (group[f"pred_{model}"] == "CD8 T cells").mean(),
            })
    return pd.DataFrame(rows)


def cd8_calls_by_label(cells):
    """What each model called the cells of each Hao CD8 label (counts per class)."""
    rows = []
    for model in MODELS:
        for label in LABEL_MAP["CD8 T cells"]:
            called = cells.loc[cells["celltype.l2"] == label, f"pred_{model}"]
            counts = called.value_counts().reindex(sorted(LABEL_MAP), fill_value=0)
            check(counts.sum() == len(called), f"{model}: a {label} call is outside the eight classes")
            rows.append({"model": model, "hao_label": label, "n_cells": len(called), **counts.to_dict()})
    return pd.DataFrame(rows)


def merged_t_cell_scores(cells):
    """Exploratory: CD4 T and CD8 T cells as one class, in labels and calls (7 classes)."""
    truth = cells["true_class"].replace(MERGE)
    classes = sorted(truth.unique())
    rows = []
    for model in MODELS:
        called = cells[f"pred_{model}"].replace(MERGE)
        _, _, f1, _ = precision_recall_fscore_support(truth, called, labels=classes, zero_division=0)
        rows.append({
            "model": model, "n_classes": len(classes), "accuracy": accuracy_score(truth, called),
            "macro_f1": f1.mean(), "t_cell_f1": f1[classes.index("T cells")],
        })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--results", type=Path, default=RESULTS, help="folder written by run_hao_external_validation.py")
    results = parser.parse_args().results.resolve()

    predictions = results / "main_day0_cell_predictions.csv.gz"
    check(predictions.exists(), f"{display_path(predictions)} not found; run scripts/run_hao_external_validation.py first")
    out = results / "error_analysis"
    check(not out.exists(), f"{display_path(out)} already exists; results are never overwritten")

    cells = pd.read_csv(predictions)
    cells = cells[cells["scored"]]
    tables = {
        "error_breakdown": error_breakdown(cells),
        "cd8_recall_by_label": cd8_recall_by_label(cells),
        "cd8_calls_by_label": cd8_calls_by_label(cells),
        "merged_t_cell_scores_exploratory": merged_t_cell_scores(cells),
    }
    out.mkdir()
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False)
        print(f"\n=== {name} (not in the plan) ===\n{table.round(4).to_string(index=False)}")
    print()
    report_comparison(out, TRACKED_SCORES / "error_analysis")


if __name__ == "__main__":
    main()
