"""Check the Hao 2021 counts, verify the gene matching, and write the matched h5ad.

1. Raw counts are whole numbers and barcodes match the metadata one-to-one.
2. Ensembl release 93, filtered to the 10x gene types, reproduces Hao's gene
   list, which gives every Hao gene an Ensembl ID.
3. The gene alias table is rebuilt and must equal the tracked table. This needs
   the HGNC file used for the logged run; without it the tracked table is used.
4. The matched raw counts are written to data/processed/.

Matching rules are in docs/research_log.md, "External Validation: Data Checks,
Gene Matching and Control (2026-12-23)". One more step, HGNC current symbols, is
described in "Corrections From the Final Audit (2026-12-23)".
"""

import gzip
import re
from collections import Counter

import anndata as ad
import joblib
import numpy as np
import pandas as pd
import scipy.io
import scipy.sparse as sp

from hao_common import (
    ALIAS, BARCODES, DOWNLOADS, ENSEMBL, FEATURES, HAO_CONTENT_SHA256, HAO_DIR, HAO_H5AD,
    HGNC, MATRIX, METADATA, REPO, check, content_sha256, display_path, sha256,
)

BIOTYPES_10X = {
    "protein_coding", "lincRNA", "antisense",
    "IG_LV_gene", "IG_V_gene", "IG_V_pseudogene", "IG_D_gene", "IG_J_gene",
    "IG_J_pseudogene", "IG_C_gene", "IG_C_pseudogene",
    "TR_V_gene", "TR_V_pseudogene", "TR_D_gene", "TR_J_gene", "TR_J_pseudogene", "TR_C_gene",
}
BY_ID = "Ensembl ID, release 93"
BY_SYMBOL = "same symbol, Ensembl ID replaced"


def read_first_column(path):
    with gzip.open(path, "rt") as handle:
        return [line.rstrip("\n").split("\t")[0] for line in handle]


def load_counts():
    """Hao raw counts (cells x genes) and metadata, after the plan's checks."""
    metadata = pd.read_csv(HAO_DIR / METADATA, index_col=0)
    metadata.index.name = "barcode"
    barcodes = read_first_column(HAO_DIR / BARCODES)
    check(len(set(barcodes)) == len(barcodes) and metadata.index.is_unique, "barcodes are not unique")
    check(set(barcodes) == set(metadata.index), "barcodes do not match the metadata one-to-one")
    metadata = metadata.loc[barcodes]

    counts = sp.csr_matrix(scipy.io.mmread(HAO_DIR / MATRIX).T)
    check(counts.shape[0] == len(barcodes), "matrix and barcode file differ in length")
    check(counts.data.min() > 0 and np.array_equal(counts.data, np.floor(counts.data)), "counts are not positive whole numbers")
    counts.data = counts.data.astype(np.int32)
    counts.sort_indices()
    check(np.array_equal(np.asarray(counts.sum(axis=1)).ravel(), metadata["nCount_RNA"]), "cell totals differ from nCount_RNA")
    check(np.array_equal(np.diff(counts.indptr), metadata["nFeature_RNA"]), "gene counts per cell differ from nFeature_RNA")
    print(f"Counts: {counts.shape[0]:,} cells x {counts.shape[1]:,} genes, whole numbers, barcodes match")
    return counts, metadata


def make_unique(names):
    """R's make.unique, which Seurat applies to repeated gene names."""
    taken, seen, suffix, unique = set(names), set(), Counter(), []
    for name in names:
        if name not in seen:
            seen.add(name)
            unique.append(name)
            continue
        while True:
            suffix[name] += 1
            candidate = f"{name}.{suffix[name]}"
            if candidate not in taken:
                break
        taken.add(candidate)
        unique.append(candidate)
    return unique


def hao_gene_ids(symbols):
    """Ensembl ID of every Hao gene, in Hao's order."""
    ids, names = [], []
    with gzip.open(HAO_DIR / ENSEMBL, "rt") as handle:
        for line in handle:
            if line.startswith("#"):
                continue
            fields = line.split("\t", 8)
            if fields[2] != "gene":
                continue
            attributes = dict(re.findall(r'(\w+) "([^"]*)"', fields[8]))
            if attributes["gene_biotype"] in BIOTYPES_10X:
                ids.append(attributes["gene_id"])
                names.append(attributes.get("gene_name", attributes["gene_id"]))
    check(make_unique(names) == symbols, "Ensembl 93 does not reproduce Hao's gene list")
    check(len(set(ids)) == len(ids), "Ensembl IDs are not unique")
    print(f"Genes: Ensembl 93 reproduces all {len(ids):,} Hao gene names in order")
    return ids


def build_alias_table(hao_symbols, hao_ids):
    """Match our 13,692 genes to Hao's, using the logged rules."""
    adata = ad.read_h5ad(REPO / "data" / "processed" / "pbmc3k_clustered_annotated.h5ad", backed="r")
    ours = pd.DataFrame({
        "our_symbol": adata.raw.var_names.astype(str),
        "our_ensembl": adata.raw.var["gene_ids"].astype(str).to_numpy(),
    })
    model_genes = set(joblib.load(REPO / "models" / "gene_names.pkl"))
    symbol_of, id_of = dict(zip(hao_ids, hao_symbols)), dict(zip(hao_symbols, hao_ids))

    hgnc = pd.read_csv(HAO_DIR / HGNC, sep="\t", dtype=str, low_memory=False).fillna("")
    current, previous = {}, {}
    for symbol, old_symbols, ensembl in zip(hgnc["symbol"], hgnc["prev_symbol"], hgnc["ensembl_gene_id"]):
        current[symbol] = ensembl
        for old in filter(None, old_symbols.split("|")):
            previous.setdefault(old, []).append((symbol, ensembl))

    rows = []
    for symbol, ensembl in ours.itertuples(index=False):
        if ensembl in symbol_of:                                     # rule 1
            candidates = {ensembl: BY_ID}
        else:
            candidates = {}
            if symbol in id_of:                                      # rule 2
                candidates[id_of[symbol]] = BY_SYMBOL
            if symbol in current:
                if current[symbol] in symbol_of:
                    candidates.setdefault(current[symbol], "HGNC current symbol")
            else:                                                    # rule 3
                for new_symbol, new_id in previous.get(symbol, []):
                    if new_id in symbol_of:
                        candidates.setdefault(new_id, f"HGNC previous symbol (now {new_symbol})")
        if len(candidates) == 1:
            hao_id, source = next(iter(candidates.items()))
            status = "direct" if symbol_of[hao_id] == symbol else "alias"
            rows.append((symbol_of[hao_id], hao_id, status, source))
        else:
            rows.append(("", "", "missing", "ambiguous" if candidates else "no match"))
    table = pd.concat([ours, pd.DataFrame(rows, columns=["hao_symbol", "hao_ensembl", "status", "source"])], axis=1)

    # Rule 4: only one-to-one matches count
    matched = table[table["status"] != "missing"]
    for hao_id, group in matched.groupby("hao_ensembl"):
        if len(group) == 1:
            continue
        fallback = group.index[group["source"] != BY_ID]
        if len(fallback) < len(group):
            reason = "ambiguous: Hao gene already matched by ID"
        else:
            reason = f"ambiguous: {' and '.join(sorted(group['our_symbol']))} both point to Hao {symbol_of[hao_id]}"
        table.loc[fallback, ["hao_symbol", "hao_ensembl", "status", "source"]] = ["", "", "missing", reason]

    table["model_gene"] = table["our_symbol"].isin(model_genes)
    return table


def read_alias_table():
    return pd.read_csv(ALIAS, keep_default_na=False)


def main():
    check(not HAO_H5AD.exists(), f"{display_path(HAO_H5AD)} already exists; it is never overwritten")
    for name in (METADATA, BARCODES, FEATURES, MATRIX, ENSEMBL):
        check((HAO_DIR / name).exists(), f"{name} not found; run scripts/download_hao.py first")
        check(sha256(HAO_DIR / name) == DOWNLOADS[name][1], f"checksum differs: {name}")

    counts, metadata = load_counts()
    symbols = read_first_column(HAO_DIR / FEATURES)
    check(len(symbols) == counts.shape[1], "matrix and features file differ in length")
    ids = hao_gene_ids(symbols)

    table = read_alias_table()
    if (HAO_DIR / HGNC).exists() and sha256(HAO_DIR / HGNC) == DOWNLOADS[HGNC][1]:
        check(build_alias_table(symbols, ids).equals(table), "the rebuilt alias table differs from the tracked one")
        print("Alias table: rebuilt from the references, equal to the tracked table")
    else:
        print("Alias table: using the tracked table (the logged HGNC file is not available)")

    matched = table[table["status"] != "missing"].reset_index(drop=True)
    id_of = dict(zip(symbols, ids))
    check(all(id_of.get(s) == i for s, i in zip(matched["hao_symbol"], matched["hao_ensembl"])), "alias table does not fit Hao's gene list")
    check(matched["hao_symbol"].is_unique and matched["our_symbol"].is_unique, "alias table is not one-to-one")
    for status in ("direct", "alias", "missing"):
        rows = table[table["status"] == status]
        print(f"  {status}: {len(rows):,} genes, {int(rows['model_gene'].sum()):,} of them model genes")

    X = counts.tocsc()[:, pd.Index(symbols).get_indexer(matched["hao_symbol"])].tocsr()
    X.sort_indices()
    for column in ("donor", "time", "Batch", "celltype.l1", "celltype.l2", "celltype.l3", "Phase", "lane", "orig.ident"):
        metadata[column] = metadata[column].astype(str).astype("category")
    var = matched.set_index("our_symbol")
    var.index.name = None
    adata = ad.AnnData(X=X, obs=metadata, var=var)
    adata.uns["source"] = (
        "GSE164378 / GSM5008737 RNA_3P, raw counts, genes matched to the 13,692 PBMC3K genes; not normalized")

    found = content_sha256(adata)
    check(found == HAO_CONTENT_SHA256, f"matched dataset contents differ from the logged run ({found})")
    HAO_H5AD.parent.mkdir(parents=True, exist_ok=True)
    adata.write_h5ad(HAO_H5AD, compression="gzip")
    print(f"Wrote {display_path(HAO_H5AD)}: {adata.n_obs:,} cells x {adata.n_vars:,} genes, contents verified")


if __name__ == "__main__":
    main()
