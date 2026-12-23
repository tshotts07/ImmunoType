# ImmunoType

**ImmunoType** is a computational immunology research project
investigating whether machine-learning models can accurately classify
peripheral blood mononuclear cell (PBMC) immune cell types from
single-cell RNA sequencing (scRNA-seq) data and identify the genes that
contribute most strongly to those predictions.

## Key Results

- **Four models compared** (Logistic Regression, PyTorch NN, XGBoost,
  and Random Forest) on eight cell types. All were trained on PBMC3K.
- **Two tests:** 527 held-out PBMC3K cells, and 50,832 day 0 cells from
  eight donors in an independently annotated dataset, Hao et al. 2021
  (Log Hao Results).
- **All four models scored lower on Hao,** so the PBMC3K scores should
  not be expected on new data.
- **The model ranking changed.** By macro F1, the PBMC3K order was
  Logistic Regression, NN, XGBoost, Random Forest. On Hao day 0 it is
  the reverse: Random Forest is first and Logistic Regression is last.
  XGBoost and NN differ by only 0.0005 there (Log Hao Results).

| Model | PBMC3K accuracy | Hao day 0 accuracy | PBMC3K macro F1 | Hao day 0 macro F1 |
|---|---:|---:|---:|---:|
| Logistic Regression (tuned) | 0.9734 | 0.8299 | 0.9646 | 0.8214 |
| PyTorch NN | 0.9545 | 0.8365 | 0.9411 | 0.8292 |
| XGBoost | 0.9639 | 0.8474 | 0.8970 | 0.8297 |
| Random Forest | 0.9639 | 0.8558 | 0.8800 | 0.8675 |

No model was retrained, tuned or changed for the Hao test. Sources:
PBMC3K nb05 c30 [26], c38 [34]; Hao, Log Hao Results. Details are in
[External Validation](#external-validation).

- **Reproducible:** a fresh clone on the original Mac reproduced every
  model, score and prediction exactly. Other computers are not tested.
  See [Reproduce](#reproduce).
- **Tests:** all 26 passed on 2026-12-23.

Citations such as "nb05 c30 [26]" give the notebook number, the 0-based
cell index, and the execution count in brackets. "Log" means a dated
entry in [`docs/research_log.md`](docs/research_log.md). Three entries,
all dated 2026-12-23, have short names:

- **Log Hao Plan:** "External Validation Plan: Hao 2021 PBMC"
- **Log Hao Checks:** "External Validation: Data Checks, Gene Matching
  and Control"
- **Log Hao Results:** "External Validation Results: Hao 2021 PBMC"

<p align="center">
  <img src="figures/confusion_matrix_logreg_tuned.png" alt="Confusion matrix for the tuned Logistic Regression on the 527-cell test set" width="520">
</p>

## Core Research Question

> Can machine learning accurately classify PBMC immune cell types from
> scRNA-seq data, and which genes contribute most to model predictions?

## Project Goals

- Build a transparent and reproducible scRNA-seq preprocessing and
  annotation workflow.
- Compare Logistic Regression, Random Forest, XGBoost, and a PyTorch
  feedforward neural network for PBMC immune-cell classification.
- Evaluate performance with held-out testing, stratified
  cross-validation, confusion matrices, macro F1, weighted F1, and
  accuracy.
- Identify genes that drive predictions using model coefficients,
  feature importance, and SHAP-based interpretation.
- Validate the final approach on an independently annotated PBMC
  dataset.

## Current Status

**All phases (0–6) are complete.** The final report is in
[`paper/report.md`](paper/report.md).

## Phase Roadmap

| Phase | Name | Status | Description |
|---|---|---|---|
| 0 | Preparation | Complete | Repository, environment, project structure, reproducibility, and research workflow. |
| 1 | Dataset Exploration | Complete | Evaluate PBMC3K and PBMC68K Reduced for preprocessing, classification, and interpretation. |
| 2 | Preprocessing | Complete | QC, filtering, normalization, log transformation, HVGs, scaling/PCA decisions, and processed AnnData checkpoints. |
| 3 | Cell-Type Annotation | Complete | Leiden clustering, DE genes, CellMarker 3.0 reference comparison, scoring, validation, and final labels. |
| 4 | Supervised Machine Learning | Complete | Compare Logistic Regression, Random Forest, XGBoost, and PyTorch on a common PBMC3K feature space. |
| 5 | Gene-Level Interpretation | Complete | Interpret coefficients/feature importance and use SHAP to identify biologically meaningful predictive genes. |
| 6 | External Validation and Final Synthesis | Complete | Test on independently annotated PBMC data and write the final report. |

## Pipeline Notebooks

Notebooks 01 and 02 inspect the two candidate datasets. Notebook 03
starts from the raw PBMC3K file, 05 reads the checkpoint from 03, and 06
reads the models from 05.

| Notebook | Phase | Produces |
|---|---|---|
| [`01_dataset_exploration.ipynb`](notebooks/01_dataset_exploration.ipynb) | 1 | Inspection of PBMC3K (no files written beyond the raw download) |
| [`02_dataset_validation.ipynb`](notebooks/02_dataset_validation.ipynb) | 1 | `data/raw/pbmc68k_reduced/pbmc68k_reduced.h5ad` |
| [`03_preprocessing.ipynb`](notebooks/03_preprocessing.ipynb) | 2 and 3 | `data/processed/pbmc3k_*.h5ad`, including `pbmc3k_clustered_annotated.h5ad` |
| [`05_machine_learning.ipynb`](notebooks/05_machine_learning.ipynb) | 4 | Trained models and training arrays in `models/` |
| [`06_gene_interpretation.ipynb`](notebooks/06_gene_interpretation.ipynb) | 5 | Coefficient, feature-importance, and SHAP gene rankings |

There is no notebook 04. Phase 3 (Leiden clustering, differential
expression, marker scoring, and final annotation) was done at the end
of `03_preprocessing.ipynb` (cells 47 to 77, including the eight-class
label refinement in cells 69 to 77) rather than in a separate
notebook, and the numbering was kept so existing references in
[`docs/research_log.md`](docs/research_log.md) stay valid.

## Reproduce

You need Python 3.12 and, on macOS, OpenMP for XGBoost
(`brew install libomp`). Run everything from the repository root, in
this order:

``` bash
# 1. Clone
git clone https://github.com/tshotts07/ImmunoType.git
cd ImmunoType

# 2. Environment
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt

# 3. PBMC3K: download the data, run all notebooks, build the models (5 min)
./reproduce.sh
python scripts/compare_models_pbmc3k.py        # optional: McNemar tests on the test cells
python scripts/check_shap_background.py        # optional: gene stability with other SHAP backgrounds

# 4. External validation on Hao 2021 (needs the models from step 3)
python scripts/download_hao.py                 # 1.2 GB download (48 s)
python scripts/build_hao_dataset.py            # match genes (53 s)
python scripts/run_hao_external_validation.py  # control and Hao tests (37 s)
python scripts/hao_error_analysis.py           # error breakdown (2 s)
python scripts/make_report_figures.py          # optional: redraw the figures in paper/report.md

# 5. Tests
python -m pytest tests/
```

Notes:

- **Measured on one Mac** (M3 Max, 48 GB memory, 2026-12-23): the times
  above, about 15 GB peak memory in each of the Hao build and validation
  steps, and 3.6 GB of disk for the finished clone. Download and install
  times depend on your connection.
- **Exact reproduction** was confirmed on a fresh clone on that Mac: the
  models were byte-identical, and every score and Hao prediction matched.
  Other computers are not tested.
- **Seeds** are fixed for the models and scores, but not for the QC
  violin plot in notebook 03, which can look slightly different each
  time.
- **Success looks like this:** step 4 prints "Control (a) reproduces
  nb05", "All 29 tables match" and "All 4 tables match". Step 5 gives 26
  passed. Before step 4, it gives 24 passed and 2 skipped.
- **PBMC3K outputs** go to `data/`, `models/` and `figures/`.
  `reproduce.sh` also re-runs the five notebooks in place, so git shows
  them as modified.
- **Hao outputs:** downloads go to `data/raw/hao2021/` (set
  `HAO_DATA_DIR` to use another folder), the matched dataset to
  `data/processed/`, and results to `results/hao2021/`. None of these are
  in git.
- **Running step 4 again:** the build, validation and error-analysis scripts
  stop if their outputs already exist, so move those away first.
- **Gene names:** the HGNC file can change at its source. If it has, the
  download script skips it and the tracked alias table in
  `external_validation/` is used.

## Data and Annotation

**Source:** 10x Genomics "3k PBMCs from a Healthy Donor" (Cell Ranger
1.1.0, hg19; 2,700 cells x 32,738 genes before QC). The data is by 10x
Genomics, from its
[dataset page](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0),
and is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is
downloaded here through Scanpy's `sc.datasets.pbmc3k()` (see
Reproduce). This is the same dataset used in the Seurat and Scanpy
PBMC3K tutorials.

The current supervised proof-of-concept dataset is the annotated PBMC3K
object:

- **Cells:** 2,633
- **ML features:** 2,000 highly variable genes, selected on the
  training cells only (nb05 c5 [5])
- **Cell types:** 8 (nb03 c72 [72])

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

Sources: totals nb03 c72 [72] and nb05 c2 [2]; train and test counts
nb05 c4 [4]; Log 2026-12-23, "Eight-Class Retraining Results".

Phase 3 cluster annotations (nb03 c66 [67]), the starting point for the
eight final labels:

``` python
cluster_annotations = {
    "0": "CD4 T cells",
    "1": "B cells",
    "2": "CD14 Monocytes",
    "3": "Platelets",
    "4": "NK cells",
    "5": "Dendritic cells",
}
```

Two of the six clusters were then split by subclustering, repeated over
10 seeds. Cells that fell in the marker-high subcluster in at least 6
of 10 seeds were relabelled (nb03 c70 [70], c71 [71]; Log 2026-12-23,
"Label Refinement Decision: Six Classes to Eight"):

- **NK cells cluster (425 cells), split on CD3D:** 271 became CD8 T
  cells and 154 stayed NK cells.
- **CD14 Monocytes cluster (639 cells), split on FCGR3A:** 175 became
  CD16 Monocytes and 464 stayed CD14 Monocytes.

The annotated AnnData checkpoint is:

``` text
data/processed/pbmc3k_clustered_annotated.h5ad
```

## Canonical Marker Annotation

Canonical PBMC marker panels were compiled from **CellMarker 3.0** and
organized into core and supporting markers. Cluster-specific
differential-expression genes were compared against these marker sets to
generate candidate annotations.

Candidate scores were treated as evidence rather than automatic ground
truth. Marker-expression dot plots were used to resolve ambiguous cases,
including the CD14 vs. FCGR3A monocyte distinction for the monocyte
cluster as a whole. FCGR3A-high (CD16) monocytes within that cluster
were separated later, by the subclustering step above.

## Machine-Learning Results So Far

All scores in this section are on PBMC3K. Scores on the external dataset
are under [External Validation](#external-validation).

### Held-Out Test Set

The stratified split (nb05 c4 [4]) contains **2,106 training cells** and **527
held-out test cells**, an 80/20 train/test split reused identically
across all four models rather than a three-way split. Cross-validation
on the training partition serves the validation role for Logistic
Regression, Random Forest, and XGBoost; the PyTorch NN carves its own
train/validation split out of the training partition instead (see
Neural-Network Work below).

All cross-validation, Logistic Regression tuning, and NN training
decisions happen first, on training data only; each final model is then
scored on the held-out test set exactly once, in the final evaluation
section of `05_machine_learning.ipynb` (cells 30 to 38). This order was
put in place on 2026-11-24. Before that, default Logistic Regression,
XGBoost, and Random Forest were scored on the test set before
cross-validation and tuning, and Logistic Regression was scored twice
(default and tuned). Reordering changed no model and no reported
metric, because every step is seeded and deterministic; the only
change is that the Logistic Regression test result is now the tuned
model's, and the default model is reported by cross-validation only.
The eight-class models follow the same order (nb05 c8 to c38). Their
scores are not directly comparable with the earlier six-class ones,
because the labels, the split, and the gene set all changed (Log
2026-12-23, "Eight-Class Retraining Results"). The same 527 cells were
later run again through the external pipeline as a control, using the
saved models unchanged (Log Hao Results).

| Model | Accuracy | Macro F1 | Weighted F1 | Notebook cell |
|---|---:|---:|---:|---|
| Logistic Regression (tuned, C=0.0001) | 0.9734 | 0.9646 | 0.9734 | nb05 c30 [26] |
| Logistic Regression (default, C=1.0) | not scored | not scored | not scored | CV only, see below |
| PyTorch Feedforward NN | 0.9545 | 0.9411 | 0.9540 | nb05 c36 [32], c38 [34] |
| XGBoost | 0.9639 | 0.8970 | 0.9634 | nb05 c32 [28], c38 [34] |
| Random Forest | 0.9639 | 0.8800 | 0.9622 | nb05 c34 [30], c38 [34] |

Logistic Regression's lead was not statistically significant. In exact
McNemar tests, chosen after seeing the results, p was 0.36 against both
Random Forest and XGBoost, and 0.052 against the NN (Log 2026-12-23,
"Model Comparison on the PBMC3K Test Cells"). XGBoost had no class
weighting, while the other three models did (Log 2026-12-23,
"Correction: XGBoost Was Not Class-Weighted").

The default Logistic Regression is deliberately not scored on the test
set, so that each reported model touches it once. No eight-class test
score exists for it. An earlier six-class score, from before the
2026-11-24 reorder, is kept in `docs/research_log.md` for the record.

The tuned Logistic Regression misclassifies 14 of 527 test cells
(nb05 c31 [27]). Of these, 11 involve a boundary with one of the two
new classes, CD8 T cells and CD16 Monocytes; the other 3 are 2 CD4 T
cells predicted as B cells and 1 Dendritic cell predicted as an NK
cell:

| True \ Predicted | B cells | CD14 Mono | CD16 Mono | CD4 T | CD8 T | Dendritic | NK | Platelets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B cells | 68 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CD14 Monocytes | 0 | 90 | 3 | 0 | 0 | 0 | 0 | 0 |
| CD16 Monocytes | 0 | 0 | 35 | 0 | 0 | 0 | 0 | 0 |
| CD4 T cells | 2 | 0 | 0 | 231 | 2 | 0 | 0 | 0 |
| CD8 T cells | 0 | 0 | 0 | 3 | 48 | 0 | 3 | 0 |
| Dendritic cells | 0 | 0 | 0 | 0 | 0 | 8 | 1 | 0 |
| NK cells | 0 | 0 | 0 | 0 | 0 | 0 | 31 | 0 |
| Platelets | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

Confusion matrices for the other three models on the same test set
(nb05 c37 [33], c33 [29], c35 [31]):

<table>
  <tr>
    <td><img src="figures/confusion_matrix_pytorch_nn.png" alt="Confusion matrix for the PyTorch feedforward NN" width="100%"></td>
    <td><img src="figures/confusion_matrix_xgboost.png" alt="Confusion matrix for XGBoost" width="100%"></td>
    <td><img src="figures/confusion_matrix_random_forest.png" alt="Confusion matrix for Random Forest" width="100%"></td>
  </tr>
  <tr>
    <td align="center">PyTorch NN</td>
    <td align="center">XGBoost</td>
    <td align="center">Random Forest</td>
  </tr>
</table>

### Five-Fold Cross-Validation on Training Data

| Model | Mean Accuracy | Mean Macro F1 | Mean Weighted F1 | Notebook cell |
|---|---:|---:|---:|---|
| Logistic Regression (default, C=1.0) | 0.9606 | 0.9386 | 0.9604 | nb05 c10 [9] |
| Logistic Regression (tuned, C=0.0001) | not computed | 0.9597 | not computed | nb05 c17 [15] |
| XGBoost | 0.9549 | 0.9089 | 0.9543 | nb05 c12 [11] |
| Random Forest | 0.9558 | 0.9193 | 0.9554 | nb05 c14 [13] |

The tuned row is GridSearchCV's best mean CV score, which was scored
on macro F1 only.

### Tuned Logistic Regression

GridSearchCV optimized **macro F1** over regularization strength using
training-only cross-validation.

- **Best `C`:** `0.0001` (nb05 c17 [15])
- **Best CV macro F1:** approximately `0.9597` (nb05 c17 [15])
- **Final held-out accuracy:** `0.9734` (nb05 c30 [26])
- **Final held-out macro F1:** `0.9646` (nb05 c30 [26])
- **Final held-out weighted F1:** `0.9734` (nb05 c30 [26])

The best `C` is the smallest value in the grid. The grid was not
extended, because the test scores had already been seen when this was
noticed (Log 2026-12-23, "Eight-Class Retraining Results").

On the PBMC3K test set, Logistic Regression is the strongest model on
every measure. The order of the other three depends on the metric: the
PyTorch neural network is second on macro F1 but last on accuracy and
weighted F1 (see the Held-Out Test Set table above for the full
four-model comparison). This order did not hold on Hao day 0, where
Logistic Regression was last on both accuracy and macro F1 (Log Hao
Results).

## Neural-Network Work

The original training portion was split into:

- **NN training:** 1,684 cells x 2,000 genes (nb05 c22 [19])
- **Validation:** 422 cells x 2,000 genes (nb05 c22 [19])
- **Held-out test:** 527 cells x 2,000 genes (nb05 c5 [5])

### Architecture

A feedforward network was trained on the same 2,000-HVG standardized
feature space used by the other three models:

- **Input:** 2,000 features
- **Hidden layers:** 2,000 → 256 → 64, each with BatchNorm, ReLU, and
  dropout (p=0.4)
- **Output:** 8 classes (`CrossEntropyLoss`, i.e. softmax; nb05
  c24 [21])
- **Optimizer:** Adam, lr=1e-3, weight_decay=1e-4
- **Loss weighting:** inverse class frequency
  (`compute_class_weight("balanced")`), matching the
  `class_weight="balanced"` setting used for Logistic Regression and
  Random Forest (required given the severe class imbalance: 7
  Platelets and 34 Dendritic cells in the training set, nb05 c4 [4])
- **Batch size:** 64
- **Random seed:** 42

Architecture and training decisions used only the training/validation
split; the 527-cell held-out test set was evaluated once, at the end.

The two-hidden-layer design was a mid-implementation change from an
originally discussed single-hidden-layer network (2,000 → 128 → 6, when
the project had six classes). BatchNorm, dropout, and early stopping
kept validation macro F1 (0.941, nb05 c26 [23]) and test macro F1
(0.941, nb05 c36 [32]) close despite the added capacity, which is the
evidence against overfitting on the small training set, not the
architecture choice by itself. Output is raw logits: `CrossEntropyLoss`
applies softmax internally, so no separate `Softmax` layer is used.

### Results

Early stopping on validation macro F1 (patience=15, max 100 epochs)
stopped training at **epoch 28** (nb05 c26 [23]), restoring the
best-epoch weights.

- **Best validation macro F1:** 0.941 (nb05 c26 [23])
- **Held-out test accuracy:** 95.45% (nb05 c36 [32])
- **Held-out test macro F1:** 0.941 (nb05 c36 [32])
- **Held-out test weighted F1:** 0.954 (nb05 c36 [32])

On the PBMC3K test set, the class-weighted PyTorch NN outperformed
XGBoost and Random Forest on macro F1 (the metric most sensitive to the rare classes), but it scored
below both on accuracy and weighted F1 (nb05 c38 [34]). The macro F1
gap rests largely on Dendritic cells (9 test cells) and Platelets (2
test cells), so it is weak evidence about how the models handle class
imbalance. Full per-class metrics are in nb05 c36 [32] and the
training/validation curves in nb05 c27 [24].

## Gene-Level Interpretation (SHAP)

Per-class SHAP attributions were computed for Random Forest, XGBoost,
and the PyTorch NN on a stratified 300-cell sample of the training set
(nb06 c4 [5], c9 [10], c12 [13]). Each panel shows the genes with the
largest mean SHAP value among cells whose true label is that class. The
Dendritic cell (n=5) and Platelet (n=1) panels are illustrative only
(nb06 c4 [5]).

A separate comparison uses four per-class methods: Logistic Regression
coefficients and Random Forest, XGBoost, and NN SHAP. It ranks SHAP
genes by mean absolute SHAP value over all 300 cells, so its order can
differ from the figures. A gene is **consistent** if it is in the top 10
of all four methods and higher expression pushes towards the class in
all four (nb06 c16, c17 [17]):

| Cell type (cells in sample) | Consistent genes |
|---|---|
| B cells (39) | CD74, CD79A, CD79B, HLA-DQA1, HLA-DRA, MS4A1 |
| CD14 Monocytes (53) | FCN1, LGALS2, LYZ, S100A8, S100A9 |
| CD16 Monocytes (20) | FCER1G, FCGR3A |
| CD4 T cells (134) | none |
| CD8 T cells (31) | CCL5, CST7, GZMA, GZMK, NKG7 |
| Dendritic cells (5) | HLA-DQA1 |
| NK cells (17) | GNLY, GZMB, PRF1 |
| Platelets (1) | none |

Two of the B cell genes are less stable. HLA-DRA drops out when SHAP
genes are ranked on each class's own cells (Log 2026-12-23, "Eight-Class
Gene Interpretation"). HLA-DQA1 drops out for B cells in 2 of 15 runs
with different NN background cells, a check chosen after seeing the
results (`scripts/check_shap_background.py`; Log 2026-12-23, "SHAP
Background Check for the Consistent Genes").

FTL is not a consistent CD14 Monocyte gene and NKG7 is not a consistent
NK cell gene: both are missing from the NN top 10 for those classes.
NKG7 is instead a consistent CD8 T cell gene (nb06 c17 [17]). FCGR3A
was used to define the CD16 Monocyte labels, so its place in the table
is partly circular (Log 2026-12-23, "Eight-Class Gene Interpretation").
CD3D, CD8A, CD8B, CD14, and MS4A7 are not among the 2,000 selected
genes, so no model can use or rank them (nb06 c15 [16]).

![Random Forest SHAP: top 10 genes per cell type](figures/shap_random_forest_top_genes.png)

![XGBoost SHAP: top 10 genes per cell type](figures/shap_xgboost_top_genes.png)

![PyTorch NN SHAP: top 10 genes per cell type](figures/shap_pytorch_nn_top_genes.png)

## External Validation

The four saved models were run on a second PBMC dataset without
retraining, tuning or threshold changes. The plan was logged before any
Hao expression data was downloaded (Log Hao Plan). Full tables,
including the confusion matrix, per-donor scores and unscored cell
types, are in Log Hao Results.

### Dataset and Test Design

- **Data:** the 3' data from Hao et al. 2021 (GSE164378): 161,764 cells
  from 8 donors at three time points (Log Hao Plan).
- **Citation:** Hao Y, Hao S, Andersen-Nissen E, et al. "Integrated
  analysis of multimodal single-cell data." Cell 184(13),
  3573-3587.e29 (2021). https://doi.org/10.1016/j.cell.2021.04.048.
  GEO accession
  [GSE164378](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE164378).
- **Main test:** day 0 cells whose Hao label maps to one of the eight
  classes, 50,832 cells. The main metric is macro F1 (Log Hao Plan).
- **Not scored:** 2,532 day 0 cells with labels outside the eight
  classes, such as MAIT and gdT (Log Hao Plan).
- **Gene matching:** 13,437 of our 13,692 genes were matched, including
  1,977 of the 2,000 model genes. The 23 missing model genes were filled
  with their training mean, as planned (Log Hao Checks).

**Control.** Before the Hao test, the 527 PBMC3K test cells were run
through the same external pipeline. With all genes, it reproduced the
notebook 05 scores exactly. With only the matched genes, 2 to 4 of the
527 calls changed per model (Log Hao Results).

### Day 0 Results

Accuracy and macro F1 are in the table under
[Key Results](#key-results). F1 per class (Log Hao Results):

| Cell type | Logistic Regression | PyTorch NN | XGBoost | Random Forest |
|---|---:|---:|---:|---:|
| B cells | 0.9980 | 0.9983 | 0.9917 | 0.9928 |
| CD14 Monocytes | 0.9515 | 0.9691 | 0.9860 | 0.9881 |
| CD16 Monocytes | 0.7856 | 0.8605 | 0.9444 | 0.9448 |
| CD4 T cells | 0.8048 | 0.8022 | 0.7972 | 0.8067 |
| CD8 T cells | 0.3806 | 0.3447 | 0.4685 | 0.4874 |
| Dendritic cells | 0.8409 | 0.8616 | 0.8693 | 0.9036 |
| NK cells | 0.8737 | 0.8693 | 0.8662 | 0.8729 |
| Platelets | 0.9363 | 0.9276 | 0.7141 | 0.9433 |

**CD8 T cells were the weakest class for every model.** Recall was
0.2602 for Logistic Regression, 0.2288 for the NN, 0.3696 for XGBoost
and 0.3965 for Random Forest (Log Hao Results).

**Donors.** Random Forest had the highest macro F1 for all eight donors.
The order of the other three models varied by donor (Log Hao Results).

**Subtypes** (Log Hao Results):

- **CD8 Naive** (3,267 cells): almost all were called CD4 T cells.
  Recall was 0.0012 to 0.0015.
- **CD4 CTL** (678 cells): most often called CD8 T cells by every model.
  Recall was 0.0177 to 0.2493.
- **pDC** (279 cells): most often called Dendritic cells, as mapped.
  Recall was 0.9928 for Logistic Regression and 0.9892 for the NN, but
  0.7348 for Random Forest and 0.7384 for XGBoost.

### Secondary Analyses

These were planned, but do not replace the main result (Log Hao Plan,
Log Hao Results).

- **All time points** (153,460 cells, including day 0): macro F1 was
  0.8160 for Logistic Regression, 0.8303 for the NN, 0.8264 for XGBoost
  and 0.8696 for Random Forest.
- **Rescaling day 0 with Hao's own gene means and SDs:** macro F1 rose
  for Logistic Regression (0.8314) and the NN (0.8397), and fell for
  XGBoost (0.7738) and Random Forest (0.8264). This uses the test data's
  own distribution, so it is an adaptation analysis.

### Logged Predictions

1. **CD8 Naive cells would mostly be called CD4 T cells:** supported for
   all four models (Log Hao Results).
2. **Macro F1 would be lower than on PBMC3K:** supported for all four
   models. The drops were 0.143 for Logistic Regression, 0.112 for the
   NN, 0.067 for XGBoost and 0.013 for Random Forest. Random Forest's
   small drop is partly because its PBMC3K macro F1 was held down by low
   recall on 9 Dendritic cells and 2 Platelets. Its accuracy fell from
   0.9639 to 0.8558 (Log Hao Results).
3. **Platelets might score poorly:** descriptive only, with no pass/fail
   criterion. F1 was 0.714 for XGBoost and 0.928 to 0.943 for the other
   three models (Log Hao Results).

### Error Breakdown (Not in the Plan)

This was calculated after seeing the results (Log Hao Results).

- Most errors were among CD4 T cells, CD8 T cells and NK cells: 80.8% for
  Logistic Regression, 86.4% for the NN, 89.0% for XGBoost and 92.6% for
  Random Forest.
- CD8 Naive cells do not explain all the missed CD8 T cells. Without
  them, CD8 T cell recall was still only 0.4342 for Logistic Regression,
  0.3819 for the NN, 0.6175 for XGBoost and 0.6622 for Random Forest.

### Exploratory: CD4 and CD8 T Cells Merged

**This analysis is exploratory and was chosen after seeing the results.
It describes the errors and is not a validation result.** CD4 T cells
and CD8 T cells were merged into one class in both the labels and the
existing calls. The models were not changed. Macro F1 here is over seven
classes, so it is not directly comparable with the eight-class scores
(Log Hao Results).

| Model | Accuracy, T cells merged | Macro F1, seven classes |
|---|---:|---:|
| Logistic Regression | 0.9361 | 0.9063 |
| PyTorch NN | 0.9466 | 0.9207 |
| XGBoost | 0.9552 | 0.9041 |
| Random Forest | 0.9630 | 0.9445 |

### Limits of This Test

- Our CD8 T cell class came from cytotoxic, CD3D-high cells in the NK
  cells cluster. It does not represent naive or many memory CD8 T cells
  (Log Hao Results).
- CD8A and CD8B are not among the 2,000 model genes, so no model can use
  them (Log Hao Results).
- Hao's labels were made partly from RNA, so they are not fully
  independent of gene expression (Log Hao Results).
- GPX1, which is high in Platelets and CD14 Monocytes in PBMC3K, is one
  of the 23 missing model genes. The effect of filling these genes on
  the Hao scores was not measured (Log Hao Checks, Log Hao Results).
- 14 gene matches are doubtful. None is a model gene, so they affect
  only the normalization total (Log Hao Checks).
- Donor and batch cannot be separated: donors P1 to P4 are Batch 1 and
  P5 to P8 are Batch 2 (Log Hao Results).
- This is one external dataset with eight donors, so the new model
  ranking may not hold elsewhere (Log Hao Results).

### Files

| File | Purpose |
|---|---|
| `scripts/download_hao.py` | Download the Hao data |
| `scripts/hao_common.py` | Shared code |
| `scripts/build_hao_dataset.py` | Build the matched dataset |
| `scripts/run_hao_external_validation.py` | Run the control and Hao tests |
| `scripts/hao_error_analysis.py` | Error breakdown, CD8 subtype calls and merged T cell scores |
| `tests/test_hao_external_validation.py` | External validation tests |
| `external_validation/` | Gene alias table and small score tables |

The Hao data itself is not in git.

## Important Limitations

- The 2,000 highly variable genes used by the models were selected on
  the training cells only (nb05 c5 [5]), so gene selection did not see
  the test cells. It did see all 2,106 training cells, including those
  used as cross-validation folds and as the NN validation set, which
  can make those scores slightly optimistic.
- The labels come from Leiden clustering and subclustering run on the
  same cells and the same expression data the models learn from,
  including the test cells. Test accuracy therefore partly measures how
  well a classifier recovers that clustering, not agreement with an
  independent ground truth.
- "CD8 T cells" may include MAIT or gamma-delta T cells, and some naive
  CD8 T cells probably remain in "CD4 T cells" (Log 2026-12-23, "Label
  Refinement Decision: Six Classes to Eight").
- Dendritic cell and Platelet SHAP results rest on 5 cells and 1 cell,
  respectively, in the 300-cell SHAP sample (nb06 c4 [5]; and on 9 and
  2 cells in the test set, nb05 c4 [4]), so they are illustrative only.
- PBMC3K does not provide authoritative cell-level labels for the
  final eight classes used here. The labels were derived from Leiden
  clusters, differential expression, canonical markers, biological
  validation, and the subclustering vote described above.
- Internal PBMC3K classification performance therefore measures the
  ability to reproduce these derived labels from the same broad
  expression domain.
- Platelets and dendritic cells are rare, so per-class performance
  estimates are unstable.
- All four models scored lower on the one external dataset tested, and
  the model ranking changed, so PBMC3K scores should not be expected on
  new data (Log Hao Results).
- CD8 T cells were poorly recognized in the external data, with F1 of
  0.3447 to 0.4874 (Log Hao Results).
- The external test has its own limits, listed under
  [Limits of This Test](#limits-of-this-test).
- The 2,000-HVG feature count was fixed early in Phase 2 and used
  unchanged through every downstream step. A planned comparison against
  alternative counts (e.g., 1,000 or 3,000) was never run.

## Background Reading

The following articles were supplied at the beginning of the project:

1. **Robust and interpretable prediction of gene markers and cell types
   from spatial transcriptomics data** - Nature Communications (2026)\
   https://www.nature.com/articles/s41467-026-68487-0

2. **scCURE identifies cell types responding to immunotherapy and
   enables outcome prediction** - Zou X, Liu Y, Wang M, et al. Cell
   Reports Methods 3(11), 100643 (2023)\
   https://www.cell.com/cell-reports-methods/fulltext/S2667-2375(23)00314-4

3. Angel A, Naom L, Nabet-Levy S, Aran D. **xCell 2.0: robust algorithm for cell type
   proportion estimation predicts response to immune checkpoint
   blockade.** Genome Biology (2025).\
   https://doi.org/10.1186/s13059-025-03784-3

## Technology

- Python
- Scanpy / AnnData
- NumPy / Pandas / SciPy
- scikit-learn
- XGBoost
- PyTorch
- SHAP
- Matplotlib
- Git / GitHub
- JupyterLab

## Reproducibility Principles

The project aims to record:

- dataset/version used
- cells and genes before/after major processing steps
- exact preprocessing/model parameters
- random seeds
- software versions
- output artifact paths
- scientific rationale for major decisions
- Git commits associated with milestones

## Current Next Step

All planned phases are done, and the final report is
[`paper/report.md`](paper/report.md). The next step it suggests is to
rebuild the CD8 T cell class, add genes such as CD8A and CD8B, retrain,
and test on a second outside dataset. PyTorch NN SHAP attribution is now done (nb06 c12 [13] to c14
[15]). Splitting the NK cells cluster showed that most of it was CD8 T
cells (271 of 425, nb03 c71 [71]). NKG7, CCL5, and GZMK still rank high
for CD4 T cells, but higher expression pushes predictions away from that
class (nb06 c17 [17]), so they mark CD4 T cells by their absence and are
not evidence of a cytotoxic subpopulation. Method details, including the
SHAP configuration bugs fixed along the way, are in
`docs/research_log.md`.
