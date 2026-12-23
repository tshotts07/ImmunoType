# ImmunoType

Can machine learning identify immune cell types from gene activity alone, and which genes does it rely on? I trained four models on a small public blood dataset from one donor, then tested them on eight people they had never seen.

Read more: [the report](paper/report.md) for the full story, [detailed results](docs/detailed_results.md) for every table and source, and the [research log](docs/research_log.md) for dated decisions.

## What I built

I started with PBMC3K, a public dataset of blood immune cells from one healthy donor. It comes without cell labels, so I made my own by clustering the cells and checking each group against known marker genes. After quality control, that gave me 2,633 cells in eight types.

I then trained four models on the same 2,000 genes, partly to see whether they relied on the same ones.

For the harder test, I ran them, without retraining, on 50,832 cells from a dataset labeled by other researchers, Hao et al. (2021).

## What I found

| Model | PBMC3K accuracy | Hao accuracy | PBMC3K macro F1 | Hao macro F1 |
| --- | --: | --: | --: | --: |
| Logistic Regression | 97.3% | 83.0% | 0.965 | 0.821 |
| Neural network | 95.4% | 83.7% | 0.941 | 0.829 |
| XGBoost | 96.4% | 84.7% | 0.897 | 0.830 |
| Random Forest | 96.4% | 85.6% | 0.880 | 0.867 |

*PBMC3K scores are on 527 held-out cells. Macro F1 gives all eight cell types equal weight.*

**Every model scored lower on new people, and the macro F1 ranking reversed.** The PBMC3K winner came last on Hao.

![Macro F1 for the four models on PBMC3K and Hao. All four fall, and Random Forest goes from last to first](figures/report_ranking.png)

**CD8 T cells were the main problem.** Every model missed at least 60% of them on Hao. My best explanation is that my CD8 class was too narrow. It was built from cell-killing T cells, so the models learned that pattern, not CD8 T cells in general. I haven't tested this by retraining.

**Many of the top genes were known markers,** such as MS4A1 and CD79A for B cells and GNLY, GZMB and PRF1 for NK cells. CD4 T cells had no gene that all four models agreed on.

## How to run it

You need Python 3.12 and, on macOS, OpenMP for XGBoost (`brew install libomp`). Run everything in order from the repository root:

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

A fresh copy reproduced every score exactly on my computer, but I haven't tested it on another one. The Hao steps need a lot of memory, so see the [run notes](docs/detailed_results.md#reproduce). There is no notebook 04: clustering and labeling are in notebook 03.

## Main limitations

- **My labels aren't ground truth.** They came from clustering the same data the models learned from, so PBMC3K scores show how well the models reproduce them, not biological truth.
- **One training donor, and few rare cells.** The PBMC3K test set had only 9 Dendritic cells and 2 Platelets.
- **One outside dataset.** The ranking changed again when I rescaled the Hao data, so I wouldn't call it settled.

## Data credits and licence

- **PBMC3K:** 10x Genomics, [3k PBMCs from a Healthy Donor](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Hao dataset:** Hao Y, Hao S, Andersen-Nissen E, et al. [Integrated analysis of multimodal single-cell data](https://doi.org/10.1016/j.cell.2021.04.048). *Cell* (2021). Data: [GSE164378](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE164378).
- **Marker genes:** [CellMarker 3.0](https://doi.org/10.1093/nar/gkag1040).

My code is under the [MIT License](LICENSE).
