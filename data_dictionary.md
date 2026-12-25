# Data Dictionary — Stage 1 Block-Level Dataset

**Project:** DSS301 / DSSA301 Final Project — Stage 1 (Fruit-count prediction)
**File:** `stage1_blocks_clean.csv`
**Unit of observation:** one planting block (one row)
**Rows:** 67 candidate target blocks (all 20 sampled plants present)
**Coverage:** planting dates 2026-07-04 to 2026-10-17; zones 3 to 10
**Prepared:** 2026-12-25

## Columns

| Column | Type | Unit | Measurement cutoff | Role | Definition / source |
|---|---|---|---|---|---|
| `block_id` | text | — | Identifier | Metadata | Block code from the raw `Block` column (A01…A66, B01…B46). Do not use as a predictor. |
| `zone` | integer | — | Identifier | Metadata | Management zone from the merged `Zone` column in the raw sheet. Used for validation splits. |
| `planting_date` | date (YYYY-MM-DD) | — | Planting | Metadata | Transplant date from the raw `Planting Date` column (Excel serial). Checked against the sheet's date text: 0 mismatches. |
| `raw_sheet_row` | integer | — | — | Traceability | Row number in `data_raw/QA_QC-Management_raw.xlsx`, sheet `D1. QAQC Raw Data`. |
| `survival_rate_pct_7dat` | float | % | 7 DAT | Feature | `alive / (alive + dead) × 100` from raw columns N (Plant Survival) and O (Dead Plant). `alive + dead = 20` for all 67 blocks. |
| `vigor_mean_30dat` | float | score 1–5 | 30 DAT | Feature | Mean of 20 plant vigor scores (raw columns T…AM). |
| `height_mean_cm_30dat` | float | cm | 30 DAT | Feature | Mean height of 20 plants (raw columns AO…BH). |
| `canopy_mean_cm_30dat` | float | cm | 30 DAT | Feature | Mean canopy diameter of 20 plants (raw columns BK…CE). |
| `branches_mean_30dat` | float | count | 30 DAT | Feature | Mean branch count of 20 plants (raw columns CF…CZ). |
| `flowers_mean_per_plant_45dat` | float | flowers/plant | 45 DAT | Feature | Mean flower count of 20 plants (raw columns DV…EO). |
| `cum_gdd_0_45dat` | float | °C-days | 0–45 DAT | Feature | Sum of daily GDD over 46 days (DAT 0 to 45 inclusive). `GDD_day = max(0, (Tmax + Tmin) / 2 − 10)`. Base 10 °C, no upper cap (same method as the Midterm). |
| `total_rainfall_mm_0_45dat` | float | mm | 0–45 DAT | Feature | Sum of daily precipitation over the same 46 days. |
| `mean_rh_pct_0_45dat` | float | % | 0–45 DAT | Feature | Mean daily relative humidity over the same 46 days. |
| `young_fruits_mean_per_plant_60dat` | float | fruits/plant | 60 DAT | **Target** | Sum of 20 plant fruit counts (raw columns ET…FM) ÷ 20. A block is a candidate only when all 20 counts exist. No imputation. |

## Feature sets for Step 5

- **A — plant only:** `survival_rate_pct_7dat`, `vigor_mean_30dat`, `height_mean_cm_30dat`, `canopy_mean_cm_30dat`, `branches_mean_30dat`, `flowers_mean_per_plant_45dat`
- **B — weather/GDD only:** `cum_gdd_0_45dat`, `total_rainfall_mm_0_45dat`, `mean_rh_pct_0_45dat`
- **C — combined:** all 9 features
- **Metadata (never predictors):** `block_id`, `zone`, `planting_date`; `raw_sheet_row` is traceability only.

## Data sources

| Item | Detail |
|---|---|
| Plant data | `data_raw/QA_QC-Management_raw.xlsx`, sheet `D1. QAQC Raw Data`. Real Red Sky 86 farm records. |
| Farm reference point | 12.140874° N, 104.0848521° E (WGS 84), from `data_raw/farm_location.md`. |
| Weather provider | Open-Meteo Historical Weather API (archive), daily data, ERA5-based reanalysis. |
| Weather grid point | 12.196836° N, 104.095406° E, elevation 127 m (nearest grid point; not an on-farm sensor). |
| Weather period | 2026-06-25 to 2026-12-10, timezone Asia/Phnom_Penh (UTC+07:00). |
| Weather retrieved | 2026-12-25 |
| Weather variables | `temperature_2m_max`, `temperature_2m_min`, `precipitation_sum`, `relative_humidity_2m_mean` |
| Weather quality | 169 days, 0 missing values |

## Cleaning decisions and quality notes

1. **67 candidate targets verified.** 89 data rows fall in rows 7–95; 67 blocks have all 20 plant fruit counts (rows 7–95, excluding spacer rows and rows with incomplete fruit counts). 46 other block rows with an ID (rows up to 129) have no complete 60 DAT target and are not used.
2. **Survival denominator.** The `F` column (seedling leaf/stage count) varies from 0 to 20 and does not match the survival counts. `N + O = 20` for all 67 blocks, so survival uses `N / (N + O)`. For A01: 18 / 20 = 90%, matching the brief.
3. **A01 check against the brief.** Survival 90%, height 31.01 cm, flowers 1.25/plant, target 36.8 fruits/plant (736 ÷ 20): all match.
4. **Block IDs and zones.** The raw sheet stores `Zone` in merged cells over groups of block rows. Rows without a block ID (10 rows) are spacer/partial rows and were excluded. One row has the label `B11*` (a duplicate-style entry); it has no target data and is not in the cleaned set.
5. **0–45 DAT window.** 46 days inclusive (planting date + 0 to +45). All 67 blocks have all 46 weather days.
6. **GDD method.** Base 10 °C, no upper cap: `GDD_day = max(0, (Tmax + Tmin) / 2 − 10)`. This is the same method used in the Midterm.
7. **No missing values and no duplicate block IDs** in the final 67-row table.

## Model outputs and validation

| File | Content |
|---|---|
| `outputs/model_metrics.csv` | MAE, RMSE, R² and 95% bootstrap CIs (2,000 resamples) for mean baseline, Ridge and Random Forest × sets A, B, C; both validation schemes. |
| `outputs/predictions.csv` | Block-level 5-fold CV predictions: one row per block, one column per model/set, plus `pred_recommended_rf_C` (out-of-fold, held-out blocks). |
| `outputs/predictions_zone_cv.csv` | Leave-one-zone-out predictions, same layout. |
| `outputs/weather_value_test.csv` | Paired bootstrap C vs A: ΔMAE, ΔRMSE, 95% CIs, % blocks where C is better. |
| `outputs/per_zone_errors.csv` | MAE, RMSE, bias and actual/predicted mean by zone. |
| `outputs/rf_feature_importance.csv` | Mean RF impurity importance across the 5 block-CV folds (set C). |
| `outputs/tuning_choices.csv` | Hyperparameters chosen inside each training fold. |
| `outputs/redundancy_check.csv` | Post-hoc sensitivity: `C_reduced` (7 features; drops canopy and branches). |
| `outputs/eda_summary.csv`, `feature_correlations.csv`, `collinearity_pairs.csv`, `vif.csv`, `zone_profile.csv` | Step 4 EDA tables. |
| `outputs/quality_summary.csv` | Step 2 quality checks. |
| `outputs/site_satellite_map.png` | Satellite image at the farm pin (Esri World Imagery, zoom 17). |

### Validation schemes

- **`block_cv`** — 5-fold StratifiedKFold on `zone`, shuffled (seed 42). Every block is held out once; folds keep the zone mix. Tests a new block in a known zone.
- **`zone_cv`** — leave-one-zone-out, 8 folds. Every block is held out once; the whole zone is unseen. Tests a new zone.
- **Leakage control:** scaler, Ridge alpha and RF settings are fitted by inner CV inside each training fold only. `block_id`, `zone`, `planting_date` and `raw_sheet_row` are never predictors.
- **Best model:** Random Forest, set C (combined). Block CV: MAE 6.36, RMSE 8.49, R² 0.34. Use `pred_recommended_rf_C` only for zones present in training; typical error ≈ ±6 fruits/plant.
