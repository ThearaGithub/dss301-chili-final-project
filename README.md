# DSS301 / DSSA301 Final Project — Stage 1

**Young chili fruit-count prediction at 60 DAT (15 days ahead), block level**
Red Sky 86 F1 · 67 blocks · Damnak Trayoeng village, Phnom Kravanh district, Pursat Province, Cambodia

**Group 5:** Khon Sotheara · Khann Udomvirak · Chea Sela · Cheang Youpheng
**Course:** DSS301 / DSSA301 — Data Science for Smart Agriculture, RUPP
**Date:** 25 December 2026

![Farm reference point](outputs/site_satellite_map.png)

## 1. What this project does

We predict the **mean number of young fruits per chili plant at 60 days after transplanting (DAT)**.
The model uses only data that is known by **45 DAT**:

| Group | Features | Cutoff |
|---|---|---|
| Plant (6) | survival rate, vigor, height, canopy, branches, flowers per plant | 7–45 DAT |
| Weather (3) | cumulative GDD (base 10 °C, no cap), total rainfall, mean relative humidity | 0–45 DAT |

- **Target:** mean young fruits per plant at 60 DAT, from 20 sampled plants per block.
- **Unit:** one block (one row). **n = 67** eligible blocks, zones 3–10.
- **Stage 1 is not harvest yield.** It predicts young fruit count only. Stage 2 will convert it to a potential fruit-cohort weight.
- **Metadata, never predictors:** `block_id`, `zone`, `planting_date`. `raw_sheet_row` is for traceability only.

## 2. Main results

Two grouped validation schemes use the **same 67 rows and the same folds** for feature sets A, B, and C:

- **Block-level 5-fold CV:** each block is held out once; folds are stratified by zone (seed 42). This tests a **new block in a known zone**.
- **Leave-one-zone-out CV:** all blocks of one zone are held out together (8 folds). This tests a **new, unseen zone**.
- Scalers, Ridge alpha, and Random Forest settings are chosen by **inner CV on the training fold only**. No test-fold target is used to fit or tune.

### Block-level 5-fold CV (n = 67)

| Model | Feature set | MAE | RMSE | R² |
|---|---|---:|---:|---:|
| Mean baseline | — | 8.79 | 10.56 | −0.02 |
| Ridge | A: plant only | 8.90 | 10.71 | −0.05 |
| Ridge | B: weather/GDD only | 9.19 | 11.54 | −0.22 |
| Ridge | C: combined | 9.63 | 13.09 | −0.57 |
| Random Forest | A: plant only | 7.62 | 9.70 | 0.14 |
| Random Forest | B: weather/GDD only | 6.80 | 9.04 | 0.25 |
| **Random Forest** | **C: combined** | **6.36** | **8.49** | **0.34** |

- Best model: **Random Forest with the combined set C** — MAE **6.36** fruits/plant (95% bootstrap CI 5.07–7.77), RMSE **8.49**, R² **0.34**.
- That is a **28% lower MAE** than the mean baseline (8.79). Typical error is about **6 fruits/plant, ≈31% of the mean (20.61)**.
- **Leave-one-zone-out CV:** no model beats the mean baseline (MAE 9.69). RF C: MAE 10.93, RMSE 14.20, R² −0.85. **The model does not transfer to a new zone.**

### Does weather/GDD add value?

Paired bootstrap over blocks (2,000 resamples), C minus A (negative = combined better):

| Validation | Model | ΔMAE [95% CI] | ΔRMSE [95% CI] | Blocks where C is better |
|---|---|---|---|---:|
| Block CV | Random Forest | **−1.26 [−2.27, −0.22]** | −1.21 [−2.54, +0.26] | 64% |
| Block CV | Ridge | +0.74 [−0.58, +2.86] | +2.38 [−0.71, +6.95] | 58% |
| New zone | Random Forest | +0.57 [−0.22, +1.39] | +1.24 [+0.34, +2.10] | 43% |
| New zone | Ridge | +0.45 [+0.15, +0.75] | +0.64 [+0.40, +0.87] | 40% |

- **Known zone, Random Forest:** weather adds a modest, significant MAE gain (−1.26 fruits/plant). The RMSE gain is uncertain (CI crosses 0).
- **Ridge:** weather does not help; collinearity hurts the linear model.
- **New zone:** weather does not help. No model beats the mean baseline.
- **Caution:** weather tracks zone and planting date (|r| 0.80–0.88). The gain is partly zone/time identification — **association, not causation**.

## 3. Files

```
Final Project/
├── DSS301_Final_Project_Stage1.ipynb   # main notebook: Steps 1–6, executed, 0 errors
├── DSS301_Final_Project_Stage1.html    # HTML export of the executed notebook
├── stage1_blocks_clean.csv             # cleaned dataset: 67 blocks × 14 columns
├── data_dictionary.md                  # column definitions, sources, cleaning decisions
├── progress_log.md                     # dated work record, Steps 1–6
├── README.md                           # this file
├── PRESENTATION_SCRIPT.md              # speaker script for all 4 members
├── DSS301_Stage1_Slides.pptx           # 14-slide deck with logos on every slide
├── DSS301_Stage1_Slides.pdf            # PDF copy of the deck
├── build_stage1_dataset.py             # rebuild the clean CSV from raw data
├── stage1_eda_models.py                # Steps 4–6: EDA, models, metrics, figures
├── assets/logos/                       # RUPP, Faculty of Engineering, DSE logos
├── data_raw/                           # raw workbook, daily weather, farm pin
├── outputs/                            # metrics, predictions, EDA tables, figures
├── scripts/
│   ├── run_all.sh                      # run the whole pipeline
│   ├── make_slides.py                  # build the slide deck
│   ├── requirements.txt                # Python packages needed
│   └── presenter/                      # per-member speaker scripts
└── drive-download-20261225T032534Z-1-001/  # lecturer's course package (unchanged)
```

### Key outputs (`outputs/`)

| File | Content |
|---|---|
| `predictions.csv` | Block-level 5-fold CV predictions, one row per block (all models and sets) |
| `predictions_zone_cv.csv` | Leave-one-zone-out predictions, one row per block |
| `model_metrics.csv` | MAE, RMSE, R², bootstrap CIs, per-fold MAE — both schemes |
| `weather_value_test.csv` | Paired bootstrap: C vs A |
| `per_zone_errors.csv` | Error by zone for baseline, Ridge C, RF C |
| `rf_feature_importance.csv` | Mean RF impurity importance (set C, 5 folds) |
| `tuning_choices.csv` | Hyperparameters chosen inside each training fold |
| `redundancy_check.csv` | Post-hoc sensitivity: `C_reduced` (7 features) |
| `eda_summary.csv`, `feature_correlations.csv`, `collinearity_pairs.csv`, `vif.csv`, `zone_profile.csv` | Step 4 tables |
| `quality_summary.csv` | Step 2 quality checks |
| `fig_*.png` | 6 figures used in the notebook and slides |
| `site_satellite_map.png` | Satellite image at the lecturer's farm pin (Esri World Imagery) |

## 4. Reproduce

Needs Python 3 with the packages in `scripts/requirements.txt`.

```bash
cd "Final Project"
python -m pip install -r scripts/requirements.txt   # or use a virtual environment
bash scripts/run_all.sh
```

Run `run_all.sh` with a Python that has `scikit-learn`, and make sure the notebook kernel uses the same Python. If needed, register a kernel once and pass its name: `python -m ipykernel install --user --name dss301 --display-name "DSS301 Python"` then `PYTHON=python KERNEL=dss301 bash scripts/run_all.sh`. See the header of `scripts/run_all.sh`.

`run_all.sh` runs, in order:
1. `build_stage1_dataset.py` — rebuild `stage1_blocks_clean.csv` from the raw workbook and weather CSV.
2. `stage1_eda_models.py` — Step 4 EDA, Step 5 models, Step 6 figures and tables.
3. The notebook — execute in place and export HTML.
4. `scripts/make_slides.py` — rebuild `DSS301_Stage1_Slides.pptx` with speaker notes.

The exact run commands used to verify this repo:

```bash
python build_stage1_dataset.py
python stage1_eda_models.py
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 DSS301_Final_Project_Stage1.ipynb
jupyter nbconvert --to html DSS301_Final_Project_Stage1.ipynb
python scripts/make_slides.py
```

Check done: notebook executed top to bottom with **0 errors** (28 cells, 15 code cells). The script and the notebook give the same model metrics and predictions (identical file hashes).

## 5. Data and decisions

- **Plant data:** real farm records — `data_raw/QA_QC-Management_raw.xlsx`, sheet `D1. QAQC Raw Data` (123 rows, rows 7–129). The synthetic 72-block and Lab 1 data are **not** used.
- **Candidate targets:** a block is eligible only when all 20 plant fruit counts exist — **67 blocks**. No target was invented or imputed.
- **A01 check:** survival 90%, height 31.01 cm, flowers 1.25/plant, target 36.8 fruits/plant (736 ÷ 20) — all match the brief.
- **Survival rate:** `alive / (alive + dead) × 100`. Column `F` varies 0–20 and is not a valid planted count. `alive + dead = 20` for all 67 blocks.
- **Rows excluded:** 10 spacer/partial rows without a block ID and the duplicate-style `B11*` row.
- **Weather:** Open-Meteo Historical Weather API (ERA5-based reanalysis), retrieved 2026-12-25, timezone `Asia/Phnom_Penh`. Grid point 12.196836° N, 104.095406° E, 127 m — gridded reanalysis, **not an on-farm sensor**.
- **GDD:** base 10 °C, no upper cap: `GDD_day = max(0, (Tmin + Tmax)/2 − 10)`, same as the Midterm.
- **0–45 DAT:** 46 days inclusive (planting date + 0 to +45). All blocks have 46/46 weather days.
- **Farm pin:** 12.140874° N, 104.0848521° E (from `data_raw/farm_location.md`).

### Points to confirm with the lecturer

1. Survival denominator `alive / (alive + dead)` instead of column `F`.
2. Exclusion of the 10 spacer rows and the `B11*` row.
3. Gridded Open-Meteo weather at the farm pin instead of on-farm sensors.

## 6. Limitations and how to use the predictions

- **Small sample:** 67 blocks in 8 zones (5–12 per zone). CIs are wide; one 5-fold split is noisy.
- **Known zones only:** use `pred_recommended_rf_C` in `outputs/predictions.csv` for blocks in zones seen in training. Do not use it for a new zone or farm.
- **Typical error ≈ ±6 fruits/plant** (MAE 6.36) on held-out blocks in known zones. Use predictions for broad ranking, not exact per-block forecasts.
- **Post-hoc sensitivity:** `C_reduced` (7 features, dropping canopy and branches) gave slightly better block-CV MAE 5.98. It is reported as a sensitivity check only; it was **not** used to pick the main model.
- **Not harvest yield:** the target is young fruit count at 60 DAT.

## 7. Group 5

| Member | Part in the presentation |
|---|---|
| Khon Sotheara | Slides 1–4: task, site, data, Steps 1–3 |
| Khann Udomvirak | Slides 5–6: Step 4, distributions and correlations |
| Chea Sela | Slides 7–9: Step 5 design and results, actual vs predicted |
| Cheang Youpheng | Slides 10–14: weather value, zone errors, importance, limits, thanks |

The full spoken script and timing are in `PRESENTATION_SCRIPT.md` and `scripts/presenter/`.
