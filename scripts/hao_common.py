"""Shared settings and helpers for the Hao 2021 external validation scripts.

Run order (after ./reproduce.sh has built the models), from the repo root:
  python scripts/download_hao.py               # about 1.2 GB
  python scripts/build_hao_dataset.py          # count checks, gene matching, h5ad
  python scripts/run_hao_external_validation.py
  python scripts/hao_error_analysis.py

Plan, checks and results: docs/research_log.md, "External Validation" sections.

Tracked in git:  external_validation/ (gene alias table, small score tables)
Not in git:      the Hao downloads, the matched h5ad, and results/hao2021/,
                 which holds the per-cell predictions.

Set HAO_DATA_DIR to keep the downloads somewhere other than data/raw/hao2021.
"""

import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
HAO_DIR = Path(os.environ.get("HAO_DATA_DIR") or REPO / "data" / "raw" / "hao2021").expanduser()
HAO_H5AD = REPO / "data" / "processed" / "hao2021_3p_matched_raw_counts.h5ad"
ALIAS = REPO / "external_validation" / "gene_alias_table.csv"
TRACKED_SCORES = REPO / "external_validation" / "scores"
RESULTS = REPO / "results" / "hao2021"

# Files inside HAO_DIR
METADATA = "GSE164378_sc.meta.data_3P.csv.gz"
MATRIX = "GSM5008737_RNA_3P-matrix.mtx.gz"
BARCODES = "GSM5008737_RNA_3P-barcodes.tsv.gz"
FEATURES = "GSM5008737_RNA_3P-features.tsv.gz"
ENSEMBL = "gene_reference/Homo_sapiens.GRCh38.93.gtf.gz"
HGNC = "gene_reference/hgnc_complete_set.txt"

GEO = "https://ftp.ncbi.nlm.nih.gov/geo"
# name -> (URL, SHA-256)
DOWNLOADS = {
    METADATA: (
        f"{GEO}/series/GSE164nnn/GSE164378/suppl/{METADATA}",
        "eaf9acf53cf24c86ebf6228ebef4f0bf682c5ea8c7018a3aa42a386a28f232ab"),
    BARCODES: (
        f"{GEO}/samples/GSM5008nnn/GSM5008737/suppl/{BARCODES}",
        "aae8e3ab848d9b80a3c52bde969e81c6696db2c778e9747603d0c24e6a86cee2"),
    FEATURES: (
        f"{GEO}/samples/GSM5008nnn/GSM5008737/suppl/{FEATURES}",
        "9f3a435942cab5fa1bf41aac342d17ec4818d8c20139b5bcb3713cdedfdee7d1"),
    MATRIX: (
        f"{GEO}/samples/GSM5008nnn/GSM5008737/suppl/{MATRIX}",
        "0ecba0d5463c9ecf53b1f191a4c1629cee02c99741d5e442ef3a2154b3ab0af4"),
    ENSEMBL: (
        "https://ftp.ensembl.org/pub/release-93/gtf/homo_sapiens/Homo_sapiens.GRCh38.93.gtf.gz",
        "810e3bb63bb24bd5a005b14397d69280dda34c41a612fb86a18f3c4836fce57d"),
    HGNC: (
        "https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt",
        "fc4222387a3a348f28f535ceb61155ac4924812ce980af51b7a36c9db09a2165"),
}
# HGNC updates its file in place, so a later download can differ. It is only
# needed to rebuild the alias table, which is tracked in git.
OPTIONAL_DOWNLOADS = {HGNC}

# Contents of the matched dataset (see content_sha256), independent of how the
# h5ad file itself was written or compressed.
HAO_CONTENT_SHA256 = "3e2f7263026fa834f2dfd4034b3651965e2f40826ac402476618806deaca6b61"

MODELS = ["Logistic Regression", "Random Forest", "XGBoost", "PyTorch NN"]

LABEL_MAP = {
    "B cells": ["B naive", "B intermediate", "B memory"],
    "CD4 T cells": ["CD4 Naive", "CD4 TCM", "CD4 TEM", "CD4 CTL", "CD4 Proliferating", "Treg"],
    "CD8 T cells": ["CD8 Naive", "CD8 TCM", "CD8 TEM", "CD8 Proliferating"],
    "NK cells": ["NK", "NK Proliferating", "NK_CD56bright"],
    "CD14 Monocytes": ["CD14 Mono"],
    "CD16 Monocytes": ["CD16 Mono"],
    "Dendritic cells": ["cDC1", "cDC2", "pDC", "ASDC"],
    "Platelets": ["Platelet"],
}
HAO_TO_OURS = {hao: ours for ours, haos in LABEL_MAP.items() for hao in haos}
UNSCORED = ["MAIT", "gdT", "dnT", "ILC", "HSPC", "Plasmablast", "Eryth", "Doublet"]
SUBTYPES = ["CD8 Naive", "CD4 CTL", "pDC"]

# Plan's label table: class -> (day 0 cells, all cells)
PLAN_COUNTS = {
    "B cells": (4044, 13434), "CD4 T cells": (12335, 41001),
    "CD8 T cells": (8122, 25469), "NK cells": (5794, 18664),
    "CD14 Monocytes": (16631, 42690), "CD16 Monocytes": (2085, 6320),
    "Dendritic cells": (1225, 3589), "Platelets": (596, 2293),
}


def check(condition, message):
    """Stop the run if a condition fails (unlike assert, never disabled by -O)."""
    if not condition:
        sys.exit(f"STOPPED: {message}")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 24), b""):
            digest.update(block)
    return digest.hexdigest()


def display_path(path):
    """Path relative to the repo, or just the file name, so no user folder is recorded."""
    path = Path(path).resolve()
    return path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) else path.name


def content_sha256(adata):
    """Hash the counts, gene names, barcodes and labels, not the file's bytes."""
    X = adata.X.tocsr()
    if not X.has_sorted_indices:
        X = X.sorted_indices()
    digest = hashlib.sha256(repr(X.shape).encode())
    digest.update(X.indptr.astype("<i8").tobytes())
    digest.update(X.indices.astype("<i4").tobytes())
    digest.update(X.data.astype("<i4").tobytes())
    columns = [adata.var_names, adata.var["hao_ensembl"], adata.obs_names]
    columns += [adata.obs[c] for c in ("donor", "time", "celltype.l2")]
    for values in columns:
        digest.update("\n".join(map(str, values)).encode() + b"\0")
    return digest.hexdigest()


def tracked_tables(tracked, skip=None):
    return [p for p in sorted(Path(tracked).rglob("*.csv")) if p.parent.name != skip]


def compare_with_tracked(folder, tracked, skip=None, tolerance=1e-9):
    """Compare every tracked CSV with the same file in `folder`.

    Text and counts must be equal; scores may differ by `tolerance`.
    `skip` names a tracked subfolder to leave out.
    Returns a list of differences (empty if everything matches).
    """
    differences = []
    files = tracked_tables(tracked, skip)
    check(files, f"no tracked score tables in {display_path(tracked)}")
    for reference in files:
        name = reference.relative_to(tracked).as_posix()
        if not (Path(folder) / name).exists():
            differences.append(f"{name}: missing")
            continue
        old, new = pd.read_csv(reference), pd.read_csv(Path(folder) / name)
        if list(old.columns) != list(new.columns) or len(old) != len(new):
            differences.append(f"{name}: different rows or columns")
            continue
        for column in old.columns:
            if pd.api.types.is_float_dtype(old[column]) and pd.api.types.is_numeric_dtype(new[column]):
                same = np.allclose(old[column], new[column], rtol=0, atol=tolerance, equal_nan=True)
            else:
                same = old[column].equals(new[column])
            if not same:
                differences.append(f"{name}: column '{column}' differs")
    return differences


def report_comparison(folder, tracked, skip=None):
    differences = compare_with_tracked(folder, tracked, skip)
    check(not differences, "results differ from the tracked score tables:\n  " + "\n  ".join(differences))
    print(f"All {len(tracked_tables(tracked, skip))} tables match {display_path(tracked)}")
