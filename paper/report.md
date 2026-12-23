# ImmunoType: classifying blood immune cells from single-cell RNA data

## Summary

Can machine learning identify immune cell types from gene activity alone, and which genes does it rely on? I trained four models on a small public blood dataset from one donor, then tested them on eight people they had never seen.

On held-out cells from the original donor, the best model labeled 97.3% correctly. On 50,832 cells from the new donors, the four models scored 83.0% to 85.6%, and their ranking by macro F1 reversed.

Most cell types carried over well. CD8 T cells did not: every model missed at least 60% of them. My best explanation is that my CD8 class was too narrow. It was built from cell-killing T cells, so the models learned that pattern and not CD8 T cells in general.

## Data and labels

PBMC3K is a public [10x Genomics dataset](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0) of 2,700 blood immune cells from one healthy donor. I chose it because it is raw, has the full set of genes and comes without cell labels, so I could build every step myself. PBMC68K Reduced, the other dataset I looked at, was already processed and labeled, with only 700 cells and 765 genes.

### Quality control

I removed cells with fewer than 300 detected genes or at least 5% mitochondrial RNA, which are often damaged. I chose these cutoffs after looking at the data. This left 2,633 cells. I then dropped genes seen in fewer than three cells, leaving 13,692 of 32,738. Finally, I scaled each cell to 10,000 counts and log-transformed the values.

### First labels: six cell types

Leiden clustering gave six groups. I compared each group’s top genes with known markers from CellMarker 3.0 and checked unclear cases by eye. Most were clear, but one group scored highest for CD16 monocytes while its marker plot looked more like CD14. I labeled it CD14.

### Corrected labels: eight cell types

Later, the models’ top genes for CD4 T cells included cell-killing genes such as NKG7, which made me question the labels. I re-clustered the NK, CD4 T and monocyte groups separately. The problem turned out not to be in the CD4 T group, which had no stable CD8 subgroup. It was in the other two:

- **NK group:** 271 of its 425 cells were better described as CD8 T cells.
- **CD14 group:** 175 of its 639 cells were CD16 monocytes, which explains its mixed score.

I split the NK group using CD3D, a T cell marker, and the CD14 group using FCGR3A, a CD16 marker. Clustering varies with the random seed, so I repeated it with 10 seeds. A cell was relabeled only if it fell in the marker-high group in at least 6 of them. Two seeds split the NK group differently, so relying on one could have changed the CD8 T class by about 100 cells. I fixed this rule before training any eight-class model.

| Cell type | All cells | Training | Test |
| --- | --: | --: | --: |
| CD4 T cells | 1,175 | 940 | 235 |
| CD14 monocytes | 464 | 371 | 93 |
| B cells | 342 | 274 | 68 |
| CD8 T cells | 271 | 217 | 54 |
| CD16 monocytes | 175 | 140 | 35 |
| NK cells | 154 | 123 | 31 |
| Dendritic cells | 43 | 34 | 9 |
| Platelets | 9 | 7 | 2 |

## Models and testing

I compared four models that learn in different ways: Logistic Regression, Random Forest, XGBoost and a small PyTorch neural network. Logistic Regression is linear, Random Forest and XGBoost are built from decision trees, and the neural network (two hidden layers, 256 and 64 units) can pick up more complex patterns. I didn’t know which would work best, and using four let me check whether they relied on the same genes.

**Split.** I used 80% of the cells for training (2,106) and kept 20% for testing (527), with the same split for every model. I kept the class proportions the same because some types are so rare. With only 9 Platelets, a purely random split would have had about a 13% chance of putting none in the test set. The neural network also held back 422 of its training cells to decide when to stop.

**Main score.** I used macro F1, which gives all eight cell types equal weight. A model could miss both test Platelets and lose only about 0.4% accuracy, but up to 12.5 points of macro F1. The downside is that with so few test cells, a single Platelet can move the score by about 4 points. I therefore report accuracy too.

**Gene selection.** The models use the 2,000 most variable genes. I first picked these using all the cells, which gave the test cells a say in what the models could use. To see how much it mattered, I ran Logistic Regression both ways on the six-class labels. It got 520 of 527 test cells right with the leak and 518 without, and only 4 predictions changed. The final models use genes picked from the training cells only.

**Class weighting.** Three of the models gave rare cell types extra weight in training. XGBoost did not.

**Tuning.** I tuned only Logistic Regression, so the comparison slightly favors it. I tried seven values of C, which controls how strongly the model is held back from overfitting, using 5-fold cross-validation on the training cells. The best was 0.0001, the smallest value I tried, so an even smaller one might have done better. I had already seen the test scores when I noticed, so I left it alone.

An earlier six-class round was less clean. Three models were scored on the test cells before cross-validation and tuning, and Logistic Regression was scored twice. I fixed the order before training the final models.

## Results on PBMC3K

Logistic Regression had the top score on PBMC3K, but not by a clear margin.

| Model | Correct (of 527) | Accuracy | Macro F1 |
| --- | --: | --: | --: |
| Logistic Regression | 513 | 97.3% | 0.965 |
| XGBoost | 508 | 96.4% | 0.897 |
| Random Forest | 508 | 96.4% | 0.880 |
| Neural network | 503 | 95.4% | 0.941 |

I compared the models cell by cell with an exact McNemar test, which I chose after seeing the results. None of the differences was significant at 0.05: p = 0.36 against both Random Forest and XGBoost, and p = 0.053 against the neural network. That doesn’t mean the models are equally good, because a test set this small can only detect large differences.

The macro F1 gap over the tree models looks bigger than it is. Most of it comes from Dendritic cells and Platelets, which have only 11 test cells between them. It is still notable that the simplest of the four models kept up with the more complex ones.

*Chart: Most mistakes are between related cell types (Logistic Regression confusion matrix, 527 PBMC3K test cells. Source: project research log.)*

+ Logistic Regression on PBMC3K: 14 of 527 test cells wrong (blue)
+ Predicted type
+ True type · B cells · Dendritic · NK · Platelets
+ B cells called B cells: 68 cells
+ CD14 mono called CD14 mono: 90 cells
+ CD14 mono called CD16 mono: 3 cells (blue)
+ CD16 mono called CD16 mono: 35 cells
+ CD4 T called B cells: 2 cells (blue)
+ CD4 T called CD4 T: 231 cells
+ CD4 T called CD8 T: 2 cells (blue)
+ CD8 T called CD4 T: 3 cells (blue)
+ CD8 T called CD8 T: 48 cells
+ CD8 T called NK: 3 cells (blue)
+ Dendritic called Dendritic: 8 cells
+ Dendritic called NK: 1 cells (blue)
+ NK called NK: 31 cells
+ Platelets called Platelets: 2 cells

Of Logistic Regression’s 14 mistakes, 11 were between closely related cell types. CD4 and CD8 T cells were the hardest to tell apart, with 5 errors. They share most of their genes, and CD8A and CD8B, which best separate them, were not among the 2,000 genes the models used. Three CD8 T cells were called NK cells, which use many of the same cell-killing genes. Three CD14 monocytes were called CD16 monocytes, a closely related type. The other three errors did not fit this pattern.

## Which genes drive the predictions

For each cell type, I took the top 10 genes from four methods: the Logistic Regression coefficients, and SHAP for Random Forest, XGBoost and the neural network. SHAP measures how much each gene pushed a prediction up or down. I called a gene consistent only if it passed two checks:

1. It was in the top 10 for all four methods.
2. Higher expression pushed towards that cell type in all four.

I set this rule before seeing the eight-class gene results, but I did not test other cutoffs.

| Cell type | Consistent genes |
| --- | --- |
| B cells | CD74, CD79A, CD79B, HLA-DQA1, HLA-DRA, MS4A1 |
| CD14 monocytes | FCN1, LGALS2, LYZ, S100A8, S100A9 |
| CD16 monocytes | FCER1G, FCGR3A |
| CD8 T cells | CCL5, CST7, GZMA, GZMK, NKG7 |
| NK cells | GNLY, GZMB, PRF1 |
| Dendritic cells | HLA-DQA1 |
| CD4 T cells | none |
| Platelets | none |

Many of these are known markers, such as MS4A1 and CD79A for B cells and GNLY, GZMB and PRF1 for NK cells. CD4 T cells had none, because the SHAP methods recognized them mainly by what they lack.

Checking direction mattered. NKG7 ranked high for CD4 T cells only because *not* expressing it points to CD4. That was the signal that first made me question my labels. I had read it as a hidden group of cell-killing cells among the CD4 T cells, and that reading was wrong.

Using four methods mattered too, because one model’s list can reflect how that model works. FTL was Random Forest’s top gene for CD14 monocytes but was not in the neural network’s top 10.

Every consistent gene held up when I repeated the analysis on two other samples of 300 cells. There are still limits:

- The four methods learned from the same cells and labels, so agreement doesn’t prove the biology.
- The repeat samples used the same trained models, so they don’t show that retrained models would pick the same genes.
- FCGR3A is partly circular, because I used it to define CD16 monocytes.
- The 300-cell sample had only 5 Dendritic cells and 1 Platelet, so those results are only descriptive.

## External validation on new people

The real test was whether the models work on people they have never seen. [Hao et al. (2021)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8238499) is a public dataset of blood immune cells from eight volunteers in an HIV vaccine trial. I used its 3′ data, which has 161,764 cells across three time points. My main test was the 50,832 cells from day 0, before that vaccination, whose labels matched one of my eight types.

### Why this test was tougher and fairer

**Tougher.** My 527 test cells came from the same donor as my training cells, so they couldn’t show whether the models work on anyone else. Hao also used a newer version of the 10x technology (3′ v3), and its CD8 group includes naive CD8 T cells, which mine mostly missed. There was no match for 23 of my 2,000 genes, so I filled those with their training average. In a control on my own test cells, this changed at most 4 of 527 predictions.

**Fairer.** My labels came from clustering my own data, so the models were partly being graded on copying my work. Hao’s labels used surface proteins as well as RNA, which is evidence I never had. I fixed the main score, the label mapping and my predictions before downloading any expression data, and I didn’t retrain the models. It also gave me 596 Platelets to test on instead of 2.

### Every model scored lower, and the ranking reversed

*Chart: The model ranking reversed on new people (Macro F1 on 527 PBMC3K test cells and 50,832 Hao day 0 cells. The scale does not start at zero. Source: project research log.)*

+ Macro F1. Random Forest (blue) went from last to first.
+ PBMC3K test cells · Hao, 8 new people
+ Logistic Regression: 0.965 to 0.821
+ Logistic Regression 0.965 · 0.821 Logistic Regression
+ Neural network: 0.941 to 0.829
+ Neural network 0.941 · 0.829 Neural network
+ XGBoost: 0.897 to 0.830
+ XGBoost 0.897 · 0.830 XGBoost
+ Random Forest: 0.880 to 0.868 (blue)
+ Random Forest 0.880 · 0.868 Random Forest

Accuracy on Hao was 85.6% for Random Forest, 84.7% for XGBoost, 83.7% for the neural network and 83.0% for Logistic Regression. If I had tested only on PBMC3K and picked the winner, I would have chosen the model that came last here. Random Forest’s small drop is partly misleading: its PBMC3K score was already held down by 11 rare test cells, and its accuracy fell by almost 11 points.

### Most cell types carried over, but CD8 T cells did not

*Chart: CD8 T cells were the weak spot for all four models (F1 by cell type for all four models, 50,832 Hao day 0 cells. Source: project research log.)*

+ F1 on Hao day 0 cells. Each dot is one model; the range is on the right.
+ F1 score (1 is perfect)
+ B cells · 0.99–1.00
+ XGBoost, B cells: 0.992
+ Neural network, B cells: 0.998
+ CD14 monocytes: 0.95–0.99
+ Logistic Regression, CD14 monocytes: 0.952
+ Random Forest, CD14 monocytes: 0.988
+ XGBoost, CD14 monocytes: 0.986
+ Neural network, CD14 monocytes: 0.969
+ CD16 monocytes: 0.79–0.94
+ Logistic Regression, CD16 monocytes: 0.786
+ XGBoost, CD16 monocytes: 0.944
+ Neural network, CD16 monocytes: 0.861
+ Platelets · 0.71–0.94
+ Logistic Regression, Platelets: 0.936
+ Random Forest, Platelets: 0.943
+ XGBoost, Platelets: 0.714
+ Neural network, Platelets: 0.928
+ NK cells · 0.87–0.87
+ Random Forest, NK cells: 0.873
+ XGBoost, NK cells: 0.866
+ Neural network, NK cells: 0.869
+ Dendritic cells · 0.84–0.90
+ Logistic Regression, Dendritic cells: 0.841
+ Random Forest, Dendritic cells: 0.904
+ XGBoost, Dendritic cells: 0.869
+ Neural network, Dendritic cells: 0.862
+ CD4 T cells: 0.80–0.81
+ Random Forest, CD4 T cells: 0.807
+ XGBoost, CD4 T cells: 0.797
+ Neural network, CD4 T cells: 0.802
+ CD8 T cells: 0.34–0.49
+ Logistic Regression, CD8 T cells: 0.381
+ Random Forest, CD8 T cells: 0.487
+ XGBoost, CD8 T cells: 0.469
+ Neural network, CD8 T cells: 0.345
+ XGBoost

With Logistic Regression, CD4 T cells and CD16 monocytes were the weakest after CD8 T cells. The model found 93% and 99% of them, but also put other cells into those groups, including 1,111 CD14 monocytes called CD16.

CD8 T cells were where it broke down. Logistic Regression found only 2,113 of 8,122 (26%). This is what it called the three main CD8 subtypes:

| Hao subtype | Cells | Called CD8 T | Called CD4 T | Called NK |
| --- | --: | --: | --: | --: |
| Naive | 3,267 | 5 | 3,261 | 0 |
| Central memory | 910 | 20 | 889 | 1 |
| Effector memory | 3,928 | 2,084 | 540 | 1,304 |

I had predicted that naive cells would be called CD4 T, and they almost all were, by every model. But they explain only about half of the misses. Without them, Logistic Regression still found just 43% of the CD8 T cells. Random Forest did better, at 66%, but it also missed almost every naive and central memory cell.

My best explanation is that my CD8 class was too narrow. It came from cell-killing T cells in my old NK group, so the models learned “cell-killing T cell” and not “CD8 T cell”. The reverse error fits this: Logistic Regression called 560 of 678 cell-killing CD4 T cells CD8. CD8A, CD8B and CD3D were also missing from my 2,000 genes. I have not tested this explanation by retraining.

Mix-ups among CD4 T, CD8 T and NK cells made up 81% to 93% of each model’s errors. As a check I chose after seeing the results, I merged CD4 and CD8 T cells into one class. Accuracy rose to between 94% and 96%. The models recognize the main cell families well, but not the line between these two T cell types.

### What this test can’t show

I can’t say exactly what caused the drop, because the donors, technology and labels all changed at once. The control suggests the missing genes were not a major cause. Hao’s labels are also not fully independent, because they partly use RNA. I did not score the 2,532 day 0 cells whose types didn’t match any of my eight.

If I had to pick one model for new data, I would pick Random Forest, which had the highest macro F1 for all eight donors. But Hao is only one outside dataset, so I wouldn’t call that settled.

## Limitations and next steps

The main limitation is my labels. They came from clustering the same data the models learned from, test cells included, and I never measured that effect. The PBMC3K scores show how well the models reproduce my labels, not how often they are biologically right.

Other limits:

- **One training donor.** All 2,633 cells came from one person.
- **Imperfect T cell classes.** Some naive CD8 T cells probably remain in my CD4 class. My CD8 class may include other T cell types, such as MAIT or gamma-delta cells.
- **Few rare cells.** The models learned from 34 Dendritic cells and 7 Platelets.
- **Untested choices.** I fixed the number of genes at 2,000 and did not compare other values.

The next step is to rebuild the CD8 class so it includes naive and memory cells, add genes such as CD8A and CD8B, and retrain. That would test my explanation directly. It would also need a second outside dataset, because I have now seen the Hao results and can no longer treat them as a fresh test.

## Code, data and references

The code, tests, saved results and a dated research log are on [GitHub](https://github.com/tshotts07/ImmunoType). A fresh copy of the project reproduced every score exactly on the same computer. I have not tested it on another one.

- **PBMC3K:** 10x Genomics, [3k PBMCs from a Healthy Donor](https://www.10xgenomics.com/datasets/3-k-pbm-cs-from-a-healthy-donor-1-standard-1-1-0), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Hao dataset:** Hao Y, Hao S, Andersen-Nissen E, et al. [Integrated analysis of multimodal single-cell data](https://doi.org/10.1016/j.cell.2021.04.048). *Cell* 184(13), 3573–3587.e29 (2021). Data: [GSE164378](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE164378).
