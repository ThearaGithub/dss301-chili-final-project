# Presenter Script — Cheang Youpheng (Slides 10–14, about 3:30)

Deck: `../../DSS301_Stage1_Slides.pptx` · Full script: `../../PRESENTATION_SCRIPT.md`
These same notes are in the PowerPoint speaker notes.

## Slide 10 — Does weather add value? (1:00)
"This is the key question of Step 6: does weather add value over plant data alone?
We compared set C with set A by paired bootstrap over blocks, 2,000 resamples. A negative number means combined features have lower error.
There is one yes. For Random Forest in a known zone, MAE falls by 1.26 fruits per plant, with a 95% interval from minus 2.27 to minus 0.22. Error is lower on 64% of blocks. But the RMSE gain, minus 1.21, has an interval that crosses zero, so it is uncertain.
There are two important no cases. Ridge gets worse when we add weather: plus 0.74 in MAE. And Random Forest also gets worse on a new zone: plus 0.57.
So our answer is: weather adds a modest gain for Random Forest only inside known zones. It does not make the model transportable.
One caution. Weather tracks zone and planting date, with correlations 0.80 to 0.88. The gain is partly the model identifying the zone or season. That is association, not causation."

## Slide 11 — Where errors sit (0:45)
"Errors are not equal across zones. For Random Forest set C in block CV, zone 4 has MAE 0.93, but zone 9 has 8.15 and zone 10 has 11.25. The baseline is even worse in zones 8, 9 and 10.
The right panel shows why. In leave-one-zone-out, zone 9 is predicted at 15.5 against an actual 35.8. Zone 10 is predicted at 33.3 against an actual 8.5. That single failure drives the negative R-squared.
The message: zone differences dominate the error. Weather helps separate zones in block CV, but it cannot extrapolate when a whole zone is held out."

## Slide 12 — What drives the model (0:45)
"The Random Forest ranks GDD, rainfall and humidity at the top, about 54% of total impurity importance together. Vigor, branches and flowers come next.
Two cautions. First, impurity importance splits credit across correlated features, so it is descriptive, not causal. Second, weather importance is inflated by the zone and date confounding we saw earlier.
We also ran the `C_reduced` sensitivity check, dropping canopy and branches. It gave MAE 5.98 and R-squared 0.39 in block CV. That is slightly better, but it is a post-hoc sensitivity check only — we did not use it to pick the main model.
Plant-only Random Forest still beats the baseline, 7.62 against 8.79."

## Slide 13 — Limits and recommendations (0:55)
"We want to be clear about uncertainty and limits.
Uncertainty: we have 67 blocks in 8 zones, 5 to 12 per zone. The MAE confidence interval is 5.07 to 7.77. One 5-fold split is noisy, and block CV and new-zone CV tell different stories. Typical error is about 6 fruits per plant, about 31% of the mean.
Limitations: the weather is gridded Open-Meteo data, not an on-farm sensor. Weather is tied to zone and date, so we report association, not cause. The target is young fruit count, not harvest yield. The model does not transport to a new zone or farm. And we still need the lecturer to confirm three choices: the survival denominator, the excluded rows, and the weather provider.
How to use it: for Stage 2, use `pred_recommended_rf_C` from `outputs/predictions.csv`, only for zones in training. Do not present 6.36 MAE as a guarantee for a new zone. Say: typical error is about 6 fruits per plant on held-out blocks in known zones."

## Slide 14 — Thank you (0:25)
"All code, data, the notebook and the outputs are in our GitHub repository. The notebook runs from top to bottom without errors, and the scripts rebuild everything.
To summarise in one line: in a known zone, Random Forest with plant and weather features predicts young fruit count with MAE 6.36 — but weather does not make the model work in a new zone.
Thank you. We are happy to take questions."

## Quick answers
- **Is weather causing more fruits?** No. Weather tracks zone/date (|r| 0.80–0.88). We report association only.
- **Can we predict harvest yield?** No. The target is young fruit count at 60 DAT. Stage 2 converts it to potential fruit-cohort weight.
- **Why is the weather not from a farm sensor?** Only a reference pin was given; Open-Meteo gridded reanalysis is the available source. Confirm with the lecturer.
- **What should we use for Stage 2?** `pred_recommended_rf_C` in `outputs/predictions.csv`, for known zones only; typical error ≈ ±6 fruits/plant.
