# Progress Log — DSS301/DSSA301 Final Project, Stage 1

## 2026-12-25 — Steps 1–6 complete

**Status:** Stage 1 complete. Steps 1–6 done. Notebook executes with 0 errors. Slides, scripts, README and GitHub repository prepared.

### Source material
- Stage 1 brief: `DSSA301_Stage_1_Instructions (1).pdf`.
- Raw plant data: `data_raw/QA_QC-Management_raw.xlsx` (copied from the zip folder `01 - Original Farm Datasets`).
- Farm pin: `data_raw/farm_location.md` — 12.140874° N, 104.0848521° E, Damnak Trayoeng village, Phnom Kravanh district, Pursat Province.
- Weather: downloaded from Open-Meteo Historical Weather API for the farm pin, 2026-06-25 to 2026-12-10, timezone Asia/Phnom_Penh. Saved as `data_raw/weather_daily_openmeteo_2026.csv`.
- Lecturer's course package copied to `drive-download-20261225T032534Z-1-001/` (unchanged).
- Satellite image at the pin saved as `outputs/site_satellite_map.png` (Esri World Imagery, zoom 17, 1024 × 1024).

### Step 1 — Inspect original data
- Found 123 data rows in the raw sheet (`D1. QAQC Raw Data`, rows 7–129): 113 rows with a block ID and 10 spacer/partial rows.
- Block IDs run A01–A66 and B01–B46. Zones are in merged cells (values 1–10).
- **67 candidate targets verified:** exactly 67 blocks have all 20 sampled-plant young-fruit counts at 60 DAT. No target was invented or imputed.
- **A01 matched the brief exactly:** survival 90% (18/20), height 31.01 cm, flowers 1.25/plant, target 36.8 fruits/plant (736 ÷ 20).
- Issues found: the `F` column varies (0–20) and cannot be the survival denominator, while `N + O = 20` for all 67 blocks; one row is labelled `B11*` with no data; zone and block ID cells are partly merged.

### Step 2 — Prepare the dataset
- Aggregated 20 plants per block for vigor, height, canopy, branches, flowers, and young fruits.
- Joined weather by planting date over 0–45 DAT (46 days inclusive): cumulative GDD (base 10 °C, no cap), total rainfall, mean relative humidity.
- Checks passed: 67 rows, 67 unique block IDs, 0 missing values, 0 duplicate IDs, 46 weather days per block, planting-date serial vs text 0 mismatches.
- Output: `stage1_blocks_clean.csv` (67 × 14); QC table: `outputs/quality_summary.csv`.

### Step 3 — Features and target
- 9 core features plus target defined; `block_id`, `zone`, `planting_date` kept as metadata only.
- Target range: 6.65 to 50.65 fruits/plant; mean 20.61; median 18.70; SD 10.51; mild skew +0.64.
- Data dictionary written: `data_dictionary.md`.
- Notebook written and executed: `DSS301_Final_Project_Stage1.ipynb`.

### Step 4 — Explore the data
- 67 rows, 0 missing, 0 duplicate IDs, 0 IQR outliers on the target.
- Weak linear signal: all correlations with the target are |r| ≤ 0.26 (survival −0.26, mean RH −0.24, rainfall −0.22, GDD +0.18, branches −0.14, vigor −0.10, flowers −0.09, canopy −0.07, height −0.06).
- Strong redundancy: rainfall–RH r = 0.97 (VIF 23.2 and 29.5); GDD–RH −0.90; GDD–rainfall −0.86; canopy–branches 0.88; height–canopy 0.76; height–branches 0.72.
- Zone confounding: mean target 8.1 (zone 8) to 35.8 (zone 9); weather correlates strongly with zone (GDD +0.80, rainfall −0.86, RH −0.88).
- Action: keep all 9 brief-mandated features for A/B/C; test a 7-feature `C_reduced` (drop canopy + branches) as a sensitivity check only.
- Outputs: `eda_summary.csv`, `feature_correlations.csv`, `collinearity_pairs.csv`, `vif.csv`, `zone_profile.csv`, `fig_feature_distributions.png`, `fig_correlation_heatmap.png`.

### Step 5 — Train and evaluate
- Two grouped validation schemes, same 67 eligible rows and same folds for A, B and C:
  - `block_cv`: 5-fold StratifiedKFold on zone, shuffled (seed 42) — new block in a known zone.
  - `zone_cv`: leave-one-zone-out, 8 folds — new unseen zone.
- Models: mean baseline; Ridge (StandardScaler + Ridge, alpha from 0.1/1/10/100 by inner CV); Random Forest (300 trees; min_samples_leaf and max_features by inner CV).
- Preprocessing and tuning only inside each training fold; no test-fold target used.
- **Block CV results:** mean baseline MAE 8.79, RMSE 10.56; RF A 7.62 / 9.70; RF B 6.80 / 9.04; **RF C 6.36 / 8.49, R² 0.34** (MAE 95% CI 5.07–7.77). Ridge is worse than the baseline for all sets.
- **New-zone CV:** mean baseline MAE 9.69 beats every model; RF C MAE 10.93, RMSE 14.20, R² −0.85. No transport to a new zone.
- RF C cuts MAE by 2.43 (−28%) vs the mean baseline in block CV.
- Outputs: `model_metrics.csv`, `predictions.csv`, `predictions_zone_cv.csv`, `tuning_choices.csv`, `redundancy_check.csv`, `fig_model_comparison.png`.

### Step 6 — Interpret and report
- Actual vs predicted on held-out blocks: typical error ≈ 6 fruits/plant ≈ 31% of mean 20.61 — broad ranking only.
- Weather adds value only for RF in a known zone: C vs A ΔMAE −1.26 (95% CI −2.27 to −0.22), lower absolute error on 64% of blocks; ΔRMSE −1.21 (CI −2.54 to +0.26, crosses 0).
- Ridge: weather hurts (ΔMAE +0.74). New zone: RF ΔMAE +0.57, Ridge +0.45 — no gain.
- Caution: weather tracks zone/date (|r| 0.80–0.88) — association, not causation.
- Errors concentrate in zones 8, 9 and 10 (RF block CV MAE: Z4 0.93, Z8 6.38, Z9 8.15, Z10 11.25). New zone: Z9 predicted 15.5 vs actual 35.8; Z10 33.3 vs 8.5.
- RF importance: GDD 0.205, rainfall 0.169, RH 0.163 (weather ≈ 54%); vigor 0.104, branches 0.100, flowers 0.079, height 0.073, canopy 0.065, survival 0.043.
- Post-hoc sensitivity `C_reduced` (7 features): RF block CV MAE 5.98, RMSE 8.13, R² 0.39 — not used to pick the main model.
- Outputs: `weather_value_test.csv`, `per_zone_errors.csv`, `rf_feature_importance.csv`, `fig_actual_vs_predicted.png`, `fig_zone_errors.png`, `fig_rf_importance.png`.
- Notebook extended to all 6 steps, executed top to bottom with 0 errors (28 cells, 15 code cells); HTML exported. Script and notebook reproduce the same metrics and predictions (identical hashes).

### Deliverables and checks
- Cleaned CSV, data dictionary, notebook (+ HTML), model evaluation and predictions, updated progress log — all complete.
- Slides: `DSS301_Stage1_Slides.pptx` (14 slides, logos on every slide, speaker notes) and PDF copy.
- Speaker script for all 4 members: `PRESENTATION_SCRIPT.md` (one file, one section per member).
- `README.md`, `scripts/run_all.sh`, `scripts/requirements.txt`.
- Scripts re-run check: `build_stage1_dataset.py`, `stage1_eda_models.py`, notebook — all run clean.
- GitHub repository: `ThearaGithub/dss301-chili-final-project` (all files in `Final Project/`, 1:1).

### Open items for the lecturer
- Confirm the survival denominator choice (`alive / (alive + dead)`) is acceptable.
- Confirm whether the `B11*` row and the spacer rows should stay excluded.
- Confirm weather provider choice (Open-Meteo reanalysis) and that gridded weather is acceptable instead of on-farm sensors.
