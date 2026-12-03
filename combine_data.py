"""Build the combined Oct 1 - Nov 30 wide 1-second table.

Inputs (committed to git, 1-second wide tables, plant local time):
  Historian_Wide_Oct01_Nov14.parquet  - Oct 1 - Nov 14 (Nov 14 missing in the export -> NaN)
  Historian_Wide_Nov15_Nov30.parquet  - Nov 15 - Nov 30
Optional: if the raw long-format export Historian_Raw_Data_10_01_11_14.csv is present and the
Oct parquet is missing, the Oct parquet is rebuilt from it.
Output (local, git-ignored): Historian_Wide_Oct_Nov.parquet
"""
from pathlib import Path
import pandas as pd

OCT_RAW  = Path("Historian_Raw_Data_10_01_11_14.csv")
OCT_WIDE = Path("Historian_Wide_Oct01_Nov14.parquet")
NOV_WIDE = Path("Historian_Wide_Nov15_Nov30.parquet")
OUT_FILE = Path("Historian_Wide_Oct_Nov.parquet")

TAG_MAP = {
    "C1_pH_pH01_CM444.Out_PV":                "pH",
    "FIC40_PID.PV":                           "HCl_PV",
    "FIC40_PID.SP":                           "HCl_SP",
    "C1_FormulaContainer.Current.Feed_04.SP": "Feed04_SP",
    "FIC40.Sts_Running":                      "FIC40_Running",
    "CLP01_TOT_Active.Sts_Running":           "TOT_Active",
}


def pivot_raw(raw_file: Path) -> pd.DataFrame:
    # Long format (DateTime, TagName, Value) -> one row per second, one column per tag
    raw = pd.read_csv(raw_file, dtype={"TagName": "category", "Value": "float64"}, engine="pyarrow")
    raw["DateTime"] = pd.to_datetime(raw["DateTime"])
    dup = raw.duplicated(["DateTime", "TagName"])
    print(f"{raw_file}: {len(raw):,} rows, duplicates dropped: {dup.sum():,}")
    w = (raw[~dup].pivot(index="DateTime", columns="TagName", values="Value")
                  .rename(columns=TAG_MAP)[list(TAG_MAP.values())].sort_index())
    w.columns.name = None
    return w


if not OCT_WIDE.exists():
    w = pivot_raw(OCT_RAW).loc[:"2026-11-14 23:59:59"]
    w = w.reindex(pd.date_range(w.index.min(), "2026-11-14 23:59:59", freq="1s"))
    w.index.name = "DateTime"
    w.to_parquet(OCT_WIDE)

parts = [pd.read_parquet(f) for f in (OCT_WIDE, NOV_WIDE)]
for f, p in zip((OCT_WIDE, NOV_WIDE), parts):
    print(f"{f}: {len(p):,} rows  {p.index.min()} -> {p.index.max()}")
w = pd.concat(parts).sort_index()
w = w[~w.index.duplicated(keep="last")]

# Check: full 1-second grid and gaps > 10 min
full = pd.date_range(w.index.min(), w.index.max(), freq="1s")
print(f"Missing seconds vs full grid: {len(full) - len(w):,}")
w = w.reindex(full); w.index.name = "DateTime"
miss = w.isna().all(axis=1)
gid = (miss != miss.shift()).cumsum()[miss]
sizes = gid.value_counts()
print("Gaps > 10 min:")
for g in sizes[sizes > 600].index:
    print(f"  {gid[gid == g].index.min()}  {sizes[g] / 3600:.2f} h")

w.to_parquet(OUT_FILE)
print(f"Saved {len(w):,} rows -> {OUT_FILE}")
