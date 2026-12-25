# Presenter Script — Khon Sotheara (Slides 1–4, about 3:00)

Deck: `../../DSS301_Stage1_Slides.pptx` · Full script: `../../PRESENTATION_SCRIPT.md`
These same notes are in the PowerPoint speaker notes.

## Slide 1 — Title (0:30)
"Good morning everyone. We are Group 5. Our Stage 1 project predicts the mean number of young chili fruits per plant at 60 days after transplanting. We use only plant and weather data that is known by 45 days. So this is a 15-day-ahead prediction, at block level. The farm is Red Sky 86 F1 chili in Pursat Province, at the lecturer's reference pin shown on the map."

## Slide 2 — The task (0:50)
"The task has one clear goal. Use nine early features to predict the mean young fruits per plant at 60 DAT.
On the left are the inputs: survival at 7 DAT; vigor, height, canopy and branches at 30 DAT; flowers at 45 DAT; and three weather features for 0 to 45 DAT — GDD, rainfall and mean relative humidity.
In the middle is the target: the mean young fruits per plant from 20 sampled plants at 60 DAT. We have 67 eligible blocks. The target ranges from 6.65 to 50.65, with a mean of 20.61.
On the right is an important rule. Block ID, zone and planting date are metadata only. They are never predictors. Also, Stage 1 predicts young fruit count, not final harvest yield. Stage 2 will convert it to fruit weight."

## Slide 3 — Data and site (0:50)
"We used one real farm. The plant data comes from the Red Sky 86 QA/QC workbook, sheet D1. It contains 67 candidate blocks in zones 3 to 10, planted between 4 July and 17 October 2026. We did not use the synthetic 72-block data.
The weather comes from the Open-Meteo historical weather API, at the lecturer's farm pin. The nearest grid point is about 12.1968 North, 104.0954 East, at 127 metres. Each block has 46 weather days, from day 0 to day 45. GDD uses base 10 degrees Celsius and no upper cap, the same method as our Midterm.
The bottom box shows our check against the brief. For block A01 we get survival 90%, height 31.01 cm, flowers 1.25 per plant, and target 36.8 fruits per plant. All four values match the brief exactly.
One honest limit: the weather is gridded reanalysis, not an on-farm sensor."

## Slide 4 — Steps 1–3 (0:50)
"Here is how we prepared the data. The raw sheet has 123 data rows. Ten of them have no block ID — they are spacer or partial rows — so we removed them. That leaves 113 rows with a block ID.
Next, a block is a candidate only when all 20 plant fruit counts exist. Exactly 67 blocks pass this check. No target was invented or imputed.
The clean table has 67 rows and 14 columns: nine features, one target, and four metadata columns.
The checks passed: 67 unique block IDs, zero missing values, 46 of 46 weather days per block, and zero planting-date mismatches.
The main decisions are on the right. Survival rate is alive divided by alive plus dead — about 20. Column F is not a valid planted count. We excluded the spacer rows and the `B11*` row. And block ID, zone and planting date are never used as predictors."

## Hand over
"Now Khann Udomvirak will show what the data look like."

## Quick answers
- **Why column F is not used:** F varies 0–20 and is not a planted count. N + O = 20 for all 67 blocks; A01 matches the brief at 90%.
- **Why only 67 blocks:** only 67 blocks have all 20 young-fruit counts. No target was imputed.
- **Spacer rows / `B11*`:** excluded; to confirm with the lecturer.
- **GDD method:** base 10 °C, no upper cap; 0–45 DAT = 46 days inclusive; same as the Midterm.
