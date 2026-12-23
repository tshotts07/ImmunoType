# ImmunoType Research Log

## Project Overview

**ImmunoType** is a computational immunology research project investigating whether machine learning can accurately classify peripheral blood mononuclear cell (PBMC) immune cell types from single-cell RNA sequencing (scRNA-seq) data while identifying the genes that contribute most strongly to model predictions.

## Core Research Question

> Can machine learning accurately classify PBMC immune cell types from scRNA-seq data, and which genes contribute most to those predictions?

This document records the scientific progress of the project. Each phase documents the research objectives, experiments, observations, decisions, and conclusions that guide the development of the analysis pipeline.

---

# Phase 0 — Preparation

## Objective

Prepare a reproducible research environment for computational analysis.

## Activities

- Created the ImmunoType repository.
- Established a reproducible directory structure.
- Configured the Python development environment.
- Designed the notebook organization around research objectives.

## Findings

No biological or computational findings were generated during this phase.

## Decisions

- Separate preprocessing, modeling, evaluation, and interpretation into distinct research phases.
- Record scientific decisions alongside code implementation.

## Status

**Complete**

---

# Phase 1 — Dataset Exploration

## Objective

Evaluate candidate PBMC datasets and determine their suitability for preprocessing development, supervised classification, and biological interpretation.

---

## PBMC3K Dataset

### Activities

Loaded the Scanpy PBMC3K dataset and examined:

- `adata.X`
- `adata.obs`
- `adata.var`
- `adata.uns`

### Dataset Dimensions

- **Cells:** 2,700
- **Genes:** 32,738

### Findings

- Contains full-transcriptome gene expression data.
- Does not include immune-cell annotations suitable for supervised machine learning.
- Appropriate for developing and validating a preprocessing workflow.

---

## PBMC68K Reduced Dataset

### Activities

Loaded `pbmc68k_reduced` and inspected its processed expression matrix, metadata, embeddings, and immune-cell labels.

### Dataset Dimensions

- **Cells:** 700
- **Genes:** 765

### Available Metadata

- Cell-type labels (`bulk_labels`)
- QC metrics
- PCA
- UMAP
- Highly variable genes
- Neighbor graph
- Marker-gene analysis

### Immune Cell Types

- Dendritic cells
- CD14+ monocytes
- CD19+ B cells
- CD4+ T-cell subsets
- CD8+ T-cell subsets
- CD56+ NK cells
- CD34+ progenitor cells

### Findings

- Suitable for supervised pipeline development.
- Already heavily preprocessed.
- Reduced feature space limits biological interpretation.
- Class imbalance should be considered during model evaluation.

## Phase 1 Decisions

- Use PBMC3K as the preprocessing development dataset.
- Use PBMC68K Reduced as the machine-learning development dataset.
- Transition to a larger annotated PBMC dataset for final experiments and biological interpretation.

## Status

**Complete**

---

# Phase 2 — Preprocessing

## Objective

Develop a transparent, reproducible, and scientifically justified preprocessing workflow for raw PBMC scRNA-seq data.

---

## 2.1 Preprocessing Audit of PBMC68K Reduced

### Objective

Determine the preprocessing state of the development dataset.

### Activities

- Inspected the AnnData object.
- Compared `adata.X` and `adata.raw.X`.
- Examined stored metadata.
- Investigated matrix formats.

### Findings

#### Matrix Structure

- `adata.X` is a dense scaled matrix.
- `adata.raw.X` is a sparse normalized expression matrix.
- No additional expression layers exist.

#### Confirmed Downstream Analyses

Metadata confirms:

- PCA
- Neighbor graph construction
- Louvain clustering
- Marker-gene identification using logistic regression

Marker analysis used:

- `groupby="bulk_labels"`
- `reference="rest"`
- `use_raw=True`

### Conclusion

PBMC68K Reduced is an analysis-ready dataset.

Normalization parameters cannot be directly recovered and therefore should not be assumed.

---

## 2.2 Proposed Preprocessing Workflow

1. Load raw counts.
2. Calculate quality-control metrics.
3. Inspect QC distributions.
4. Filter low-quality cells.
5. Filter low-information genes.
6. Normalize sequencing depth.
7. Log-transform expression values.
8. Identify highly variable genes.
9. Scale expression values.
10. Perform principal component analysis.
11. Prepare machine-learning feature matrices.

Each preprocessing step should have a biological or statistical justification.

---

## 2.3 Raw PBMC3K Inspection

### Dataset Structure

- 2,700 cells
- 32,738 genes
- Sparse CSR count matrix
- No cell metadata
- No stored preprocessing

### Conclusion

PBMC3K contains raw count data suitable for developing and validating a complete preprocessing pipeline.

---

## 2.4 Quality Control

### Quality Metrics

Quality control was based on:

- Total UMI counts per cell
- Number of detected genes per cell
- Percentage mitochondrial RNA
- Percentage ribosomal RNA (informational only)

Visual inspection and summary statistics showed:

- Most cells contained approximately 700–1,000 detected genes.
- Most cells contained approximately 1,500–3,000 total counts.
- Most cells contained approximately 2% mitochondrial RNA.
- Only a small number of mitochondrial outliers were observed.

Overall dataset quality appeared high.

Filtering thresholds were selected after examining the empirical distributions rather than relying solely on tutorial defaults.

---

## 2.5 Cell Filtering

### Candidate Thresholds

| Criterion | Cells Removed |
|-----------|--------------:|
| <200 genes | 0 |
| <300 genes | 15 |
| >2500 genes | 5 |
| >3000 genes | 2 |
| >5% mitochondrial RNA | 57 |
| >10% mitochondrial RNA | 6 |

### Final Criteria

Cells were retained only if they satisfied:

- ≥300 detected genes
- <5% mitochondrial RNA

### Rationale

Thresholds were selected using both published recommendations and the observed PBMC3K distributions.

High-gene-count cells were intentionally retained because elevated transcript complexity alone is insufficient evidence of doublets. Dedicated doublet-detection methods should be used instead.

### Filtering Outcome

| Metric | Value |
|--------|------:|
| Original cells | 2,700 |
| Remaining cells | 2,633 |
| Removed cells | 67 |
| Percentage removed | 2.48% |

### Conclusion

Only a small proportion of cells required removal, indicating that PBMC3K is a high-quality dataset.

---

## 2.6 Gene Filtering

### Candidate Thresholds

| Minimum Cells | Genes Removed |
|--------------|--------------:|
| 1 | 16,132 |
| 3 | 19,046 |
| 5 | 20,192 |
| 10 | 21,620 |

### Final Criterion

Genes were retained only if detected in **three or more cells**.

### Rationale

Gene filtering was treated strictly as technical quality control.

Genes observed in only one or two cells provide insufficient observations for reliable downstream statistical analysis while substantially increasing matrix sparsity.

This filtering step **does not imply biological irrelevance**.

Biological importance will instead be determined later using:

- Highly variable gene selection
- Machine-learning models
- SHAP feature attribution

### Filtering Outcome

| Metric | Value |
|--------|------:|
| Original genes | 32,738 |
| Remaining genes | 13,692 |
| Removed genes | 19,046 |
| Percentage removed | 58.18% |

### Conclusion

Although more than half of the genes were removed, over 13,000 genes remained, preserving substantial biological information while reducing technical noise.

---

## 2.7 Library-Size Normalization

### Objective

Correct for differences in sequencing depth between individual cells.

### Method

Counts were normalized using Scanpy's total-count normalization with a target library size of **10,000 counts per cell**.

### Rationale

Observed differences in total counts largely reflect sequencing depth rather than biological variation.

Normalization places all cells on a common scale, allowing biologically meaningful comparisons of gene expression.

Raw filtered counts were preserved in:

```python
adata.layers["counts"]
```

before normalization.

### Verification

Median total counts after normalization:

- **10,000 counts per cell**

### Conclusion

Sequencing-depth differences were successfully removed while preserving filtered raw counts for future analyses.

---

## 2.8 Log Transformation

### Objective

Reduce the extreme right-skew of count data and stabilize variance.

### Method

Applied the natural logarithm transformation:

```
log(1 + x)
```

using:

```python
sc.pp.log1p()
```

### Rationale

scRNA-seq count data are highly skewed because a small number of genes are expressed at very high levels.

Log transformation compresses extreme expression values while preserving relative biological differences.

### Verification

Observed expression values ranged approximately from:

- Minimum: **0**
- Maximum: **7.47**

which is consistent with expected log-transformed expression values.

### Conclusion

Expression values were successfully transformed into a scale appropriate for downstream statistical analyses.

---

## 2.9 Highly Variable Gene Selection

### Objective

Reduce feature dimensionality while retaining genes that capture the greatest biological variation.

### Method

Highly variable genes were identified using the **Seurat** method implemented in Scanpy.

Parameters:

- Top genes: **2,000**
- `subset=False`

### Results

Selected highly variable genes:

- **2,000**

Representative highly variable genes included:

- ISG15
- TNFRSF4
- CPSF3L
- ATAD3C
- RER1

### Rationale

Highly variable genes capture biological heterogeneity more effectively than uniformly expressed genes.

Feature selection at this stage reduces computational complexity while preserving information relevant for downstream clustering and supervised learning.

Importantly, this step represents statistical feature selection rather than biological interpretation.

### Conclusion

The feature space was reduced from **13,692 genes** to **2,000 highly informative genes** for downstream analyses.

### Scope Note

Early planning considered comparing multiple HVG counts (e.g., 1,000 and 3,000) before settling on a final value. In practice, 2,000 was fixed at this step and used unchanged through every downstream phase: clustering, all four ML models, and gene interpretation. The planned comparison was never run. This is a real scope reduction, not a value that was tested and selected, and should be described that way if the choice is questioned.

---

## 2.10 Feature Scaling

### Objective

Standardize gene expression values prior to principal component analysis.

### Method

Expression values were centered and scaled to unit variance using:

```python
sc.pp.scale(max_value=10)
```

Values exceeding ±10 standard deviations were clipped.

### Verification

- Matrix converted from sparse to dense.
- Mean ≈ 0
- Standard deviation ≈ 0.91
- Minimum = -10
- Maximum = 10

The slight reduction in standard deviation reflects clipping of extreme values.

### Rationale

Scaling ensures that highly expressed genes do not dominate PCA solely because of their magnitude.

### Conclusion

The dataset was successfully standardized for dimensionality reduction.

---

## 2.11 Principal Component Analysis

### Objective

Summarize the major sources of variation within the highly variable genes.

### Method

Principal component analysis was performed using the ARPACK SVD solver.

### Results

Generated:

- 50 principal components
- PCA embedding for all 2,633 cells
- Principal-component loading vectors for all 2,000 highly variable genes

The variance-ratio plot showed:

- PC1 explains the largest proportion of variance.
- Variance decreases rapidly across the first several principal components.
- An elbow appears approximately between PCs 8 and 10.
- Later components contribute progressively smaller amounts of variation.

### Rationale

PCA provides a compact representation of the dominant variation within the dataset and serves as the foundation for downstream visualization and neighborhood graph construction.

For this project, PCA is treated primarily as an exploratory analysis rather than the feature representation used for supervised classification.

### Conclusion

Principal component analysis successfully captured the major structure of the PBMC dataset while preserving gene-level features for future machine-learning models.

---

## 2.12 Processed Dataset

### Saved Outputs

The fully processed dataset was saved as:

```
data/processed/pbmc3k_preprocessed.h5ad
```

The saved object contains:

- 2,633 cells
- 2,000 highly variable genes
- Raw normalized expression matrix (`.raw`)
- Preserved filtered counts layer (`layers["counts"]`)
- PCA embeddings
- PCA loading vectors

The dataset was successfully reloaded to verify reproducibility.

---

## Phase 2 Decisions

- Preserve filtered raw counts before normalization.
- Preserve normalized full-gene expression in `.raw`.
- Select 2,000 highly variable genes using the Seurat method.
- Scale only the highly variable genes.
- Perform PCA for exploratory analysis and downstream visualization.
- Reserve gene-level expression matrices (not principal components) for final supervised machine-learning models to maximize biological interpretability.

---

## Phase 2 Summary

A complete preprocessing workflow was successfully developed for raw PBMC3K scRNA-seq data.

The workflow:

- Filters low-quality cells.
- Removes extremely sparse genes.
- Corrects sequencing-depth effects.
- Stabilizes expression variance.
- Identifies biologically informative genes.
- Standardizes expression values.
- Computes principal components.
- Produces a reproducible analysis-ready dataset suitable for downstream exploratory analysis and machine-learning experiments.

## Status

**Complete**

---

## Phase 3 — Cell-Type Annotation and Dataset Preparation

### Objective

Establish cell-type labels for the preprocessed PBMC3K dataset via clustering and marker-based annotation, producing a training dataset for supervised classification.

### Activities

- Explored PCA structure from the Phase 2 checkpoint.
- Constructed a neighborhood graph and generated UMAP visualizations.
- Performed Leiden clustering.
- Compared cluster-specific differential expression against canonical PBMC markers from CellMarker 3.0 (`src/canonical_markers.py`), using normalized marker-overlap scoring (`src/cluster_annotation.py`: `compare_clusters_to_reference()` / `score_cluster_matches()`, core markers weighted 2x).
- Validated ambiguous scoring results against marker-expression dot plots.
- Assigned final cell-type labels and prepared the annotated dataset for machine-learning use.

### Findings

The marker-overlap score alone was not treated as sufficient to assign a label; it was used as a candidate ranking, then checked against expression-level evidence per cluster:

- **Cluster 0** — DE genes and marker-overlap scoring supported CD4-like T cell identity; no ambiguity.
- **Cluster 2** — the automated marker-overlap score favored FCGR3A monocytes, but the marker-expression dot plot showed the CD14 monocyte core markers more clearly expressed across the cluster. This was the one genuinely ambiguous case in the phase (CD14 vs. FCGR3A monocytes are transcriptionally similar and CellMarker 3.0's marker sets for the two overlap), and the dot-plot evidence was weighted over the scalar score.
- **Cluster 3** — a strong PPBP/PF4 signature unambiguously supported platelet identity.
- Clusters 1, 4, and 5 (B cells, NK cells, Dendritic cells) were supported consistently by both the marker-overlap score and DE genes, with no ambiguity requiring dot-plot resolution.

### Final Cell-Type Annotations

| Cluster | Cell type |
|---|---|
| 0 | CD4 T cells |
| 1 | B cells |
| 2 | CD14 Monocytes |
| 3 | Platelets |
| 4 | NK cells |
| 5 | Dendritic cells |

### Phase 3 Decisions

- Treat the marker-overlap scoring system as a candidate-ranking method, not an automatic ground-truth classifier; final assignment is a judgment call informed by the score plus DE genes plus dot-plot validation.
- For Cluster 2, assign CD14 Monocytes (not FCGR3A Monocytes, despite the higher automated score) based on marker-expression dot-plot validation.

### Rationale

A single scalar overlap score cannot distinguish two transcriptionally similar cell types whose canonical marker sets partially overlap, which is exactly what happened between CD14 and FCGR3A monocytes in Cluster 2; the score alone would have produced the wrong label. Requiring dot-plot validation whenever the score-based ranking is close catches this kind of case that a fully automated argmax over scores would miss, at the cost of the annotation step not being fully reproducible from the score alone. This caveat carries forward into Phase 4/5: the resulting six-class labels are derived (Leiden + DE + marker scoring + manual validation), not independent ground truth, and "accuracy" against them should be read as reproduction of these derived labels.

### Status

**Complete**

---

## Phase 4 - Model Training

### Split Design

Early planning called for a three-way 70/15/15 train/validation/test split. What was implemented instead was a single stratified 80/20 train/test split (2,106/527 cells), reused identically across all four models so the final comparison is apples-to-apples. Cross-validation on the training partition covers the validation role for Logistic Regression, Random Forest, and XGBoost. Only the PyTorch NN needed a separate, static validation set, and that was carved out of the training partition itself via a further 80/20 split (1,684/422 cells, see PyTorch Feedforward Neural Network below), not from a project-wide three-way split.

Correction (2026-11-24): an earlier version of this section said the 527-cell held-out test set was touched exactly once per model, at the very end. That was not accurate. Default Logistic Regression, XGBoost, and Random Forest were each scored on the test set (`05_machine_learning.ipynb` cells 7, 13, and 17, cell numbers from before the 2026-11-24 restructure at the end of this log) before cross-validation and the Logistic Regression grid search were run, and the tuned Logistic Regression was then scored on the test set a second time (cell 28). The grid search selected `C` from training-only cross-validation, not from test scores, but Logistic Regression's test set was still viewed twice, and the evaluation order does not follow this project's convention that the held-out split is reserved for final evaluation only. The PyTorch NN was scored on the test set once, after all architecture and training decisions were made on its validation split.

Model: Logistic Regression
Features: 2,000 HVGs
Training cells: 2,106
Held-out cells: 527
Classes: 6
Accuracy: 98.48%
Macro F1: 98.9%
Weighted F1: 98.5%

Logistic regression and XGBoost both achieved high classification performance on the PBMC3K held-out test set. Logistic regression performed slightly better overall, achieving 98.5% accuracy compared with 97.9% for XGBoost. Most errors from both models involved confusion between CD4 T cells and NK cells. Performance estimates for dendritic cells and especially platelets should be interpreted cautiously because these classes contained very few test samples.

The cross-validation results show that logistic regression performs consistently well across different subsets of the training data. The model averaged about 98% accuracy, suggesting that its strong performance was not caused by one lucky train/test split. Performance varied more for the rare cell types, which is expected because there are very few examples of those cells.

Original logistic regression had 98.48% accuracy and 0.989 macro F1. After tuning regularization to C=0.01, reached 98.67% accuracy and 0.990 macro F1. Small test-set improvement; the tuning was selected using cross-validation rather than the test set. This was nonetheless the second test-set evaluation of Logistic Regression (default in cell 7, tuned in cell 28), so the 0.9867 figure is not a single untouched-test-set estimate.

## PyTorch Environment Issue (Neural Network Setup)

While preparing tensors and DataLoaders for the PyTorch feedforward neural-network baseline, the kernel hung indefinitely on the first `torch.tensor()` call. No error or traceback was produced; the kernel process showed near-zero CPU activity.

The hang occurred specifically when this was the first PyTorch operation executed after the Logistic Regression, XGBoost, and Random Forest fits and their `n_jobs=-1` cross-validation/grid-search steps had already run earlier in the same session.

### Diagnosis

Checkpoint print statements isolated the hang to the tensor-conversion line itself rather than to the surrounding data (array shapes and dtypes were confirmed correct beforehand). `KMP_DUPLICATE_LIB_OK=TRUE`, the standard fix for duplicate-OpenMP-runtime conflicts, was tried first and did not resolve it, ruling that out as the cause.

The remaining explanation: PyTorch's CPU thread pool initializes lazily on first use. scikit-learn/XGBoost's `n_jobs=-1` calls use joblib's process-based backend, which forks worker processes. Initializing PyTorch's thread pool for the first time *after* that forking had already happened deadlocked instead of erroring.

### Fix

Added, immediately after `import torch` and before any `n_jobs=-1` fit or CV call:

```python
torch.set_num_threads(1)
_ = torch.zeros(1) + torch.zeros(1)  # forces thread-pool init while the process is still single-threaded
```

This forces PyTorch's thread pool to initialize while the process is still single-threaded, before joblib forks any workers.

### Verification

After the fix and a full kernel restart, tensor/dataset/DataLoader construction (1,684 training cells, 422 validation cells, batch size 64) completed immediately: 27 training batches, 7 validation batches, matching the expected split sizes exactly.

See `docs/developer_guide.md` (Troubleshooting → "PyTorch Hangs on First Tensor Op (macOS)") for the reusable fix.

## PyTorch Feedforward Neural Network

### Architecture

A feedforward network was trained on the same 2,000-HVG feature space (standardized) used by the other three models:

- Input: 2,000 features
- Hidden layers: 2,000 → 256 → 64, each with BatchNorm, ReLU, and dropout (p=0.4)
- Output: 6 classes (softmax via `CrossEntropyLoss`)
- Optimizer: Adam, lr=1e-3, weight_decay=1e-4
- Loss: `CrossEntropyLoss` weighted by inverse class frequency (`compute_class_weight("balanced")`), matching the `class_weight="balanced"` setting used for Logistic Regression and Random Forest, needed given the extreme class imbalance (Platelets: 7 training cells; Dendritic cells: 34)
- Batch size: 64
- Random seed: 42 (`torch.manual_seed(42)`)

### Deviation from the Originally Discussed Design

Early discussion had sketched a simpler, single-hidden-layer network (2,000 → 128 → 6). The two-hidden-layer 2,000 → 256 → 64 → 6 architecture actually implemented was a mid-implementation change, made before a review step rather than after one. It is defensible on the evidence rather than on assumption alone: BatchNorm, dropout (p=0.4), and early stopping together provided enough regularization that the added capacity did not overfit on only 1,684 training rows. Validation macro F1 (0.995) and test macro F1 (0.985) stayed close (see Results below), and that gap, not the architecture choice by itself, is the actual evidence against overfitting.

Output is raw logits, not `Linear → Softmax`. `CrossEntropyLoss` applies softmax internally, so stacking an explicit `Softmax` layer on top would double-apply it and distort the loss landscape. Early hand-written project notes had specified `Linear → Softmax` paired with `CrossEntropyLoss`; this was caught and corrected before implementation.

### Training/Validation Split

Following the reproducibility requirement that NN architecture and training decisions use only the train/validation split, not the held-out test set:

- NN training cells: 1,684
- Validation cells: 422
- Both splits were stratified on the encoded label and retained all six classes (minimum 5 Platelets in training, 2 in validation).

### Training

Early stopping on validation macro F1 (patience=15 epochs, max 100 epochs) stopped training at **epoch 29**, restoring the weights from the best epoch.

- Best validation macro F1: 0.995
- Validation accuracy at best epoch: 0.993

Validation-set classification report (used only to confirm the architecture, not as a final result):

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| B cells | 1.000 | 1.000 | 1.000 | 55 |
| CD14 Monocytes | 1.000 | 1.000 | 1.000 | 102 |
| CD4 T cells | 0.995 | 0.989 | 0.992 | 188 |
| Dendritic cells | 1.000 | 1.000 | 1.000 | 7 |
| NK cells | 0.971 | 0.985 | 0.978 | 68 |
| Platelets | 1.000 | 1.000 | 1.000 | 2 |

### Held-Out Test Set Result (Final, One-Time Evaluation)

| Metric | Value |
|---|---:|
| Accuracy | 97.91% |
| Macro F1 | 0.985 |
| Weighted F1 | 0.979 |

Per-class performance on the 527-cell held-out test set:

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| B cells | 0.971 | 1.000 | 0.986 | 68 |
| CD14 Monocytes | 1.000 | 1.000 | 1.000 | 128 |
| CD4 T cells | 0.983 | 0.970 | 0.976 | 235 |
| Dendritic cells | 1.000 | 1.000 | 1.000 | 9 |
| NK cells | 0.942 | 0.953 | 0.947 | 85 |
| Platelets | 1.000 | 1.000 | 1.000 | 2 |

### Four-Model Comparison (Held-Out Test Set)

| Model | Accuracy | Macro F1 | Weighted F1 |
|---|---:|---:|---:|
| Logistic Regression | 98.48% | 0.989 | 0.985 |
| PyTorch Feedforward NN | 97.91% | 0.985 | 0.979 |
| XGBoost | 97.91% | 0.921 | 0.979 |
| Random Forest | 97.53% | 0.896 | 0.975 |

Logistic Regression remains the strongest model overall, but the class-weighted PyTorch NN was the closest competitor and clearly outperformed XGBoost and Random Forest on macro F1, the metric most sensitive to the rare classes (Dendritic cells, Platelets). This suggests the NN's weighted loss handled class imbalance more effectively than XGBoost/Random Forest's tree-based class weighting on this small, high-dimensional (2,000-feature), imbalanced dataset. As with the other models, Dendritic cells and Platelets have very few test-set examples (9 and 2, respectively), so their per-class metrics should be interpreted cautiously.

### Conclusion

Phase 4 is complete: all four models (Logistic Regression, XGBoost, Random Forest, PyTorch feedforward NN) have been trained, cross-validated where applicable, and evaluated on the same held-out test set (once each for XGBoost, Random Forest, and the NN; twice for Logistic Regression, default and tuned; the three baseline models were scored before cross-validation, see the correction under Split Design). Logistic Regression is the leading model on this feature space and dataset size, with the NN as a strong second. Next steps move to Phase 5 (gene-level interpretation via coefficients/feature importance and SHAP).

## Phase 5 — Gene-Level Interpretation

### Logistic Regression Coefficients

#### Method

The tuned Logistic Regression model (`C=0.01`, from GridSearchCV) was used to extract per-class coefficients via `coef_` (shape: 6 classes x 2,000 HVGs). Because features were standardized (StandardScaler) before fitting, coefficient magnitudes are directly comparable across genes without needing to account for differing expression scales. For each cell type, the 15 genes with the largest positive coefficient (i.e., most strongly pushing predictions toward that class) were extracted.

Models, encoders, and gene names were loaded from `models/` (saved at the end of `05_machine_learning.ipynb`) rather than rerun, in `06_gene_interpretation.ipynb`.

#### Top Genes by Cell Type

| Cell type | Top genes (by coefficient) |
|---|---|
| B cells | CD79A, MS4A1, CD79B, HLA-DQA1, HLA-DRA, LINC00926, HLA-DQB1, CD74 |
| CD14 Monocytes | FTL, LST1, S100A9, FCN1, FTH1, S100A8, AIF1, TYROBP |
| CD4 T cells | FYB, MAL, LTB, TPT1, IL32, JUNB, TNFRSF4, AQP3 |
| Dendritic cells | FCER1A, CLEC10A, SERPINF1, ENHO, BIRC5, CD1C, CLEC4C, ZWINT |
| NK cells | NKG7, GZMK, CCL5, CST7, GZMA, CTSW, KLRG1, LYAR |
| Platelets | LY6G6F, TREML1, ITGA2B, AP001189.4, GP9, GNG11, SDPR, RP11-879F14.2 |

Full top-15 lists are in `06_gene_interpretation.ipynb`.

#### Comparison Against CellMarker 3.0 Reference

Four of six classes are dominated by canonical markers already used in Phase 3 annotation: B cells (CD79A/CD79B/MS4A1), CD14 Monocytes (S100A8/S100A9/LST1, FCER1G/TYROBP), NK cells (NKG7, granzymes, PRF1, GNLY), and Platelets (ITGA2B, PF4, GP9, GNG11) all recover their expected canonical signatures near the top of the list.

**Dendritic cells:** FCER1A, CLEC10A, and CD1C are genuine conventional-DC markers, but CLEC4C is a plasmacytoid-DC-specific marker, and several other top genes (BIRC5, TOP2A, ZWINT, KIAA0101) are cell-cycle/proliferation markers rather than DC-identity genes. This may indicate the 43-cell Dendritic cells cluster from Phase 3 is a mixed cDC/pDC population that Leiden clustering did not separate, or may be an artifact of the very small training sample (~34 cells) for this class. Flagged as a limitation rather than resolved here. `src/canonical_markers.py` defines conventional and plasmacytoid dendritic cells as two separate reference panels (`Dendritic_cells`: FCER1A, CD1C, CLEC10A, CST3; `Plasmacytoid_Dendritic_cells`: CLEC4C, GZMB, JCHAIN, IL3RA, TCF4), so CLEC4C appearing alongside the conventional-DC markers here is consistent with the merged-cluster explanation specifically, not just plausible in general.

**CD4 T cells:** the weakest signature of the six. Coefficient magnitudes are noticeably smaller than other classes, and canonical CD3D/CD3E do not appear in the top 15 (IL7R and CD2 do). This is consistent with CD4 T cells being the largest and most heterogeneous class (1,175 cells) and with the four-model comparison's confusion matrices, where CD4 T cells were the dominant source of misclassification (confused primarily with NK cells) across all four models.

#### Conclusion

Logistic Regression coefficients largely recover the canonical PBMC marker panel used for Phase 3 annotation, providing independent evidence that the model is learning biologically meaningful signal rather than dataset artifacts. The Dendritic cell and CD4 T cell signatures are less clean, plausibly reflecting real subpopulation heterogeneity within those Phase 3 clusters rather than a model or annotation error. Next: Random Forest/XGBoost feature importance, for comparison against these coefficient-based results.

### Random Forest / XGBoost Feature Importance

#### Method

Global feature importance (`feature_importances_`) was extracted from the saved Random Forest and XGBoost models (`06_gene_interpretation.ipynb`, loaded from `models/`). Unlike the Logistic Regression coefficients, tree-based importance is a single score per gene reflecting overall usefulness for splitting decisions across the whole ensemble. It is not broken down by cell type. Top 20 genes by importance were extracted for each model.

#### Top Genes by Importance

| Random Forest | XGBoost |
|---|---|
| NKG7 | CD79A |
| HLA-DRB1 | FTL |
| FTL | HLA-DRA |
| CD79A | SERPINF1 |
| CD74 | NKG7 |
| HLA-DRA | HLA-DRB1 |
| HLA-DPB1 | CST3 |
| FTH1 | CLEC10A |
| GPX1 | CST7 |
| HLA-DPA1 | KIAA0101 |

Full top-20 lists for both models are in `06_gene_interpretation.ipynb`.

#### Cross-Model Consistency

CD79A and NKG7 rank at or near the top in all three interpretation methods tried so far (Logistic Regression coefficients, Random Forest importance, XGBoost importance): three structurally different algorithms (linear, bagged trees, boosted trees) independently converging on the same two genes as maximally decisive. Treated as strong evidence these two genes are genuinely central to distinguishing B cells and NK cells respectively, not an artifact of any one model.

#### Dendritic Cell Proliferation Signature — Reinforced

The proliferation-gene signature flagged in the Logistic Regression DC coefficients (BIRC5, TOP2A, ZWINT, KIAA0101) reappears independently in XGBoost's global importance list (KIAA0101, ZWINT, STMN1, SMC2, CKS1B), alongside genuine DC markers (SERPINF1, CLEC10A, FCER1A, ENHO). Two structurally unrelated models surfacing the same proliferation signature tied to the same 43-cell cluster raises this from a single-model coincidence to a candidate real finding. Not resolved here; flagged as follow-up work (e.g., checking MKI67/proliferation-marker expression specifically within the Dendritic cell cluster) rather than investigated further in this pass.

#### MHC-II Genes in Global Importance

Both models rank several MHC-II genes highly (HLA-DRA, HLA-DRB1, HLA-DPA1, HLA-DPB1, HLA-DQA1, HLA-DQB1, CD74). This reflects the global nature of tree importance: these genes are useful for distinguishing antigen-presenting cells (B cells, monocytes, dendritic cells) from non-APCs (T cells, NK cells, platelets) across many decision splits, rather than being specific to any single cell type the way NKG7 is specific to NK cells. Not a modeling error, expected behavior for a global (non-per-class) importance measure, and worth noting explicitly so it doesn't read as the model being confused.

#### Minor Note

Random Forest's list includes some broadly/ubiquitously expressed genes (MALAT1, OAZ1, GPX1) without clear cell-type-identity meaning, a known tendency of tree importance to reward genes with high, reliable expression variance generally, not just biologically specific markers.

#### Conclusion

Global feature importance from both tree-based models is broadly consistent with the Logistic Regression coefficient results and with each other, particularly for CD79A and NKG7. The Dendritic cell proliferation signal is now a two-model finding rather than a single-model curiosity. Next: SHAP analysis, to get per-class attribution from the tree models (and the NN) comparable to what Logistic Regression coefficients already provide directly.

### Random Forest SHAP Attribution

#### Method

`shap.TreeExplainer` (shap 0.52.0) was used to compute per-class SHAP values for the Random Forest model, in `06_gene_interpretation.ipynb`. A 300-cell background/foreground sample was drawn from the training set via a stratified `train_test_split` (`stratify=y_train_encoded, random_state=42`), so that the rare classes remained represented in proportion to their true training frequency (Dendritic cells: 5/300, Platelets: 1/300, directly reflecting how rare these classes are in the full training set: 34 and 7 cells respectively).

This step surfaced three distinct, non-obvious bugs, each documented here so they aren't repeated in the XGBoost/NN SHAP work that follows.

**Bug 1 — flat expected values from a missing background dataset.** The first `TreeExplainer` construction (`shap.TreeExplainer(rf_model)`, no `data=` argument) produced `expected_value` flat at ~0.1667 for all six classes, regardless of true class frequency. Root cause, confirmed by reading the shap source directly: with no background data, `feature_perturbation` defaults to `"tree_path_dependent"`, and `expected_value` is computed from the ensemble's internal root-node values — which are themselves computed under `class_weight="balanced"` (used to fit `rf_model`, matching Logistic Regression and Random Forest elsewhere in Phase 4). Balanced weighting is defined so every class's total weight is equal, so the weighted root-node proportion is exactly 1/6 for a 6-class problem, independent of real class counts. This is unrelated to `model_output`: for `RandomForestClassifier` specifically, `model_output="raw"` and `model_output="probability"` are numerically identical, since sklearn RF's native tree output is already probability-space (confirmed empirically and in source). Fixed by supplying a real background dataset (`data=X_sample`), which switches to `feature_perturbation="interventional"` and computes `expected_value` from actual predictions on that data.

**Bug 2 — silent, non-stratified re-subsampling of the background.** Passing `X_sample` (the stratified 300-cell set) directly as `data=` wraps it in `shap.maskers.Independent` with its *default* `max_samples=100`, which silently re-subsamples down to 100 cells via a plain non-stratified shuffle (`shap.utils.sample`, internally fixed `random_state=0`, independent of the notebook's own seed). Checked directly: this subsampling dropped Platelets from 1/300 to 0/100 and Dendritic cells from 5/300 to 2/100 in the actual background used, silently defeating the entire purpose of stratifying. Fixed by constructing the masker explicitly: `shap.maskers.Independent(X_sample, max_samples=300)`.

**Bug 3 — mean signed SHAP collapses to ~0 when foreground equals background.** After fixing 1 and 2, `expected_value` was correctly calibrated (see Results below), but averaging *signed* SHAP values across all 300 samples (mixed classes) produced per-gene means on the order of 1e-19 — floating-point noise, not signal. Per-sample SHAP additivity was verified to hold correctly (`expected_value + shap_values[i].sum() ≈ predict_proba(X_sample[i])` to ~1e-8), so the underlying computation was not broken, the issue is specific to averaging across the same population used as the background: since interventional SHAP values are deviations from the background's own expected value, and here foreground = background = the same mixed-class 300 cells, the mean deviation from the mean is zero by construction, independent of biology. Fixed by restricting the average to the subset of samples truly labeled as class *K* before averaging signed SHAP values for class *K*. That subset is not representative of the full background, so it does not cancel, and it preserves the same signed "genes pushing toward *K*" interpretation as the Logistic Regression coefficients (rather than switching to mean-|SHAP|, which would conflate genes that push toward a class with genes that push away from it).

#### Verification

Expected value by class vs. true frequency in the 300-cell sample, after fixing bugs 1 and 2:

| Class | Expected value | True frequency |
|---|---:|---:|
| B cells | 0.1411 | 0.1300 |
| CD14 Monocytes | 0.2382 | 0.2433 |
| CD4 T cells | 0.4072 | 0.4467 |
| Dendritic cells | 0.0242 | 0.0167 |
| NK cells | 0.1856 | 0.1600 |
| Platelets | 0.0037 | 0.0033 |

Tracks true frequencies closely, confirming the fix (previously flat at 0.1667 for every class).

#### Results — Top Genes by True-Label-Restricted Mean SHAP

| Cell type (n) | Top genes |
|---|---|
| B cells (n=39) | CD74, HLA-DRA, CD79A, HLA-DRB1, CD79B, HLA-DPB1, HLA-DPA1, HLA-DQA1, MS4A1 |
| CD14 Monocytes (n=73) | FTL, FTH1, TYROBP, CST3, LYZ, S100A9, LST1, AIF1, S100A8 |
| CD4 T cells (n=134) | NKG7, HLA-DRB1, HLA-DRA, CD74, HLA-DPB1, FTL, TYROBP, HLA-DPA1, CST3 |
| Dendritic cells (n=5) | HLA-DPA1, HLA-DQA1, FCER1A, HLA-DRA, CD74, HLA-DRB1, HLA-DPB1, CST3 |
| NK cells (n=48) | NKG7, CCL5, CST7, GZMA, CTSW, B2M, PRF1, GNLY, GZMK |
| Platelets (n=1) | TUBB1, GPX1, MPP1, PPBP, SDPR, GNG11, PF4, SPARC, NAP1L1 |

Full top-15 lists are in `06_gene_interpretation.ipynb`. **n is reported explicitly because it varies by two orders of magnitude across classes** (134 down to 1). Dendritic cells (n=5) and especially Platelets (n=1) should be read as illustrative, not as reliable per-gene rankings; a single cell's SHAP attribution is not an average of anything.

#### Comparison Against Prior Methods

B cells, CD14 Monocytes, and NK cells are consistent with both the Logistic Regression coefficients and the Random Forest/XGBoost global feature importance reported above (CD74/HLA-DRA/CD79A for B cells; FTL/FTH1/TYROBP for CD14 Monocytes; NKG7/CCL5/CST7/GZMA for NK cells).

**CD4 T cells** again shows the weakest, least cell-type-specific signature. As with the coefficients, no canonical CD4 marker appears at the top; instead NKG7 (an NK cell gene) and MHC-II genes dominate. This is now the third independent method (coefficients, RF/XGBoost global importance, and now RF SHAP) converging on the same finding: CD4 T cells lack a clean gene-level signature in this feature space, consistent with this being the largest, most heterogeneous class (1,175 cells) and the dominant source of cross-model misclassification (primarily with NK cells) noted in the Phase 4 four-model comparison.

This overlap is not just a modeling artifact. `src/canonical_markers.py`'s `CD8_T_cells` reference entry lists NKG7, CCL5, GZMH, and GZMK as supporting markers, the same genes that define the NK cell signature elsewhere in the same file. Because the current six-class scheme has no separate CD8 category (see Phase 3), a cytotoxic or NKT-like subpopulation within the coarse "CD4 T cells" Leiden cluster would be expected to carry these NK-shared markers by the reference's own definition. That reframes the finding: the model is very plausibly picking up a real, reference-documented marker overlap between two lymphocyte subtypes that this project's current cell-type taxonomy does not separate, rather than being confused.

**Platelets and Dendritic cells** are not treated as new findings here given n=1 and n=5. The genes surfaced (TUBB1/GPX1/PPBP/GNG11/PF4/SPARC for Platelets; HLA-DPA1/FCER1A/CD74 for Dendritic cells) are plausible and partially overlap with the coefficient-based results, but the sample sizes are too small to draw conclusions from independently.

#### Conclusion

Once correctly configured (real background data, explicit `max_samples` matching the intended stratified sample, and true-label-restricted averaging to avoid foreground/background cancellation), Random Forest SHAP attribution is consistent with the Logistic Regression coefficients and tree-based feature importance for the four well-supported classes (B cells, CD14 Monocytes, CD4 T cells, NK cells), and reinforces the CD4 T cell heterogeneity finding as a three-method signal rather than a single-model artifact. Next: XGBoost and PyTorch NN SHAP attribution, applying the same background/masker/true-label-restriction approach from the start.

### XGBoost SHAP Attribution

#### Method

The same stratified 300-cell background and true-label-restricted mean signed SHAP methodology used for Random Forest above was applied to the saved XGBoost model (`xgb_model`), in `06_gene_interpretation.ipynb`.

Two distinct configuration bugs were hit and fixed here, different from the three Random Forest bugs documented above.

**Bug 1: SHAP could not resolve the model's objective in probability space.** Constructing `shap.TreeExplainer(xgb_model, data=xgb_masker, model_output="probability")` raised an exception. The model's objective was confirmed correct in three separate places (`xgb_model.objective`, `xgb_model.get_xgb_params()["objective"]`, and the Booster's own config), all reporting `multi:softprob`. This is a SHAP-side detection failure with this XGBoost/SHAP version combination, not a problem with the model itself. Fixed by using the default `"raw"` output space instead of requesting `"probability"`.

**Bug 2: a stale `enable_categorical` flag blocked background-based explanation.** Passing a background dataset then raised `NotImplementedError` from a stale `enable_categorical=True` flag on the model object, despite `feature_types` showing no categorical features anywhere in the 2,000-gene continuous feature matrix. Fixed with `feature_perturbation="tree_path_dependent"`, the fallback SHAP's own error message pointed to. Unlike Random Forest, where `tree_path_dependent` gave a biased baseline (Random Forest Bug 1 above) because of `class_weight="balanced"`, using it here is legitimate: XGBoost received no class-weight-style reweighting during training, so `tree_path_dependent`'s root-node values reflect real learned base rates rather than an artificially flattened baseline.

#### Verification

Two checks were run before any gene-level result was examined:

- **Additivity.** Summing each sample's SHAP values plus the explainer's expected value reproduces the Booster's raw margin output (`predict(output_margin=True)`) to a maximum reconstruction error of 6.67572e-06 across all 300 samples and six classes.
- **Calibration.** Mean predicted probability (softmax of the raw margins) matches the true class frequency in the same 300-cell sample within 0.0002 on every class: B cells 0.1301 vs. 0.1300, CD14 Monocytes 0.2432 vs. 0.2433, CD4 T cells 0.4467 vs. 0.4467, Dendritic cells 0.0168 vs. 0.0167, NK cells 0.1599 vs. 0.1600, Platelets 0.0034 vs. 0.0033.

Both checks passed cleanly, ruling out the same class of flat or miscalibrated expected-value failure found in Random Forest Bug 1, before trusting the gene-level results below.

#### Results: Top Genes by True-Label-Restricted Mean SHAP

| Cell type (n) | Top genes |
|---|---|
| B cells (n=39) | CD79A, CD74, CD79B, MS4A1, CD37, HLA-DQB1, CST3, HLA-DQA1, TYROBP |
| CD14 Monocytes (n=73) | FTL, CST3, S100A9, S100A6, LST1, FCN1, S100A8, FTH1, TYROBP |
| CD4 T cells (n=134) | HLA-DRA, NKG7, HLA-DRB1, CCL5, CYBA, IL32, GZMK, CD74, LTB |
| Dendritic cells (n=5) | FCER1A, CLEC10A, SERPINF1, HLA-DPA1, FTL, MALAT1, H2AFY, HLA-DMA, PYCARD |
| NK cells (n=48) | NKG7, CST7, CTSW, CCL5, GZMA, GZMK, COTL1, CD247, B2M |
| Platelets (n=1) | SDPR, GPX1, FERMT3, RGS18, TALDO1, RPS5, CCL5, C2orf88, RPL21 |

Full top-15 lists are in `06_gene_interpretation.ipynb`. As with the Random Forest pass, n varies by two orders of magnitude across classes (134 down to 1); Dendritic cells (n=5) and Platelets (n=1) should be read as illustrative, not as reliable per-gene rankings.

#### Comparison Against Prior Methods

FTL (CD14 Monocytes) and NKG7 (NK cells) are the top-ranked gene for their class in all three per-class methods: Logistic Regression coefficients, Random Forest SHAP, and XGBoost SHAP. CD79A is the top-ranked B cell gene in two of the three (Logistic Regression coefficients and XGBoost SHAP); Random Forest SHAP ranks CD74 first for B cells, with CD79A third. Random Forest and XGBoost global feature importance are not per-class rankings, so they support these genes as globally important but cannot place a gene first within a class. (Corrected 2026-11-24: an earlier version said all three genes were first across five independent methods.)

The CD4 T cell / NK cell overlap finding is strengthened here, not just repeated. The full CD4 T cell top-15 includes GZMK (rank 7) alongside NKG7 (rank 2) and CCL5 (rank 4); all three are genes `src/canonical_markers.py` lists as CD8 T cell markers, the same overlap already noted in the Random Forest SHAP comparison above. GZMA also appears, at rank 15, but it is not part of this project's CD8_T_cells or NK_cells marker panels in `src/canonical_markers.py`, so it is reported here without that grounding rather than folded into the same claim. The three verified genes still reinforce the hypothesis that an unresolved cytotoxic or CD8-like subpopulation exists within the "CD4 T cells" Leiden cluster, independent of which tree model computed the attribution.

The Dendritic cell proliferation genes flagged in the Logistic Regression coefficients and XGBoost global importance (BIRC5, TOP2A, ZWINT, KIAA0101) again do not appear here at n=5, matching their absence in the Random Forest SHAP pass. Two independent SHAP passes failing to surface the same genes at the same small sample size is more consistent with underpowered sampling than with genuine disagreement with the coefficient and importance findings.

#### Conclusion

XGBoost SHAP attribution is complete and cross-validated against the Logistic Regression coefficients, both models' global feature importance, and Random Forest SHAP. Only PyTorch NN SHAP attribution remains before Phase 5's interpretation work is finished.

Phase 5 closed (2026-12-23): PyTorch NN SHAP attribution is done, and the final gene interpretation is in "Eight-Class Gene Interpretation (2026-12-23)" below.

## Reproducibility Audit and Evaluation-Order Fix (2026-11-24)

### Stale Notebook State

On 2026-09-15, the PyTorch training cell of `05_machine_learning.ipynb` was re-run without re-creating the model, so training continued from already-trained weights (epoch 1 train loss 0.0146 instead of 1.1413, early stop at epoch 17 instead of 29). The models had already been saved before that re-run, so `models/pytorch_nn.pt` matched the committed notebook, not the working copy. The stale output was discarded and every notebook was re-executed top to bottom in a fresh kernel. All regenerated text outputs, all four saved models (maximum prediction or weight difference 0.0), the saved training arrays, and `pbmc3k_clustered_annotated.h5ad` (same cells, Leiden clusters, and labels) were identical to the 2026-09-15 versions, so the pipeline is deterministic end to end.

### Clean-Clone Reproduction

`scripts/download_data.py` now writes `data/raw/pbmc3k/pbmc3k_raw.h5ad` (10x Genomics "3k PBMCs from a Healthy Donor", Chromium v1.1.0, hg19, via `sc.datasets.pbmc3k()`) and checks its SHA-256 (`89a96f1b...a653a1`). `reproduce.sh` downloads the data and executes notebooks 01, 02, 03, 05, and 06 in order. From a fresh clone with a new virtual environment built from `requirements-lock.txt` (Python 3.12.13, scanpy 1.12.2, scikit-learn 1.9.0, xgboost 3.3.0, torch 2.13.0, shap 0.52.0, leidenalg 0.12.0, igraph 1.0.0), `reproduce.sh` completed in 237 seconds on an Apple Silicon Mac and reproduced every model and metric exactly.

### Evaluation Order

`05_machine_learning.ipynb` was reordered so that all cross-validation, Logistic Regression tuning, and NN training happen first on training data only, and each final model is scored on the test set exactly once at the end (cells 30 to 38). The default Logistic Regression is no longer scored on the test set; it is reported by 5-fold cross-validation only. Because every step is seeded, the reorder changed no saved model and no metric. The only change in reported numbers is that the four-model comparison now lists the tuned Logistic Regression (accuracy 0.9867, macro F1 0.9902, weighted F1 0.9867) instead of the default Logistic Regression (0.9848, 0.9888, 0.9848).

### Figures and Tests

All four confusion matrices (`05_machine_learning.ipynb` cells 31, 33, 35, and 37) and per-class Random Forest and XGBoost SHAP top-gene plots (`06_gene_interpretation.ipynb`) are now saved to `figures/`. The SHAP plots use the same true-label-restricted per-class means as the printed tables. The tuned Logistic Regression confusion matrix shows 7 errors out of 527: 2 CD4 T cells predicted as B cells, 2 CD4 T cells predicted as NK cells, and 3 NK cells predicted as CD4 T cells.

`tests/` contains 11 pytest tests (pytest 9.2.0): QC keeps 2,633 of 2,700 cells and 13,692 of 32,738 genes; the annotated checkpoint has the expected cells, 2,000 HVGs, and class counts; the split is 2,106/527, disjoint, stratified, and identical to the saved training array; and the saved tuned Logistic Regression reproduces the reported test accuracy (520/527) and macro and weighted F1 exactly. All 11 pass.

## Label Refinement Decision: Six Classes to Eight (2026-12-23)

### Decision

The classifier will use eight classes instead of six, adding CD8 T cells and CD16 Monocytes. This was decided before any retraining, from subclustering of the existing annotated checkpoint (`pbmc3k_clustered_annotated.h5ad`, expression from `adata.raw`). The question was prompted by the Phase 5 interpretation results, where cytotoxic genes (NKG7, CCL5, GZMK) appeared among the top CD4 T cell genes. No eight-class model had been trained when this was decided.

### Why

The "NK cells" Leiden cluster (425 cells) is mostly CD3D+ T cells. Subclustered at resolution 0.3, it split into a CD3D-high group of 267 to 274 cells and a CD3D-low group of 151 to 158 cells in 8 of 10 seeds (about 270 T and 155 NK). At resolution 0.3 with seed 42, the CD3D-high subcluster (271 cells) had CD3D in 87.5% of cells, CD3E in 74.2%, CD8A in 51.3%, CD8B in 37.6%, NKG7 in 98.5%, CCL5 in 96.7%, and GZMK in 60.1%.

The "CD14 Monocytes" Leiden cluster (639 cells) contains a stable CD16 monocyte group of about 170 cells (169 to 175 cells per seed at resolution 0.3, seeds 0 to 9). In the 168 cells that were in this group at all 10 seeds, FCGR3A was expressed in 96.4% of cells, MS4A7 in 78.0%, and CD14 in 17.9%.

### Relabelling Rule

The NK and CD14 Monocyte clusters are each subclustered on their own cells: 2,000 HVGs selected within the cluster (`flavor="seurat"`), scaling (`max_value=10`), PCA (`svd_solver="arpack"`), 15 neighbors on 30 PCs, and Leiden (`flavor="igraph"`, `n_iterations=2`) at resolution 0.3, repeated for seeds 0 to 9 (each seed sets PCA, neighbors, and Leiden). A subcluster is "high" for a gene if at least 50% of its cells express it (value above 0).

- NK cluster: cells in the CD3D-high group in at least 6 of 10 seeds become CD8 T cells; the rest stay NK cells.
- CD14 Monocyte cluster: the same vote with FCGR3A; cells in the FCGR3A-high group in at least 6 of 10 seeds become CD16 Monocytes; the rest stay CD14 Monocytes.

### Why a Vote

Seeds 2 and 7 split the NK cluster differently: only a smaller, GZMK-high part of the T cells separated as CD3D-high (161 and 178 cells), and the remainder merged with the NK cells. A single seed would therefore change the CD8 T class size by about 100 cells. A majority vote across 10 seeds removes that dependence.

### CD4 T Cells Unchanged

A 73-cell CD8B-enriched group in the CD4 T cluster (resolution 1.2, seed 42; CD8A 27%, CD8B 38%, CCR7 55%) was not stable. Its best-matching subcluster across seeds 0 to 9 overlapped it by a Jaccard index of only 0.15 to 0.54, and no cell was in the matched group at all 10 seeds. The CD4 T cell label is left as is.

### Limits

- "CD8 T cells" may include MAIT or gamma-delta T cells. MAIT markers did not form a distinct group (only 10 of 159 stable CD3D-high cells were KLRB1+ and SLC4A10+), and gamma-delta cells cannot be checked because TRDC, TRGC1, and TRGC2 are absent from the data, including the original 32,738-gene matrix.
- Some naive CD8 T cells probably remain in "CD4 T cells".
- The final eight-class counts will be recorded here once the rule is applied.

## Gene Selection Leak Measurement (2026-12-23)

The 2,000 HVGs were selected in `03_preprocessing.ipynb` on all 2,633 cells, before the train/test split, so feature selection saw the test cells. To measure the effect, the tuned Logistic Regression was refit with two gene sets on the same split as `05_machine_learning.ipynb` (2,106 train, 527 test; `test_size=0.20`, `random_state=42`, stratified), using the same pipeline and `GridSearchCV` as cells 9 and 16. Version A used the existing 2,000 HVGs. Version B used 2,000 HVGs selected on the training cells only (`flavor="seurat"`, same call as `03_preprocessing.ipynb` cell 34). The same call on all cells reproduced the existing gene set exactly, and Version A reproduced the reported result exactly (520/527).

| | A: all-cell HVGs | B: train-only HVGs |
|---|---|---|
| Best C | 0.01 | 0.01 |
| Test accuracy | 0.9867 (520/527) | 0.9829 (518/527) |
| Test macro F1 | 0.9902 | 0.9872 |

The two gene sets share 1,682 of 2,000 genes. 4 of 527 test predictions differed between A and B: A was correct and B wrong for 3 cells (one B cell and one NK cell predicted as CD4 T cells, one CD4 T cell predicted as an NK cell), and B was correct and A wrong for 1 (a CD4 T cell A predicted as an NK cell).

The difference (2 test cells; accuracy -0.0038, macro F1 -0.0030) is too small to separate from ordinary variation between two gene sets. From now on, HVGs will be selected on training cells only. This measures the gene selection leak only. The labels still come from clustering all cells, including the test cells, and that effect is not measured here.

## Eight-Class Retraining Results (2026-12-23)

The four models were retrained on the eight-class labels with the train-only gene selection. The split is unchanged in form (`test_size=0.20`, `random_state=42`, stratified on the eight labels; 2,106 train, 527 test), and the 2,000 HVGs are now selected on the training cells only (`05_machine_learning.ipynb` cells 4 and 5; 1,669 shared with the previous all-cell set). Model settings are unchanged except that 0.0001 and 0.001 were added to the Logistic Regression C grid. These results are not directly comparable with the six-class results above, because the labels, the split, and the gene set all changed.

### Final Class Counts

| Cell type | Cells | Train | Test |
|---|---:|---:|---:|
| CD4 T cells | 1,175 | 940 | 235 |
| CD14 Monocytes | 464 | 371 | 93 |
| B cells | 342 | 274 | 68 |
| CD8 T cells | 271 | 217 | 54 |
| CD16 Monocytes | 175 | 140 | 35 |
| NK cells | 154 | 123 | 31 |
| Dendritic cells | 43 | 34 | 9 |
| Platelets | 9 | 7 | 2 |

### Held-Out Test Results

| Model | Accuracy | Macro F1 | Weighted F1 |
|---|---:|---:|---:|
| Logistic Regression (tuned, C=0.0001) | 0.9734 | 0.9646 | 0.9734 |
| XGBoost | 0.9639 | 0.8970 | 0.9634 |
| Random Forest | 0.9639 | 0.8800 | 0.9622 |
| PyTorch Feedforward NN | 0.9545 | 0.9411 | 0.9540 |

These scores measure how well each model recovers cluster-derived labels, not independently verified cell types. Dendritic cells (9) and Platelets (2) have too few test cells for reliable per-class scores, and they strongly affect macro F1.

Logistic Regression was best on every measure. The order of the other three depends on the metric: XGBoost and Random Forest tie on accuracy, ahead of the NN; the NN is second on macro F1, ahead of XGBoost and Random Forest; and XGBoost leads Random Forest and the NN on weighted F1. The NN stopped early at epoch 28 with a best validation macro F1 of 0.9413.

### Logistic Regression Confusion Matrix

| True \ Predicted | B | CD14 Mono | CD16 Mono | CD4 T | CD8 T | Dendritic | NK | Platelets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B cells | 68 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CD14 Monocytes | 0 | 90 | 3 | 0 | 0 | 0 | 0 | 0 |
| CD16 Monocytes | 0 | 0 | 35 | 0 | 0 | 0 | 0 | 0 |
| CD4 T cells | 2 | 0 | 0 | 231 | 2 | 0 | 0 | 0 |
| CD8 T cells | 0 | 0 | 0 | 3 | 48 | 0 | 3 | 0 |
| Dendritic cells | 0 | 0 | 0 | 0 | 0 | 8 | 1 | 0 |
| NK cells | 0 | 0 | 0 | 0 | 0 | 0 | 31 | 0 |
| Platelets | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

The model misclassifies 14 of 527 test cells (513 correct). 11 of the 14 errors involve a boundary with one of the two new classes: 3 CD14 Monocytes predicted as CD16 Monocytes, 3 CD8 T cells predicted as CD4 T cells, 3 CD8 T cells predicted as NK cells, and 2 CD4 T cells predicted as CD8 T cells. The other 3 are 2 CD4 T cells predicted as B cells and 1 Dendritic cell predicted as an NK cell.

### Best C at the Grid Edge

GridSearchCV chose C=0.0001 (5-fold CV macro F1 0.9597), the smallest value in the grid. The grid was left unchanged: the test scores had already been seen when this was noticed, so extending the grid now would select C with knowledge of the test results.

## Eight-Class Gene Interpretation (2026-12-23)

`06_gene_interpretation.ipynb` was updated for the eight-class models: the SHAP figure grid is sized from the number of classes, hardcoded class counts were removed, and PyTorch NN SHAP was added. The NN is explained with `shap.DeepExplainer` on its 8 logits, using the saved model in eval mode, the scaled training inputs, the same 300-cell stratified training sample as the tree models, and a background of 100 stratified training cells outside that sample. SHAP values plus the expected value reproduce the logits with a maximum error of 2.2e-06 (logits range -9.35 to 11.82).

### Consistent-Gene Rule

For each class, the top 10 genes are taken from four per-class methods: positive Logistic Regression coefficients, and Random Forest, XGBoost and NN SHAP. SHAP genes are ranked by mean absolute SHAP value for that class's output over all 300 sample cells, and a gene's direction is the sign of the correlation between its expression and its SHAP value (+ means higher expression pushes towards the class). A gene is **consistent** only if it is in the top 10 of all four methods and its direction is + in all four. Global Random Forest and XGBoost importance is not per class and is not part of the rule. The SHAP figures rank by signed mean SHAP over each class's own cells, so their rankings can differ from the comparison tables.

Added later on 2026-12-23: this rule, including the top-10 cutoff, was set before any eight-class gene results were seen. Other cutoffs were not tested.

### Consistent Genes per Class

| Class (cells in sample) | Consistent genes |
|---|---|
| B cells (39) | CD74, CD79A, CD79B, HLA-DQA1, HLA-DRA, MS4A1 |
| CD14 Monocytes (53) | FCN1, LGALS2, LYZ, S100A8, S100A9 |
| CD16 Monocytes (20) | FCER1G, FCGR3A |
| CD4 T cells (134) | none |
| CD8 T cells (31) | CCL5, CST7, GZMA, GZMK, NKG7 |
| Dendritic cells (5) | HLA-DQA1 |
| NK cells (17) | GNLY, GZMB, PRF1 |
| Platelets (1) | none |

No gene is in all four CD4 T cell lists. The Logistic Regression list is positive by construction (LTB, TPT1, RPL13, IL7R, MAL, ...), while the SHAP lists are dominated by genes whose expression pushes away from CD4 T cells (HLA-DRA, NKG7, CD74, GZMA, CCL5, all -): the SHAP methods identify CD4 T cells mainly by the absence of other lineages' genes.

### Stability

Two variants were tested in a scratch copy, with the rule unchanged:

- Ranking SHAP by each class's own cells instead of all 300: every consistent gene stays except HLA-DRA for B cells; FTL (CD14 Monocytes), LST1 (CD16 Monocytes), FCER1A (Dendritic cells), SPON2 (NK cells) and PF4 (Platelets, 1 cell) appear.
- Repeating the main method on 300-cell samples drawn with seeds 1 and 2 (42 and 43 cells shared with the main sample; same class counts): every consistent gene stays in both; FTL (CD14 Monocytes, seed 1) and IL32 (CD8 T cells, seed 2) appear. NN additivity errors were 7.9e-06 and 2.7e-06.

### Marker Genes Not in the Feature Set

CD3D, CD8A, CD8B, CD14 and MS4A7 are not among the 2,000 training-selected genes, so no model can use or rank them. They were also absent from the earlier all-cell 2,000, so this is not caused by the switch to training-only gene selection. All five are present in `adata.raw`. CD3D defined the CD8 T cell relabelling, and CD14 names a class, but the classifiers separate these classes using other genes.

### Earlier Six-Class Claims That Change

- **NKG7 for NK cells.** Six-class: NKG7 was the top-ranked NK gene in the coefficients, RF SHAP and XGBoost SHAP. Eight-class: NKG7 is not a consistent NK gene (Logistic Regression rank 9, RF SHAP 2, XGBoost SHAP 1, absent from the NN top 10). It is a consistent CD8 T cell gene (rank 3, 1, 1 and 1). The six-class "NK cells" were about 64% CD8 T cells (271 of 425), which plausibly explains the earlier result. The consistent NK genes are GNLY, GZMB and PRF1.
- **FTL for monocytes.** Six-class: FTL was the top-ranked CD14 Monocyte gene in all three per-class methods. Eight-class: FTL is not consistent (Logistic Regression rank 9, RF SHAP 1, XGBoost SHAP 4, absent from the NN top 10). It appears only under own-cell ranking and in the seed-1 sample. The consistent CD14 Monocyte genes are FCN1, LGALS2, LYZ, S100A8 and S100A9.
- **Cytotoxic genes in CD4 T cells.** Six-class: NKG7, CCL5 and GZMK ranked high for CD4 T cells, read as evidence of a cytotoxic or CD8-like subpopulation inside the CD4 T cell cluster. Eight-class: these genes still rank high for CD4 T cells, but with direction - in every SHAP list where they appear (RF: NKG7, CCL5, CST7, GZMA; XGBoost: NKG7, GZMK, GZMA; NN: NKG7, CST7, GZMA, GZMK, CCL5). Higher expression pushes away from CD4 T cells, so their prominence reflects their absence in CD4 T cells. The signed own-cell ranking used for the six-class claim cannot tell these apart, and it still ranks NKG7 in the top 2 for CD4 T cells in the eight-class figures. This also fits the subclustering result: the CD8-enriched group inside the CD4 T cluster was not stable, and most of the identifiable CD8 T cells were inside the NK cluster; some naive CD8 T cells may remain in CD4 T cells.
- **"Five independent methods."** Already corrected on 2026-11-24 to three per-class methods. There are now four per-class methods (coefficients and three SHAP methods). They are not independent: all four come from models trained on the same cells, features and cluster-derived labels, and the three SHAP methods explain the same 300 cells.

### Limits

- FCGR3A helped define the CD16 Monocyte labels (the relabelling vote used FCGR3A expression), so FCGR3A being a consistent CD16 Monocyte gene is partly circular.
- The same trained models were used throughout. The stability tests vary the ranking and the explained sample, not the models or the training data.
- Dendritic cells (5 cells in the sample, 9 in the test set) and Platelets (1 and 2) are descriptive only.

## External Validation Plan: Hao 2021 PBMC (2026-12-23)

This plan was fixed before any expression data was downloaded and before any prediction was made. Only the 3' cell metadata had been inspected.

### Dataset

GSE164378 (Hao et al. 2021), 3' data: 161,764 cells, 8 donors (P1 to P8), time points 0, 2 and 7 as coded in the metadata. Day 0 has 53,364 cells, of which 50,832 have a mapped label. Metadata file: `GSE164378_sc.meta.data_3P.csv.gz`, SHA-256 `eaf9acf53cf24c86ebf6228ebef4f0bf682c5ea8c7018a3aa42a386a28f232ab`. Expression will come from GSM5008737 (RNA_3P matrix, barcodes, features).

Unknown at the time of writing: the gene ID type and annotation version, whether the matrix holds raw integer counts, and whether its barcodes match the metadata. These are checked before any prediction. If the matrix is not raw counts or the barcodes do not match, work stops.

### Label Map (`celltype.l2`)

| Hao labels | Our class | Day 0 | All |
|---|---|---:|---:|
| B naive, B intermediate, B memory | B cells | 4,044 | 13,434 |
| CD4 Naive, CD4 TCM, CD4 TEM, CD4 CTL, CD4 Proliferating, Treg | CD4 T cells | 12,335 | 41,001 |
| CD8 Naive, CD8 TCM, CD8 TEM, CD8 Proliferating | CD8 T cells | 8,122 | 25,469 |
| NK, NK Proliferating, NK_CD56bright | NK cells | 5,794 | 18,664 |
| CD14 Mono | CD14 Monocytes | 16,631 | 42,690 |
| CD16 Mono | CD16 Monocytes | 2,085 | 6,320 |
| cDC1, cDC2, pDC, ASDC | Dendritic cells | 1,225 | 3,589 |
| Platelet | Platelets | 596 | 2,293 |

Not scored: MAIT, gdT, dnT, ILC, HSPC, Plasmablast, Eryth, Doublet (2,532 cells at day 0, 8,304 in total). What each model calls them is reported.

### Tests

- Main: day 0, mapped labels only (50,832 cells).
- Secondary: all time points, mapped labels only (153,460 cells). This includes the day 0 cells, so it is not an independent test.

### Models

The four saved eight-class models: tuned Logistic Regression, Random Forest, XGBoost and the PyTorch NN. No refitting, tuning or threshold changes. All four are reported, whatever the results.

### Preprocessing

1. Use all published cells, with no further QC filtering.
2. Resolve renamed genes using a documented alias table (our symbol, Hao symbol, Ensembl ID, source). Ensembl IDs, stored in our data as `gene_ids`, are used for matching where possible. Only one-to-one matches are accepted; ambiguous genes count as missing. The table is fixed before any prediction.
3. Keep only genes shared with our 13,692 (after alias resolution).
4. Normalize each cell to 10,000 counts over those shared genes, then log1p, as in `03_preprocessing.ipynb`.
5. Select the 2,000 model genes in the order of `models/gene_names.pkl`. Fill any still missing with their training mean (log1p scale). Report how many are missing, and list them.
6. Logistic Regression and the NN use the training scaler, without clipping. Random Forest and XGBoost use unscaled log1p values, as in training. The training scaler is the one inside `models/logreg_tuned_pipeline.pkl`; it reproduces `models/X_train_scaled.npy` to within 4.4e-06. The pipeline applies it itself, so Logistic Regression must be given unscaled values.

### Metrics

- Main metric: macro F1 over the eight classes.
- Also: accuracy; precision, recall and F1 per class; the confusion matrix; and all scores per donor (P1 to P8). All are given for all four models.
- Undefined precision or F1 counts as 0.
- Unscored cells are left out of precision, so precision may be higher than it would be on a full PBMC sample.

### Subtypes Reported Separately

CD8 Naive (3,267 at day 0, 40.2% of CD8 T cells), CD4 CTL (678, 5.5% of CD4 T cells) and pDC (279, 22.8% of Dendritic cells). For each: recall and the full distribution of predicted classes.

### Secondary Analysis: Rescaling with Hao's Own Mean and SD

Each gene is standardized with Hao's mean and SD instead of the training values. These are computed without labels, on all day 0 cells including unscored ones, and applied to the day 0 test.

For Random Forest and XGBoost, the standardized values are converted back with the training mean and SD, because these models take unscaled input. Missing or zero-variance genes are set to the training mean.

This uses the test data's own distribution, so it is an adaptation analysis and does not replace the main result.

### Predictions

1. Many CD8 Naive cells will be called CD4 T cells. Our CD8 T class came from a cytotoxic, CD3D-high part of the NK cluster, and some naive CD8 T cells probably remain in our CD4 T class. CD8A and CD8B are not among the 2,000 genes. Counted as supported for a model if CD4 T cells is its most common call for day 0 CD8 Naive cells.
2. Scores will be lower than on PBMC3K. Counted as supported for a model if its day 0 macro F1 is below its held-out PBMC3K value: Logistic Regression 0.9646, NN 0.9411, XGBoost 0.8970, Random Forest 0.8800.
3. Platelets may score poorly, because the models trained on 7 Platelet cells. No pass/fail criterion; reported descriptively.

### Limits

- Hao's labels come from RNA and surface protein together. They are not based on our clustering, but are not independent of RNA.
- Donors P1 to P4 are all Batch 1 and P5 to P8 all Batch 2, so donor and batch differences cannot be fully separated.
- Class proportions differ from PBMC3K, which affects accuracy and precision.

Any later change to this plan will be logged with its date and reason, and whether results had been seen.

## Correction: XGBoost Was Not Class-Weighted (2026-12-23)

The Conclusion under "Four-Model Comparison (Held-Out Test Set)" in Phase 4 refers to "XGBoost/Random Forest's tree-based class weighting". This is wrong for XGBoost. `05_machine_learning.ipynb` sets no class or sample weights for XGBoost, either in the model (cell 11) or in the final fit (cell 21). This is true of both the six-class and the eight-class versions of the notebook. The other three models are class-weighted: Logistic Regression and Random Forest use `class_weight="balanced"`, and the PyTorch NN uses a weighted loss.

The XGBoost SHAP section in Phase 5 already states this correctly. No model or reported score changes. The Phase 4 explanation that the NN's weighted loss handled class imbalance better than XGBoost's class weighting is not supported, because XGBoost had none. The original text is left as written.

## External Validation: Data Checks, Gene Matching and Control (2026-12-23)

Written after the Hao expression data was downloaded and checked, and before any model was run on it. No Hao results had been seen.

### Files

Folder: `ImmunoType_external_hao2021`, outside the repo.

| File | Bytes | SHA-256 |
|---|---:|---|
| `GSM5008737_RNA_3P-matrix.mtx.gz` | 1,125,353,463 | `0ecba0d5463c9ecf53b1f191a4c1629cee02c99741d5e442ef3a2154b3ab0af4` |
| `GSM5008737_RNA_3P-barcodes.tsv.gz` | 683,095 | `aae8e3ab848d9b80a3c52bde969e81c6696db2c778e9747603d0c24e6a86cee2` |
| `GSM5008737_RNA_3P-features.tsv.gz` | 233,354 | `9f3a435942cab5fa1bf41aac342d17ec4818d8c20139b5bcb3713cdedfdee7d1` |
| `gene_reference/Homo_sapiens.GRCh38.93.gtf.gz` | 42,921,931 | `810e3bb63bb24bd5a005b14397d69280dda34c41a612fb86a18f3c4836fce57d` |
| `gene_reference/hgnc_complete_set.txt` | 17,077,322 | `fc4222387a3a348f28f535ceb61155ac4924812ce980af51b7a36c9db09a2165` |
| `gene_alias_table.csv` (made here) | 1,138,592 | `d37a7e7bf7ae14d14a8aae20a1eaa32f455f7d54db139cf2c0b43abd55599772` |
| `hao2021_3p_matched_raw_counts.h5ad` (made here) | 809,894,140 | `393bf3038dea48d76e5aa4afca42497c5ec79ba376d0c8c712d42244ba39e3a9` |

The two `gene_reference` files were not named in the plan. They were needed because Hao's features file has gene symbols only. The HGNC file is the version current on 2026-12-23.

### Data Checks

- **Raw counts: pass.** All 354,321,830 stored values are whole numbers. Each cell's total count and gene count equal `nCount_RNA` and `nFeature_RNA` in the metadata.
- **Barcodes: pass.** All 161,764 match the metadata one-to-one, in the same order.
- **Gene IDs:** symbols only. Ensembl release 93, filtered to the 10x gene types, reproduces all 33,538 Hao gene names in the same order, so each Hao gene was given its release 93 Ensembl ID.

### Matching Rules

Applied in this order:

1. Same Ensembl ID.
2. If our ID is absent from Hao: same symbol, with a replaced Ensembl ID.
3. If our symbol is not a current HGNC symbol: the HGNC previous-symbol record.
4. Only one-to-one matches count. If a Hao gene is already matched by ID, or two of our genes point to the same Hao gene, the fallback match is dropped and the gene counts as missing.

"Direct" means the symbols are the same; "alias" means they differ.

| | Direct | Alias | Missing | Matched |
|---|---:|---:|---:|---:|
| All 13,692 genes | 11,771 | 1,666 | 255 | 13,437 |
| 2,000 model genes | 1,787 | 190 | 23 | 1,977 |

Rule 2 matched 102 genes (14 model genes) and rule 3 matched 8 (2 model genes: CCDC163P to CCDC163, C1orf186 to RHEX). All 21 consistent genes are present; CCL5 is the only one matched by rule 2.

**Known limit:** 14 of the 102 rule 2 matches are doubtful, because in PBMC3K the matched Ensembl ID belongs to a different symbol: AL627309.1, AL136376.1, LINC00623, NBPF20, AC131097.3, AC022498.1, AC021860.1, AC090186.1, CBWD6, AC022400.2, MAP1LC3B2, AC009065.1, AC132872.2, AC018755.1. None is a model gene, so they affect only the normalization total: 0.006% of a day 0 cell's matched counts on average, 0.12% at most. The table was left unchanged.

### Missing Model Genes (23)

GPX1, LILRA3, CCL4L1, C5orf56, LINC00174, CASC7, RP11-423O2.5, AL590452.1, RP11-211G3.2, RP11-367G6.3, RP1-20N2.6, RP11-661A12.14, RP11-178G16.4, AP003733.1, AL928742.12, AL928768.3, AC137932.6, RP11-527L4.5, RP11-1055B8.7, RP11-108P20.1, CTC-378H22.1, CTD-2368P22.1, CTA-250D10.23.

They are filled with the training mean, as planned. None is a consistent gene.

**GPX1.** Ensembl 93 labels GPX1 a polymorphic pseudogene, a type that is filtered out of the 10x gene list, so it is not in Hao's matrix. In PBMC3K its mean log1p expression is 4.82 in Platelets, 2.61 in CD14 Monocytes, 2.20 in Dendritic cells and 1.23 in CD16 Monocytes, against 0.20 to 0.65 in the other classes. Filling it removes that signal and may lower scores, especially for Platelets. The plan is unchanged.

**PDE4C.** This model gene is matched but is zero in every day 0 cell. The main test uses those zeros as observed. In the rescaling analysis it has zero variance, so under the plan's rule it is set to the training mean, and that analysis sets 24 genes to the training mean, not 23.

### Counts Kept After Matching

The matched genes keep 99.0% of all Hao counts. At day 0, the median cell keeps 99.4%. All cells are kept, as planned.

| Day 0 label | Cells | Under 90% | Under 50% |
|---|---:|---:|---:|
| Plasmablast (not scored) | 106 | 97 | 11 |
| Eryth (not scored) | 30 | 30 | 27 |
| HSPC (not scored) | 138 | 1 | 0 |
| CD14 Mono | 16,631 | 4 | 0 |
| CD4 TCM | 4,317 | 3 | 0 |
| NK | 5,423 | 3 | 0 |
| B naive | 2,122 | 2 | 1 |
| NK_CD56bright | 285 | 2 | 1 |
| B intermediate | 832 | 1 | 0 |
| B memory | 1,090 | 1 | 0 |
| CD4 TEM | 1,239 | 1 | 0 |
| CD8 Naive | 3,267 | 1 | 0 |
| Treg | 793 | 1 | 0 |
| All other labels | 17,091 | 0 | 0 |
| **All day 0 cells** | **53,364** | **147** | **40** |
| **Scored cells only** | **50,832** | **19** | **2** |

In the 147 cells, most of the unmatched counts come from hemoglobin genes (HBB, HBA2) and immunoglobulin genes (IGKC, IGLC2, IGHM, IGHA1), which are not among our 13,692 genes.

### Control (decided before any Hao results)

The 527 PBMC3K test cells are run from raw counts through the same external pipeline:

- **(a) With all 13,692 genes.** This must reproduce the nb05 accuracy, macro F1 and weighted F1 of all four models. If it does not, work stops before any Hao prediction.
- **(b) With only the 13,437 matched genes,** and the 23 missing model genes filled with the training mean. There is no pass/fail criterion. The difference from (a) shows how much gene matching alone changes the scores.

## External Validation Results: Hao 2021 PBMC (2026-12-23)

The four saved eight-class models were run on Hao 2021 following the plan and control logged above. No model was retrained, tuned or changed. Script: `run_hao_external_validation.py`, SHA-256 `2ce25f7ff7e2e204a5c5f6a16957749dde838d31863b7c700361a330ebd3d36c`. A separate calculation from the per-cell predictions and Hao metadata matched all 3,564 saved day 0 scores and counts exactly.

LR = Logistic Regression, RF = Random Forest, XGB = XGBoost, NN = PyTorch NN.

### Control (527 PBMC3K test cells)

| Model | (a) Accuracy | (a) Macro F1 | (b) Accuracy | (b) Macro F1 | Calls changed |
|---|---:|---:|---:|---:|---:|
| LR | 0.9734 | 0.9646 | 0.9772 | 0.9700 | 2 |
| RF | 0.9639 | 0.8800 | 0.9639 | 0.8917 | 2 |
| XGB | 0.9639 | 0.8970 | 0.9602 | 0.8833 | 2 |
| NN | 0.9545 | 0.9411 | 0.9583 | 0.9431 | 4 |

Control (a) reproduced nb05 exactly. In (b), gene matching and filling changed 2 to 4 of 527 calls per model.

### Main Test: Day 0 (50,832 cells)

| | LR | RF | XGB | NN |
|---|---:|---:|---:|---:|
| Accuracy | 0.8299 | 0.8558 | 0.8474 | 0.8365 |
| Macro F1 | 0.8214 | 0.8675 | 0.8297 | 0.8292 |
| F1: B cells | 0.9980 | 0.9928 | 0.9917 | 0.9983 |
| F1: CD14 Monocytes | 0.9515 | 0.9881 | 0.9860 | 0.9691 |
| F1: CD16 Monocytes | 0.7856 | 0.9448 | 0.9444 | 0.8605 |
| F1: CD4 T cells | 0.8048 | 0.8067 | 0.7972 | 0.8022 |
| F1: CD8 T cells | 0.3806 | 0.4874 | 0.4685 | 0.3447 |
| F1: Dendritic cells | 0.8409 | 0.9036 | 0.8693 | 0.8616 |
| F1: NK cells | 0.8737 | 0.8729 | 0.8662 | 0.8693 |
| F1: Platelets | 0.9363 | 0.9433 | 0.7141 | 0.9276 |

CD8 T cells were the weakest class for every model, with recall of 0.2602 (LR), 0.3965 (RF), 0.3696 (XGB) and 0.2288 (NN).

**The model ranking changed.** By macro F1, the PBMC3K order was LR, NN, XGB, RF. On day 0 it is RF, XGB, NN, LR, the reverse. XGB and NN differ by only 0.0005. LR, the best model on PBMC3K, is last here on both accuracy and macro F1.

Logistic Regression confusion matrix:

| True \ Predicted | B | CD14 Mono | CD16 Mono | CD4 T | CD8 T | Dendritic | NK | Platelets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B cells | 4,031 | 2 | 2 | 1 | 0 | 2 | 6 | 0 |
| CD14 Monocytes | 0 | 15,122 | 1,111 | 2 | 0 | 391 | 0 | 5 |
| CD16 Monocytes | 0 | 5 | 2,069 | 0 | 0 | 10 | 1 | 0 |
| CD4 T cells | 0 | 0 | 0 | 11,494 | 707 | 28 | 106 | 0 |
| CD8 T cells | 0 | 0 | 0 | 4,690 | 2,113 | 6 | 1,313 | 0 |
| Dendritic cells | 1 | 5 | 0 | 1 | 0 | 1,218 | 0 | 0 |
| NK cells | 0 | 0 | 0 | 11 | 159 | 14 | 5,610 | 0 |
| Platelets | 2 | 19 | 0 | 29 | 2 | 3 | 12 | 529 |

### Per Donor (macro F1, day 0)

| Donor | LR | RF | XGB | NN |
|---|---:|---:|---:|---:|
| P1 | 0.8121 | 0.8520 | 0.8413 | 0.8071 |
| P2 | 0.8001 | 0.8389 | 0.8282 | 0.7965 |
| P3 | 0.8577 | 0.8898 | 0.8728 | 0.8557 |
| P4 | 0.8101 | 0.8462 | 0.8250 | 0.8120 |
| P5 | 0.7896 | 0.8664 | 0.8032 | 0.8123 |
| P6 | 0.8137 | 0.8496 | 0.8094 | 0.8274 |
| P7 | 0.8428 | 0.8499 | 0.8107 | 0.8405 |
| P8 | 0.8236 | 0.8873 | 0.8323 | 0.8379 |

RF was highest for all eight donors.

### Subtypes (day 0)

| Subtype (our class) | Cells | LR recall | RF recall | XGB recall | NN recall | Most common call |
|---|---:|---:|---:|---:|---:|---|
| CD8 Naive (CD8 T cells) | 3,267 | 0.0015 | 0.0015 | 0.0012 | 0.0012 | CD4 T cells, all models |
| CD4 CTL (CD4 T cells) | 678 | 0.0177 | 0.0428 | 0.1106 | 0.2493 | CD8 T cells, all models |
| pDC (Dendritic cells) | 279 | 0.9928 | 0.7348 | 0.7384 | 0.9892 | Dendritic cells, all models |

### Unscored Labels (day 0, most common call and its share)

| Label | Cells | LR | RF | XGB | NN |
|---|---:|---|---|---|---|
| gdT | 1,087 | CD8 T 51% | CD8 T 73% | CD8 T 68% | CD8 T 43% |
| MAIT | 808 | CD8 T 91% | CD8 T 73% | CD8 T 62% | CD8 T 69% |
| Doublet | 220 | CD16 Mono 65% | CD16 Mono 55% | CD16 Mono 52% | CD16 Mono 56% |
| HSPC | 138 | CD4 T 70% | CD4 T 99% | CD4 T 99% | CD4 T 93% |
| dnT | 115 | CD4 T 77% | CD4 T 96% | CD4 T 97% | CD4 T 97% |
| Plasmablast | 106 | B 49% | CD4 T 95% | CD4 T 97% | Dendritic 85% |
| Eryth | 30 | CD4 T 67% | CD4 T 77% | CD4 T 80% | CD4 T 63% |
| ILC | 28 | CD4 T 100% | CD4 T 100% | CD4 T 100% | CD4 T 100% |

### Secondary Analyses

| Model | All time points: accuracy | All time points: macro F1 | Rescaled day 0: accuracy | Rescaled day 0: macro F1 |
|---|---:|---:|---:|---:|
| LR | 0.8211 | 0.8160 | 0.8375 | 0.8314 |
| RF | 0.8518 | 0.8696 | 0.8306 | 0.8264 |
| XGB | 0.8406 | 0.8264 | 0.8268 | 0.7738 |
| NN | 0.8312 | 0.8303 | 0.8370 | 0.8397 |

All time points (153,460 cells) includes day 0. Compared with the main test, rescaling raised macro F1 for LR and NN and lowered it for RF and XGB. It does not replace the main result.

### Logged Predictions

1. **CD8 Naive cells mostly called CD4 T cells: supported for all four models** (3,261 to 3,263 of 3,267 cells).
2. **Macro F1 lower than on PBMC3K: supported for all four models.** The drops were 0.143 (LR), 0.013 (RF), 0.067 (XGB) and 0.112 (NN). RF's small macro F1 drop is partly because its PBMC3K score was held down by low recall on 9 Dendritic cells and 2 Platelets. Its accuracy fell from 0.9639 to 0.8558.
3. **Platelets may score poorly (descriptive only).** F1 was 0.936 (LR), 0.943 (RF), 0.714 (XGB) and 0.928 (NN). XGB found 55.5% of Platelets; the others found 89% to 93%.

### Error Breakdown (not in the plan, calculated after seeing results)

| Day 0 | LR | RF | XGB | NN |
|---|---:|---:|---:|---:|
| All errors | 8,646 | 7,330 | 7,757 | 8,310 |
| Errors among CD4 T, CD8 T and NK | 6,986 (80.8%) | 6,785 (92.6%) | 6,907 (89.0%) | 7,183 (86.4%) |
| CD8 T recall, all 8,122 cells | 0.2602 | 0.3965 | 0.3696 | 0.2288 |
| CD8 T recall without CD8 Naive, 4,855 cells | 0.4342 | 0.6622 | 0.6175 | 0.3819 |

An error counts as "among" the three classes if both the true and the predicted class are one of them.

CD8 Naive does not explain all the missed CD8 T cells. Recall for CD8 TCM (910 cells) was also very low, 0.005 to 0.022. For CD8 TEM (3,928 cells) it was 0.469 to 0.813.

### Exploratory, chosen after seeing results

CD4 T cells and CD8 T cells merged into one "T cells" class, in both the labels and the existing calls. The models were not changed. Macro F1 is over seven classes, so it is not directly comparable with the eight-class values.

| Model | Day 0 accuracy | Day 0 macro F1 | T cell F1 |
|---|---:|---:|---:|
| LR | 0.9361 | 0.9063 | 0.9582 |
| RF | 0.9630 | 0.9445 | 0.9657 |
| XGB | 0.9552 | 0.9041 | 0.9573 |
| NN | 0.9466 | 0.9207 | 0.9589 |

This merge was chosen because the results showed CD4/CD8 confusion, so it describes the errors and is not a validation result.

### Limits

- Our CD8 T cell class came from cytotoxic, CD3D-high cells in the NK cluster. It does not represent naive or many memory CD8 T cells, and some naive CD8 T cells probably remain in our CD4 T cell class.
- CD8A and CD8B are not among the 2,000 model genes, so no model can use them.
- Hao's labels were made partly from RNA, so they are not fully independent of gene expression.
- GPX1 and 22 other model genes were filled with the training mean. Their effect on the Hao scores was not measured.
- Donor and batch are confounded: P1 to P4 are Batch 1 and P5 to P8 are Batch 2.
- This is one external dataset with eight donors, so the new model ranking may not hold elsewhere.

## External Validation Script Moved Into the Repo (2026-12-23)

The logged Hao results were produced by the original script, kept outside the repo (SHA-256 `2ce25f7ff7e2e204a5c5f6a16957749dde838d31863b7c700361a330ebd3d36c`). The repo version is `scripts/run_hao_external_validation.py` (SHA-256 `7780890df45f265963303c334e4a43af49fde7d28b33b5947e79040594f96ac8` when moved). Only paths, shared code and file checks changed; the methods did not.

Run from newly downloaded data, the repo version reproduced every saved prediction for all four models (day 0, all time points and rescaled day 0), and all 30 result CSV files were byte-identical to the originals. The gene alias table and score tables are tracked in `external_validation/`.

## Model Comparison on the PBMC3K Test Cells (2026-12-23)

**Chosen after seeing the results.** This comparison was not planned. It was added after the PBMC3K and Hao scores were known, to check whether Logistic Regression's lead on the 527 test cells was larger than chance would explain.

Method: two-sided exact McNemar test on the saved eight-class models, comparing Logistic Regression with each other model cell by cell (`scripts/compare_models_pbmc3k.py`). Nothing was refitted, and all four models reproduced their nb05 scores first.

| Logistic Regression (513 correct) vs | Only Logistic Regression right | Only the other model right | Exact p |
|---|---:|---:|---:|
| Random Forest (508 correct) | 12 | 7 | 0.3593 |
| XGBoost (508 correct) | 12 | 7 | 0.3593 |
| PyTorch NN (503 correct) | 16 | 6 | 0.0525 |

None of the differences is significant at 0.05, so Logistic Regression had the highest score on PBMC3K but was not clearly better than the other models. This does not show that the models are equally good: only 19 to 22 cells separate each pair, so the test can only detect large differences.

Limits: the p-values are not corrected for making three comparisons. The test compares accuracy, not macro F1. It covers one train/test split of one donor, and the labels are derived.

## CD8 Subtype Calls on Hao Day 0 (2026-12-23)

**Chosen after seeing the results.** This breakdown was not in the plan. It describes the CD8 T cell errors and is not a validation result. It uses the saved day 0 predictions; no model was run (`scripts/hao_error_analysis.py`, table `external_validation/scores/error_analysis/cd8_calls_by_label.csv`).

Each entry is the number of cells called CD8 T / CD4 T / NK.

| Hao label (cells) | LR | RF | XGB | NN |
|---|---:|---:|---:|---:|
| CD8 Naive (3,267) | 5 / 3,261 / 0 | 5 / 3,262 / 0 | 4 / 3,263 / 0 | 4 / 3,263 / 0 |
| CD8 TCM (910) | 20 / 889 / 1 | 10 / 900 / 0 | 5 / 905 / 0 | 12 / 897 / 1 |
| CD8 TEM (3,928) | 2,084 / 540 / 1,304 | 3,194 / 576 / 158 | 2,984 / 662 / 282 | 1,841 / 949 / 1,137 |
| CD8 Proliferating (17) | 4 / 0 / 8 | 11 / 1 / 2 | 9 / 3 / 3 | 1 / 3 / 4 |

The few remaining cells were called Dendritic cells, except one CD8 TEM cell that the NN called a Platelet.

- All four models called almost every CD8 Naive and CD8 TCM cell a CD4 T cell.
- The models differ mainly on CD8 TEM. LR and NN called 33% and 29% of these cells NK, against 4% for RF and 7% for XGB.

This fits our CD8 T class coming from the cytotoxic, CD3D-high part of the NK cluster, but that explanation was not tested. CD8 Proliferating has only 17 cells and is descriptive only.

## Corrections From the Final Audit (2026-12-23)

The log was checked against the data, code and saved results. No result number was found to be wrong. Some items could not be re-checked, such as the 237-second run time and the timing of decisions. The original text is left as written.

- **Dataset version (2026-11-24 entry, "Clean-Clone Reproduction").** "Chromium v1.1.0" should be Cell Ranger 1.1.0, which is a software version.
- **CD4 T cell signature (Phase 5, six-class).** The absence of CD3D, CD3E and CD4 from the top gene lists is not evidence of a weak signature. They were not among the 2,000 genes, so no model could rank them.
- **Cluster 0 (Phase 3).** "No ambiguity" is too strong. Its top marker score was for generic T cells (0.429), ahead of CD4 T cells (0.267).
- **Eight-class counts ("Label Refinement Decision").** They are recorded under "Final Class Counts" in "Eight-Class Retraining Results", not in that entry.
- **XGBoost correction.** The sentence it refers to is in the paragraph below the "Four-Model Comparison" table, not under "Conclusion".
- **Gene matching rules.** One step was not described: for a gene whose ID is absent from Hao, a current HGNC symbol's Ensembl ID also counts as a candidate match. It produced no matches. It made one gene, TBCE (not a model gene), ambiguous, so it counts as missing.

## Eight-Class Fresh-Clone Test (2026-12-23)

The `eight-class-labels` branch was cloned from the local repo into a new folder, with a new environment built from `requirements-lock.txt`, on the original Mac (M3 Max, 48 GB memory). `reproduce.sh` took 303 seconds. All nine files in `models/` were byte-identical to the originals, every PBMC3K and Hao score matched, and no Hao prediction changed for any model. All 20 tests passed after the Hao steps. This was before `compare_models_pbmc3k.py`, the CD8 subtype table and `make_report_figures.py` were added. Other computers were not tested.

## SHAP Background Check for the Consistent Genes (2026-12-23)

**Chosen after seeing the results.** This check was not planned. It was added after the consistent genes and the two stability variants above were known.

The NN's SHAP values depend on the 100 background training cells they are compared against, and the earlier checks always drew those with seed 42. Here the NN SHAP ranking was repeated for the three 300-cell samples (seeds 42, 1 and 2), each with five backgrounds (seeds 42, 0, 1, 2 and 7), which gives 15 runs. Three of the 15 are the seed-42 backgrounds already used above. The saved NN and the rule were unchanged.

- Every consistent gene stayed in the NN top 10 in 13 of 15 runs.
- HLA-DQA1 for B cells fell out in the other two: rank 11 (sample 2, background 2) and rank 13 (sample 2, background 7). It would not count as consistent in those runs.
- Every consistent gene kept its + direction in all 15 runs.

Limits: only the NN's background was varied, not the tree models' SHAP settings. Only the genes already called consistent were checked, so genes that might newly qualify were not looked for. The models were not retrained. It was run with a temporary script that is not in the repo.

With the own-cell ranking result above (HLA-DRA drops out), two of the six consistent B cell genes depend on the SHAP settings. The published gene table is unchanged, because the rule was fixed in advance.

## Why 0.0001 and 0.001 Were Added to the C Grid (2026-12-23)

Added later, because "Eight-Class Retraining Results" says these values were added but not why. The six-class search had picked the smallest value in its grid, C=0.01 (grid 0.01, 0.1, 1, 10, 100), so two smaller values were added. This was decided before any eight-class model was trained, but after the six-class test scores had been seen.

## Saved-Model Tests and a Notebook 01 Comment (2026-12-23)

- `tests/test_saved_models.py` adds 6 tests: the saved Random Forest, XGBoost and PyTorch NN reproduce their PBMC3K test scores, and the McNemar counts and exact p-values against each of them match the logged ones. There are now 26 tests, up from 20.
- In `01_dataset_exploration.ipynb`, a code comment said 32728 genes. It now says 32738, which is what the output has always shown. The notebook was not re-run and its outputs did not change.

## Why PBMC3K Was Also Used for the Models (2026-12-23)

Recorded on 2026-12-23, not at the time of the decision. The Phase 1 decision was to use PBMC3K to develop the preprocessing and PBMC68K Reduced to develop the models. The models were trained on PBMC3K instead, because PBMC68K Reduced was already processed and labeled, with only 700 cells and 765 genes.

## SHAP Background Script Added to the Repo (2026-12-23)

The check in "SHAP Background Check for the Consistent Genes" can now be repeated with `scripts/check_shap_background.py`, so that entry's note that the script is not in the repo no longer applies. The repo version gave the same result: HLA-DQA1 for B cells dropped out in 2 of 15 runs (ranks 11 and 13), and every other consistent gene stayed in the top 10. It prints the result and writes no files.

## Phase 6 Closed (2026-12-23)

Phase 6 is complete: the external validation test is done and the final report is `paper/report.md`.

## Corrections From the Code Review (2026-12-23)

The original text is left as written. No result changes.

- **SHAP baseline (Phase 5, "Random Forest SHAP Attribution", Bug 1).** The baseline without background data was close to 1/6 for each class, not "exactly 1/6". On the eight-class Random Forest, the same calculation gives 0.1246 to 0.1256, not exactly 1/8 (0.125). The fix described there is still right.
- **Known limit: JCHAIN.** PBMC3K calls this gene by its older name, IGJ, so a marker panel that lists only JCHAIN (Plasma_cells in `src/canonical_markers.py`) can't match it. The marker panels were left as they are, because the final labels don't rest on the score alone.

## Notes for the Final Paper

The preprocessing methodology should be justified using both:

- Established scRNA-seq preprocessing literature.
- Empirical observations from the PBMC3K dataset.

This combination provides stronger methodological support than relying solely on conventional preprocessing defaults.