# Presenter Script — Chea Sela (Slides 7–9, about 3:00)

Deck: `../../DSS301_Stage1_Slides.pptx` · Full script: `../../PRESENTATION_SCRIPT.md`
These same notes are in the PowerPoint speaker notes.

## Slide 7 — Step 5: design (0:55)
"For Step 5 we used two grouped validation schemes, with the same 67 rows and the same folds for A, B and C.
First, block-level 5-fold cross-validation. Folds are stratified by zone and shuffled with seed 42. Every block is held out once, and each fold keeps the zone mix. This tests a new block in a known zone.
Second, leave-one-zone-out. All blocks of one zone are held out together. This tests a new zone the model has never seen.
We compared three models. The mean baseline predicts the training-fold mean and uses no features. Ridge uses a standard scaler and Ridge; alpha is chosen from 0.1, 1, 10 and 100. Random Forest uses 300 trees; leaf size and max features are chosen by inner CV.
All fitting and tuning happens inside the training fold only. No test-fold target is used. We report MAE, RMSE and R-squared, with 95% bootstrap confidence intervals from 2,000 resamples."

## Slide 8 — Step 5: results (0:60)
"Here are the main results for block-level CV.
The mean baseline has MAE 8.79 and RMSE 10.56. Ridge is slightly worse than the baseline for every feature set. This fits the collinearity we saw in Step 4.
Random Forest does better. Plant only — set A — gives MAE 7.62. Weather only — set B — gives 6.80. Combined — set C — is best, with MAE 6.36, RMSE 8.49 and R-squared 0.34. The 95% confidence interval for MAE is 5.07 to 7.77.
So Random Forest with combined features cuts MAE by 2.43, or 28%, compared with the mean baseline.
But the orange box shows the limit. With leave-one-zone-out, the mean baseline, at MAE 9.69, beats every model. Random Forest set C has MAE 10.93 and R-squared minus 0.85. The model works for a new block in a known zone; it does not transfer to a new zone."

## Slide 9 — Step 6: actual vs predicted (0:55)
"This figure shows actual against predicted values for Random Forest set C. Every point is a held-out block prediction: no block helped fit or tune the model that predicted it.
On the left is block-level CV. The points follow the diagonal roughly, but with a lot of scatter. MAE is 6.36, RMSE 8.49, R-squared 0.34.
On the right is leave-one-zone-out. The predictions flatten around 15 to 20 fruits. The model cannot follow the high zone 9, at 35.8, or the low zones 8 and 10, around 8. That is why R-squared is negative.
A typical error of about 6 fruits per plant is about 31% of the mean. So we should use these predictions for broad ranking only, not for exact per-block forecasts."

## Hand over
"Cheang Youpheng will now cover whether weather adds value, and our limits."

## Quick answers
- **Why does the baseline beat models in zone CV?** Zone mean target ranges 8.1–35.8; with a whole zone held out, models cannot extrapolate.
- **Is there leakage?** No. Scaler, alpha and RF settings are fitted by inner CV inside each training fold only. Metadata is never a predictor.
- **Why is RF C the best model?** Lowest MAE and RMSE and highest R² in block CV; no model beats baseline in zone CV.
