# Presentation Script — Stage 1, Group 5

**Deck:** `DSS301_Stage1_Slides.pptx` (14 slides, 16:9)
**Total time:** about 11–12 minutes + questions
**Rule:** each member speaks only on their own slides. Change speaker at the slide change.

| Speaker | Slides | Topic | Target time |
|---|---|---|---:|
| Khon Sotheara | 1–4 | Task, site, data, Steps 1–3 | 3:00 |
| Khann Udomvirak | 5–6 | Step 4: distributions, correlations, redundancy | 2:00 |
| Chea Sela | 7–9 | Step 5: validation design and results; actual vs predicted | 3:00 |
| Cheang Youpheng | 10–14 | Step 6: weather value, zone errors, importance, limits, thanks | 3:30 |

The same notes are inside the `.pptx` file as speaker notes (one note per slide).

---

## Khon Sotheara — Slides 1–4 (about 3:00)

### Slide 1 — Title (0:30)
"Good morning everyone. We are Group 5. Our Stage 1 project predicts the mean number of young chili fruits per plant at 60 days after transplanting. We use only plant and weather data that is known by 45 days. So this is a 15-day-ahead prediction, at block level. The farm is Red Sky 86 F1 chili in Pursat Province, at the lecturer's reference pin shown on the map."

### Slide 2 — The task (0:50)
"The task has one clear goal. Use nine early features to predict the mean young fruits per plant at 60 DAT.
On the left are the inputs: survival at 7 DAT; vigor, height, canopy and branches at 30 DAT; flowers at 45 DAT; and three weather features for 0 to 45 DAT — GDD, rainfall and mean relative humidity.
In the middle is the target: the mean young fruits per plant from 20 sampled plants at 60 DAT. We have 67 eligible blocks. The target ranges from 6.65 to 50.65, with a mean of 20.61.
On the right is an important rule. Block ID, zone and planting date are metadata only. They are never predictors. Also, Stage 1 predicts young fruit count, not final harvest yield. Stage 2 will convert it to fruit weight."

### Slide 3 — Data and site (0:50)
"We used one real farm. The plant data comes from the Red Sky 86 QA/QC workbook, sheet D1. It contains 67 candidate blocks in zones 3 to 10, planted between 4 July and 17 October 2026. We did not use the synthetic 72-block data.
The weather comes from the Open-Meteo historical weather API, at the lecturer's farm pin. The nearest grid point is about 12.1968 North, 104.0954 East, at 127 metres. Each block has 46 weather days, from day 0 to day 45. GDD uses base 10 degrees Celsius and no upper cap, the same method as our Midterm.
The bottom box shows our check against the brief. For block A01 we get survival 90%, height 31.01 cm, flowers 1.25 per plant, and target 36.8 fruits per plant. All four values match the brief exactly.
One honest limit: the weather is gridded reanalysis, not an on-farm sensor."

### Slide 4 — Steps 1–3 (0:50)
"Here is how we prepared the data. The raw sheet has 123 data rows. Ten of them have no block ID — they are spacer or partial rows — so we removed them. That leaves 113 rows with a block ID.
Next, a block is a candidate only when all 20 plant fruit counts exist. Exactly 67 blocks pass this check. No target was invented or imputed.
The clean table has 67 rows and 14 columns: nine features, one target, and four metadata columns.
The checks passed: 67 unique block IDs, zero missing values, 46 of 46 weather days per block, and zero planting-date mismatches.
The main decisions are on the right. Survival rate is alive divided by alive plus dead — about 20. Column F is not a valid planted count. We excluded the spacer rows and the `B11*` row. And block ID, zone and planting date are never used as predictors."

---

## Khann Udomvirak — Slides 5–6 (about 2:00)

### Slide 5 — Step 4: what the data look like (0:55)
"Step 4 is data exploration. The table has 67 rows, zero missing values and zero duplicate block IDs. All eight zones have 5 to 12 blocks.
The target, shown in orange, is wide: from 6.65 to 50.65 fruits per plant, with a mean of 20.61, a median of 18.70 and a standard deviation of 10.51. Its skew is mild, plus 0.64, with no IQR outliers.
The features are bounded and mostly symmetric. There are a few IQR flags: six for vigor, four for branches, and three for canopy. They are real field measurements, so we kept them.
The main point from this slide is simple: the target varies a lot, but the linear correlation of every single feature with the target is weak — all are below 0.27 in absolute value."

### Slide 6 — Step 4: redundancy and zone confounding (1:00)
"The heatmap shows two things.
First, the signal is weak. The strongest correlations with the target are survival at minus 0.26, mean humidity at minus 0.24, rainfall at minus 0.22, and GDD at plus 0.18. All of them are small at n equals 67.
Second, the features are strongly redundant. Rainfall and humidity correlate at 0.97, with VIF values of 23 and 29. GDD is also tied to humidity and rainfall. Among plant features, canopy and branches correlate at 0.88, and height correlates with both.
Third, zone matters. The mean target runs from 8.1 in zone 8 to 35.8 in zone 9. Weather is also strongly tied to zone: GDD correlates with zone at 0.80, rainfall at minus 0.86, and humidity at minus 0.88. So weather partly acts as a fingerprint of zone and planting date.
Our action: we kept the nine brief-mandated features for sets A, B and C. Ridge handles collinearity by regularisation; Random Forest tolerates it. We also ran one sensitivity check, `C_reduced`, dropping canopy and branches."

---

## Chea Sela — Slides 7–9 (about 3:00)

### Slide 7 — Step 5: design (0:55)
"For Step 5 we used two grouped validation schemes, with the same 67 rows and the same folds for A, B and C.
First, block-level 5-fold cross-validation. Folds are stratified by zone and shuffled with seed 42. Every block is held out once, and each fold keeps the zone mix. This tests a new block in a known zone.
Second, leave-one-zone-out. All blocks of one zone are held out together. This tests a new zone the model has never seen.
We compared three models. The mean baseline predicts the training-fold mean and uses no features. Ridge uses a standard scaler and Ridge; alpha is chosen from 0.1, 1, 10 and 100. Random Forest uses 300 trees; leaf size and max features are chosen by inner CV.
All fitting and tuning happens inside the training fold only. No test-fold target is used. We report MAE, RMSE and R-squared, with 95% bootstrap confidence intervals from 2,000 resamples."

### Slide 8 — Step 5: results (0:60)
"Here are the main results for block-level CV.
The mean baseline has MAE 8.79 and RMSE 10.56. Ridge is slightly worse than the baseline for every feature set. This fits the collinearity we saw in Step 4.
Random Forest does better. Plant only — set A — gives MAE 7.62. Weather only — set B — gives 6.80. Combined — set C — is best, with MAE 6.36, RMSE 8.49 and R-squared 0.34. The 95% confidence interval for MAE is 5.07 to 7.77.
So Random Forest with combined features cuts MAE by 2.43, or 28%, compared with the mean baseline.
But the orange box shows the limit. With leave-one-zone-out, the mean baseline, at MAE 9.69, beats every model. Random Forest set C has MAE 10.93 and R-squared minus 0.85. The model works for a new block in a known zone; it does not transfer to a new zone."

### Slide 9 — Step 6: actual vs predicted (0:55)
"This figure shows actual against predicted values for Random Forest set C. Every point is a held-out block prediction: no block helped fit or tune the model that predicted it.
On the left is block-level CV. The points follow the diagonal roughly, but with a lot of scatter. MAE is 6.36, RMSE 8.49, R-squared 0.34.
On the right is leave-one-zone-out. The predictions flatten around 15 to 20 fruits. The model cannot follow the high zone 9, at 35.8, or the low zones 8 and 10, around 8. That is why R-squared is negative.
A typical error of about 6 fruits per plant is about 31% of the mean. So we should use these predictions for broad ranking only, not for exact per-block forecasts."

---

## Cheang Youpheng — Slides 10–14 (about 3:30)

### Slide 10 — Does weather add value? (1:00)
"This is the key question of Step 6: does weather add value over plant data alone?
We compared set C with set A by paired bootstrap over blocks, 2,000 resamples. A negative number means combined features have lower error.
There is one yes. For Random Forest in a known zone, MAE falls by 1.26 fruits per plant, with a 95% interval from minus 2.27 to minus 0.22. Error is lower on 64% of blocks. But the RMSE gain, minus 1.21, has an interval that crosses zero, so it is uncertain.
There are two important no cases. Ridge gets worse when we add weather: plus 0.74 in MAE. And Random Forest also gets worse on a new zone: plus 0.57.
So our answer is: weather adds a modest gain for Random Forest only inside known zones. It does not make the model transportable.
One caution. Weather tracks zone and planting date, with correlations 0.80 to 0.88. The gain is partly the model identifying the zone or season. That is association, not causation."

### Slide 11 — Where errors sit (0:45)
"Errors are not equal across zones. For Random Forest set C in block CV, zone 4 has MAE 0.93, but zone 9 has 8.15 and zone 10 has 11.25. The baseline is even worse in zones 8, 9 and 10.
The right panel shows why. In leave-one-zone-out, zone 9 is predicted at 15.5 against an actual 35.8. Zone 10 is predicted at 33.3 against an actual 8.5. That single failure drives the negative R-squared.
The message: zone differences dominate the error. Weather helps separate zones in block CV, but it cannot extrapolate when a whole zone is held out."

### Slide 12 — What drives the model (0:45)
"The Random Forest ranks GDD, rainfall and humidity at the top, about 54% of total impurity importance together. Vigor, branches and flowers come next.
Two cautions. First, impurity importance splits credit across correlated features, so it is descriptive, not causal. Second, weather importance is inflated by the zone and date confounding we saw earlier.
We also ran the `C_reduced` sensitivity check, dropping canopy and branches. It gave MAE 5.98 and R-squared 0.39 in block CV. That is slightly better, but it is a post-hoc sensitivity check only — we did not use it to pick the main model.
Plant-only Random Forest still beats the baseline, 7.62 against 8.79."

### Slide 13 — Limits and recommendations (0:55)
"We want to be clear about uncertainty and limits.
Uncertainty: we have 67 blocks in 8 zones, 5 to 12 per zone. The MAE confidence interval is 5.07 to 7.77. One 5-fold split is noisy, and block CV and new-zone CV tell different stories. Typical error is about 6 fruits per plant, about 31% of the mean.
Limitations: the weather is gridded Open-Meteo data, not an on-farm sensor. Weather is tied to zone and date, so we report association, not cause. The target is young fruit count, not harvest yield. The model does not transport to a new zone or farm. And we still need the lecturer to confirm three choices: the survival denominator, the excluded rows, and the weather provider.
How to use it: for Stage 2, use `pred_recommended_rf_C` from `outputs/predictions.csv`, only for zones in training. Do not present 6.36 MAE as a guarantee for a new zone. Say: typical error is about 6 fruits per plant on held-out blocks in known zones."

### Slide 14 — Thank you (0:25)
"All code, data, the notebook and the outputs are in our GitHub repository. The notebook runs from top to bottom without errors, and the scripts rebuild everything.
To summarise in one line: in a known zone, Random Forest with plant and weather features predicts young fruit count with MAE 6.36 — but weather does not make the model work in a new zone.
Thank you. We are happy to take questions."

---

## Q&A quick answers (all members)

| Question | Short answer |
|---|---|
| Why does the baseline beat models in zone CV? | Zone mean target ranges 8.1–35.8; with a whole zone held out, models cannot extrapolate. |
| Is weather causing more fruits? | No. Weather tracks zone/date (|r| 0.80–0.88). We report association only. |
| Why keep collinear weather features? | The brief mandates the 9 core features. Ridge regularises; RF tolerates. `C_reduced` is a sensitivity check (MAE 5.98). |
| Why not use column F for survival? | F varies 0–20 and is not a planted count. N + O = 20 for all 67 blocks; A01 matches the brief at 90%. |
| Why only 67 blocks? | Only 67 blocks have all 20 young-fruit counts. No target was imputed. |
| Why is GDD base 10 with no cap? | Same method as the Midterm; 0–45 DAT = 46 days inclusive. |
| Can we predict harvest yield? | No. The target is young fruit count at 60 DAT. Stage 2 converts it to potential fruit-cohort weight. |
| What about the 10 spacer rows and `B11*`? | Excluded; confirm with the lecturer. |
| Why is the weather not from a farm sensor? | Only a reference pin was given; Open-Meteo gridded reanalysis is the available source. Confirm with the lecturer. |
| Why is the target range so wide? | Real block variation: zone means 8.1 (Z8) to 35.8 (Z9). |
