# Presenter Script — Khann Udomvirak (Slides 5–6, about 2:00)

Deck: `../../DSS301_Stage1_Slides.pptx` · Full script: `../../PRESENTATION_SCRIPT.md`
These same notes are in the PowerPoint speaker notes.

## Slide 5 — Step 4: what the data look like (0:55)
"Step 4 is data exploration. The table has 67 rows, zero missing values and zero duplicate block IDs. All eight zones have 5 to 12 blocks.
The target, shown in orange, is wide: from 6.65 to 50.65 fruits per plant, with a mean of 20.61, a median of 18.70 and a standard deviation of 10.51. Its skew is mild, plus 0.64, with no IQR outliers.
The features are bounded and mostly symmetric. There are a few IQR flags: six for vigor, four for branches, and three for canopy. They are real field measurements, so we kept them.
The main point from this slide is simple: the target varies a lot, but the linear correlation of every single feature with the target is weak — all are below 0.27 in absolute value."

## Slide 6 — Step 4: redundancy and zone confounding (1:00)
"The heatmap shows two things.
First, the signal is weak. The strongest correlations with the target are survival at minus 0.26, mean humidity at minus 0.24, rainfall at minus 0.22, and GDD at plus 0.18. All of them are small at n equals 67.
Second, the features are strongly redundant. Rainfall and humidity correlate at 0.97, with VIF values of 23 and 29. GDD is also tied to humidity and rainfall. Among plant features, canopy and branches correlate at 0.88, and height correlates with both.
Third, zone matters. The mean target runs from 8.1 in zone 8 to 35.8 in zone 9. Weather is also strongly tied to zone: GDD correlates with zone at 0.80, rainfall at minus 0.86, and humidity at minus 0.88. So weather partly acts as a fingerprint of zone and planting date.
Our action: we kept the nine brief-mandated features for sets A, B and C. Ridge handles collinearity by regularisation; Random Forest tolerates it. We also ran one sensitivity check, `C_reduced`, dropping canopy and branches."

## Hand over
"Chea Sela will now explain how we trained and tested the models."

## Quick answers
- **Why keep collinear weather features?** The brief mandates the 9 core features. Ridge regularises; RF tolerates. `C_reduced` is a sensitivity check only (MAE 5.98).
- **Why is the target range so wide?** Real block variation: zone means 8.1 (Z8) to 35.8 (Z9).
- **Are the outlier flags removed?** No. They are real field records and are kept.
