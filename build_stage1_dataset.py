"""Build the Stage 1 block-level dataset (Steps 1-3).

Reads the raw QA/QC workbook and the Open-Meteo daily weather file, then writes:
  - stage1_blocks_clean.csv   (67 blocks, 9 features + target + metadata)
  - outputs/quality_summary.csv

No external Excel library is used; the .xlsx is read from its XML parts so the
script runs on the plain Python environment.
"""
from __future__ import annotations

import html
import re
import zipfile
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
RAW_XLSX = BASE / "data_raw" / "QA_QC-Management_raw.xlsx"
WEATHER_CSV = BASE / "data_raw" / "weather_daily_openmeteo_2026.csv"
OUT_CSV = BASE / "stage1_blocks_clean.csv"
OUT_QC = BASE / "outputs" / "quality_summary.csv"

# ---------------------------------------------------------------- helpers
def colnum(c: str) -> int:
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n


def colname(n: int) -> str:
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s


def read_sheet1(path: Path) -> dict[str, str]:
    """Return {'A7': 'A01', ...} for the first worksheet, shared strings resolved."""
    z = zipfile.ZipFile(path)
    shared = [
        html.unescape(re.sub(r"<[^>]+>", "", si))
        for si in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf8"), re.S)
    ]
    x = z.read("xl/worksheets/sheet1.xml").decode("utf8")
    cells: dict[str, str] = {}
    for m in re.finditer(r"<c\s+([^>]*?)(?:/>|>(.*?)</c>)", x, re.S):
        attrs, body = m.group(1), m.group(2) or ""
        ref = re.search(r'\br="([A-Z]+\d+)"', attrs)
        if not ref:
            continue
        t = re.search(r'\bt="(\w+)"', attrs)
        v = re.search(r"<v>(.*?)</v>", body, re.S)
        if v is None:
            inline = re.search(r"<t[^>]*>(.*?)</t>", body, re.S)
            val = html.unescape(inline.group(1)) if inline else ""
        elif t and t.group(1) == "s":
            val = shared[int(v.group(1))]
        else:
            val = html.unescape(v.group(1))
        cells[ref.group(1)] = val
    return cells


def read_sheet1_merges(path: Path) -> list[tuple[str, int, str, int]]:
    z = zipfile.ZipFile(path)
    x = z.read("xl/worksheets/sheet1.xml").decode("utf8")
    return [
        (c1, int(r1), c2, int(r2))
        for c1, r1, c2, r2 in re.findall(r'<mergeCell ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', x)
    ]


def to_float(s: str):
    s = str(s).strip()
    if s in ("", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def number_mean(cells, row: int, cols: list[str]):
    vals = [to_float(cells.get(f"{c}{row}", "")) for c in cols]
    vals = [v for v in vals if v is not None]
    return (sum(vals) / len(vals)) if vals else None


def range_cols(a: str, b: str) -> list[str]:
    return [colname(n) for n in range(colnum(a), colnum(b) + 1)]


# ---------------------------------------------------------------- raw table
cells = read_sheet1(RAW_XLSX)
merges = read_sheet1_merges(RAW_XLSX)

# Zone is stored in a merged cell (column B) over each group of block rows.
zone_by_row: dict[int, str] = {}
for c1, r1, c2, r2 in merges:
    if c1 == "B" and c2 == "B" and r1 >= 7:
        zval = str(cells.get(f"B{r1}", "")).strip()
        for r in range(r1, r2 + 1):
            zone_by_row[r] = zval

# Plant-level column ranges (20 plants/block), verified against the brief's A01 example.
COLS = {
    "vigor": range_cols("T", "AM"),
    "height": range_cols("AO", "BH"),
    "canopy": range_cols("BK", "CE"),
    "branches": range_cols("CF", "CZ"),
    "flowers": range_cols("DV", "EO"),
    "fruits": range_cols("ET", "FM"),
}

records = []
for r in range(7, 130):
    block_id = str(cells.get(f"C{r}", "")).strip()
    if not block_id:
        continue  # spacer / partial row with no block ID

    serial = to_float(cells.get(f"D{r}", ""))
    planting_date = pd.Timestamp("1899-12-30") + pd.Timedelta(days=serial) if serial else pd.NaT

    alive = to_float(cells.get(f"N{r}", ""))
    dead = to_float(cells.get(f"O{r}", ""))
    denom = (alive + dead) if (alive is not None and dead is not None) else None
    survival = round(100.0 * alive / denom, 2) if (denom and alive is not None) else None

    fruit_vals = [to_float(cells.get(f"{c}{r}", "")) for c in COLS["fruits"]]
    n_fruit = sum(v is not None for v in fruit_vals)

    records.append(
        {
            "raw_sheet_row": r,
            "block_id": block_id,
            "zone": zone_by_row.get(r, ""),
            "planting_date": planting_date,
            "survival_rate_pct_7dat": survival,
            "vigor_mean_30dat": number_mean(cells, r, COLS["vigor"]),
            "height_mean_cm_30dat": number_mean(cells, r, COLS["height"]),
            "canopy_mean_cm_30dat": number_mean(cells, r, COLS["canopy"]),
            "branches_mean_30dat": number_mean(cells, r, COLS["branches"]),
            "flowers_mean_per_plant_45dat": number_mean(cells, r, COLS["flowers"]),
            "n_fruit_plants": n_fruit,
            # Target = mean of 20 sampled plants; a block is a candidate only with all 20.
            "young_fruits_mean_per_plant_60dat": (sum(fruit_vals) / 20.0)
            if n_fruit == 20
            else None,
        }
    )

raw = pd.DataFrame(records)

# ---------------------------------------------------------------- targets
targets = raw[raw["young_fruits_mean_per_plant_60dat"].notna()].copy()
dropped = raw[raw["young_fruits_mean_per_plant_60dat"].isna()].copy()

# ---------------------------------------------------------------- weather features (0-45 DAT)
wx = pd.read_csv(WEATHER_CSV, parse_dates=["date"])
wx["gdd_day"] = ((wx["tmax_c"] + wx["tmin_c"]) / 2.0 - 10.0).clip(lower=0.0)

rows = []
for _, rec in targets.iterrows():
    start = rec["planting_date"]
    end = start + pd.Timedelta(days=45)
    w = wx[(wx["date"] >= start) & (wx["date"] <= end)]
    if len(w) != 46:
        raise ValueError(f"{rec['block_id']}: expected 46 weather days, got {len(w)}")
    rows.append(
        {
            "cum_gdd_0_45dat": round(w["gdd_day"].sum(), 2),
            "total_rainfall_mm_0_45dat": round(w["rain_mm"].sum(), 2),
            "mean_rh_pct_0_45dat": round(w["rh_mean_pct"].mean(), 2),
        }
    )

targets = targets.reset_index(drop=True)
wx_feats = pd.DataFrame(rows)
clean = pd.concat([targets, wx_feats], axis=1)

cols = [
    "block_id",
    "zone",
    "planting_date",
    "raw_sheet_row",
    "survival_rate_pct_7dat",
    "vigor_mean_30dat",
    "height_mean_cm_30dat",
    "canopy_mean_cm_30dat",
    "branches_mean_30dat",
    "flowers_mean_per_plant_45dat",
    "cum_gdd_0_45dat",
    "total_rainfall_mm_0_45dat",
    "mean_rh_pct_0_45dat",
    "young_fruits_mean_per_plant_60dat",
]
clean = clean[cols]
clean["planting_date"] = clean["planting_date"].dt.strftime("%Y-%m-%d")
clean["zone"] = clean["zone"].astype(str).str.replace(r"\.0$", "", regex=True).astype(int)
clean = clean.sort_values(["zone", "block_id"]).reset_index(drop=True)

# round feature means to 3 decimals for a tidy file
for c in [
    "vigor_mean_30dat",
    "height_mean_cm_30dat",
    "canopy_mean_cm_30dat",
    "branches_mean_30dat",
    "flowers_mean_per_plant_45dat",
    "young_fruits_mean_per_plant_60dat",
    "cum_gdd_0_45dat",
]:
    clean[c] = clean[c].round(3)

clean.to_csv(OUT_CSV, index=False)

# ---------------------------------------------------------------- QC summary
qc = pd.DataFrame(
    [
        ("raw block rows with an ID (rows 7-129)", len(raw)),
        ("rows without block ID (spacers/partial)", 123 - len(raw)),
        ("candidate targets (20/20 fruit plants)", len(targets)),
        ("rows with incomplete fruit counts", len(dropped)),
        ("cleaned rows", len(clean)),
        ("unique block IDs", clean["block_id"].nunique()),
        ("missing values in final table", int(clean.isna().sum().sum())),
        ("duplicate block IDs", int(clean["block_id"].duplicated().sum())),
        ("blocks missing zone", int((clean["zone"] == "").sum())),
        ("weather days per block (0-45 DAT)", 46),
        ("weather file days", len(wx)),
    ],
    columns=["check", "value"],
)
OUT_QC.parent.mkdir(exist_ok=True)
qc.to_csv(OUT_QC, index=False)

print(qc.to_string(index=False))
print("\nDate range:", clean["planting_date"].min(), "to", clean["planting_date"].max())
print("Zones:", sorted(clean["zone"].unique()))
print("\nTarget summary:")
print(clean["young_fruits_mean_per_plant_60dat"].describe().round(2).to_string())
print("\nFeature summary:")
print(
    clean[
        [
            "survival_rate_pct_7dat",
            "vigor_mean_30dat",
            "height_mean_cm_30dat",
            "canopy_mean_cm_30dat",
            "branches_mean_30dat",
            "flowers_mean_per_plant_45dat",
            "cum_gdd_0_45dat",
            "total_rainfall_mm_0_45dat",
            "mean_rh_pct_0_45dat",
        ]
    ]
    .describe()
    .T.round(2)
    .to_string()
)
print("\nA01 check (brief: survival 90, height 31.01, flowers 1.25, target 36.8):")
print(clean[clean["block_id"] == "A01"].T.to_string())
