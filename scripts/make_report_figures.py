"""Draw the three figures in paper/report.md from the saved score tables.

Reads only the tracked CSV files in external_validation/scores/; loads no model.
Usage, from the repo root: python scripts/make_report_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "external_validation" / "scores"
OUT = ROOT / "figures"
BLUE, GREY, DARK, LIGHT = "#2a78d6", "#b9b9ae", "#1a1a1a", "#e6e6e2"
SHORT = {"CD14 Monocytes": "CD14 mono", "CD16 Monocytes": "CD16 mono", "CD4 T cells": "CD4 T",
         "CD8 T cells": "CD8 T", "Dendritic cells": "Dendritic", "NK cells": "NK"}
NAMES = {"PyTorch NN": "Neural network"}
plt.rcParams.update({"font.size": 11, "text.color": DARK, "font.family": "sans-serif"})


def heading(fig, title, subtitle):
    fig.text(0.02, 0.955, title, fontsize=15, fontweight="bold", va="center")
    fig.text(0.02, 0.9, subtitle, fontsize=11, color="#555555", va="center")


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)
    print("Wrote", (OUT / name).relative_to(ROOT))


def confusion_matrix():
    df = pd.read_csv(SCORES / "control_pbmc3k" / "confusion_matrices.csv")
    df = df[(df["version"] == "a_all_13692_genes") & (df["model"] == "Logistic Regression")].set_index("true")
    classes = list(df.index)
    values = df[classes].to_numpy()
    total, wrong = values.sum(), values.sum() - values.trace()
    fig = plt.figure(figsize=(9, 5.4))
    ax = fig.add_axes([0.14, 0.03, 0.84, 0.73])
    for i in range(len(classes)):
        for j in range(len(classes)):
            n = values[i, j]
            color = "white" if n == 0 else ("#ecece7" if i == j else "#c5daf5")
            ax.add_patch(plt.Rectangle((j, i), 0.96, 0.94, facecolor=color, edgecolor=LIGHT))
            if n:
                ax.text(j + 0.48, i + 0.47, int(n), ha="center", va="center",
                        fontweight="normal" if i == j else "bold")
    labels = [SHORT.get(c, c) for c in classes]
    ax.set(xlim=(0, len(classes)), ylim=(len(classes), 0))
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xticks([i + 0.48 for i in range(len(classes))], labels)
    ax.set_yticks([i + 0.47 for i in range(len(classes))], labels)
    ax.set_xlabel("Predicted type", color="#555555", labelpad=8)
    ax.set_ylabel("True type", color="#555555")
    ax.tick_params(length=0, labelsize=10)
    ax.spines[:].set_visible(False)
    heading(fig, "Most mistakes are between related cell types",
            f"Logistic Regression on PBMC3K: {int(wrong)} of {int(total)} test cells wrong (blue)")
    save(fig, "report_confusion_matrix.png")


def ranking():
    before = pd.read_csv(SCORES / "control_pbmc3k" / "scores.csv")
    before = before[before["version"] == "a_all_13692_genes"].set_index("model")["macro_f1"]
    after = pd.read_csv(SCORES / "main_day0" / "scores.csv").set_index("model")["macro_f1"]
    fig = plt.figure(figsize=(9, 4.9))
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.75])

    def label_heights(series):
        heights, last = {}, 2.0
        for model, value in series.sort_values(ascending=False).items():
            last = min(value, last - 0.0105)
            heights[model] = last
        return heights

    left, right = label_heights(before), label_heights(after)
    for model in before.index:
        best = model == "Random Forest"
        style = {"fontweight": "bold" if best else "normal", "va": "center"}
        name = NAMES.get(model, model)
        ax.plot([0, 1], [before[model], after[model]], color=BLUE if best else GREY,
                lw=2.8 if best else 2, marker="o", ms=7, zorder=3 if best else 2)
        ax.text(-0.04, left[model], f"{name}  {before[model]:.3f}", ha="right", **style)
        ax.text(1.04, right[model], f"{after[model]:.3f}  {name}", ha="left", **style)
    for x, text in ((0, "PBMC3K test cells"), (1, "Hao, 8 new people")):
        ax.axvline(x, color=LIGHT, zorder=1, ymax=0.93)
        ax.text(x, 0.981, text, ha="center", color="#555555")
    ax.set(xlim=(-0.85, 1.85), ylim=(0.80, 0.985))
    ax.axis("off")
    heading(fig, "The model ranking reversed on new people",
            "Macro F1. Random Forest (blue) went from last to first. The scale does not start at zero.")
    save(fig, "report_ranking.png")


def f1_by_type():
    df = pd.read_csv(SCORES / "main_day0" / "per_class.csv")
    table = df.pivot(index="class", columns="model", values="f1")
    table = table.loc[table.mean(axis=1).sort_values(ascending=False).index]
    fig = plt.figure(figsize=(9, 5))
    ax = fig.add_axes([0.17, 0.13, 0.69, 0.72])
    for i, (cell, row) in enumerate(table.iterrows()):
        weak = cell == "CD8 T cells"
        color = BLUE if weak else GREY
        weight = "bold" if weak else "normal"
        ax.plot([row.min(), row.max()], [i, i], color=color, lw=2, alpha=0.6)
        ax.scatter(row, [i] * len(row), color=color, s=52, alpha=0.85, zorder=3)
        ax.text(-0.02, i, cell.replace("Monocytes", "monocytes"), ha="right", va="center", fontweight=weight)
        ax.text(1.05, i, f"{row.min():.2f}\u2013{row.max():.2f}", va="center", fontweight=weight)
        if cell == "Platelets":
            ax.text(row["XGBoost"] - 0.02, i, "XGBoost", ha="right", va="center", fontsize=9.5, color="#555555")
    ax.set(xlim=(0, 1.01), ylim=(len(table) - 0.5, -0.5), xticks=[0, 0.25, 0.5, 0.75, 1], yticks=[])
    ax.set_xlabel("F1 score (1 is perfect)", color="#555555")
    ax.grid(axis="x", color=LIGHT)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelcolor="#555555")
    ax.spines[:].set_visible(False)
    heading(fig, "CD8 T cells were the weak spot for all four models",
            "F1 on Hao day 0 cells. Each dot is one model; the range is on the right.")
    save(fig, "report_f1_by_type.png")


if __name__ == "__main__":
    confusion_matrix()
    ranking()
    f1_by_type()
