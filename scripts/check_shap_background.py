"""Do the consistent genes depend on the NN's SHAP background cells?

Repeats the notebook 06 NN SHAP ranking for three 300-cell samples, each with
five sets of 100 background training cells (15 runs). Reports any consistent gene
that leaves the NN top 10 or loses its + direction. Chosen after seeing the
results; see "SHAP Background Check for the Consistent Genes" in
docs/research_log.md. Only the NN's background is varied.

Needs the models from ./reproduce.sh, not the Hao data. Nothing is refitted and
no files are written. From the repo root:
  python scripts/check_shap_background.py
"""
# Imported first: it applies nb05's OpenMP and PyTorch thread settings.
from run_hao_external_validation import SavedModels

import numpy as np
import shap
import torch
from sklearn.model_selection import train_test_split

from hao_common import REPO, check

TOP_N = 10
SAMPLE_SEEDS = (42, 1, 2)
BACKGROUND_SEEDS = (42, 0, 1, 2, 7)  # notebook 06 uses 42 for both

# From notebook 06 cell 17 (no gene is consistent for CD4 T cells or Platelets)
CONSISTENT_GENES = {
    "B cells": ["CD74", "CD79A", "CD79B", "HLA-DQA1", "HLA-DRA", "MS4A1"],
    "CD14 Monocytes": ["FCN1", "LGALS2", "LYZ", "S100A8", "S100A9"],
    "CD16 Monocytes": ["FCER1G", "FCGR3A"],
    "CD8 T cells": ["CCL5", "CST7", "GZMA", "GZMK", "NKG7"],
    "Dendritic cells": ["HLA-DQA1"],
    "NK cells": ["GNLY", "GZMB", "PRF1"],
}


def nn_shap(model, X_background, X_sample):
    explainer = shap.DeepExplainer(model, torch.tensor(X_background, dtype=torch.float32))
    values = explainer.shap_values(torch.tensor(X_sample, dtype=torch.float32), check_additivity=False)
    return np.stack(values, axis=-1) if isinstance(values, list) else values


def failures(values, X_sample, saved):
    """Consistent genes outside the NN top 10, or without a + direction, in this run."""
    found = []
    for cell_type, genes in CONSISTENT_GENES.items():
        k = saved.classes.index(cell_type)
        order = np.argsort(-np.abs(values[:, :, k]).mean(axis=0))
        for gene in genes:
            j = saved.genes.index(gene)
            rank = int(np.where(order == j)[0][0]) + 1
            if rank > TOP_N:
                found.append(f"{gene} ({cell_type}) rank {rank}")
            if not np.corrcoef(X_sample[:, j], values[:, j, k])[0, 1] > 0:
                found.append(f"{gene} ({cell_type}) direction not +")
    return found


def main():
    models = REPO / "models"
    check((models / "pytorch_nn.pt").exists() and (models / "X_train_scaled.npy").exists(),
          "models not found; run ./reproduce.sh first")
    saved = SavedModels()
    X = np.load(models / "X_train_scaled.npy")
    y = np.load(models / "y_train_encoded.npy")
    cells = np.arange(len(y))

    n_runs = n_failed = 0
    for sample_seed in SAMPLE_SEEDS:
        _, sample = train_test_split(cells, test_size=300, stratify=y, random_state=sample_seed)
        rest = np.setdiff1d(cells, sample)
        for background_seed in BACKGROUND_SEEDS:
            _, background = train_test_split(rest, test_size=100, stratify=y[rest], random_state=background_seed)
            found = failures(nn_shap(saved.nn, X[background], X[sample]), X[sample], saved)
            n_runs += 1
            n_failed += bool(found)
            print(f"sample {sample_seed}, background {background_seed}: {'; '.join(found) or 'all stay'}")
    print(f"\nA consistent gene dropped out in {n_failed} of {n_runs} runs.")


if __name__ == "__main__":
    main()
