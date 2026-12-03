# Data guide – HCl dosing & pH (Oct 1 – Nov 30, 2026)

Source: SQL Server Historian `Runtime.dbo.AnalogHistory`, cyclic retrieval, 1 s resolution.
Time zone: **plant local time (Asia/Ho_Chi_Minh, UTC+7)**.

## Files

| File | Resolution | Rows | Size | Use with |
|---|---|---|---|---|
| `Historian_Wide_Oct01_Nov14.parquet` | 1 s | 3,888,000 | 28 MB | Python (modelling, anomaly detection) |
| `Historian_Wide_Nov15_Nov30.parquet` | 1 s | 1,382,400 | 11 MB | Python |

Combined 1 s table (`Historian_Wide_Oct_Nov.parquet`, 5,270,400 rows) is **not** in git – build it with `python combine_data.py`.

## Columns

**1 s parquet** (index `DateTime`)

| Column | Historian tag | Unit / values |
|---|---|---|
| `pH` | `C1_pH_pH01_CM444.Out_PV` | pH |
| `HCl_PV` | `FIC40_PID.PV` | kg/h, actual HCl flow |
| `HCl_SP` | `FIC40_PID.SP` | kg/h, HCl setpoint |
| `Feed04_SP` | `C1_FormulaContainer.Current.Feed_04.SP` | formula reference SP |
| `FIC40_Running` | `FIC40.Sts_Running` | 0 / 1 |
| `TOT_Active` | `CLP01_TOT_Active.Sts_Running` | 0 / 1 |

Derived: `alpha = HCl_SP / Feed04_SP` (≈ 0.55), `residual = |HCl_PV − HCl_SP|`.

## How to load

### Python
```bash
git pull
pip install pandas pyarrow matplotlib
python combine_data.py        # -> Historian_Wide_Oct_Nov.parquet
python plot_timeseries.py     # -> timeseries_Oct_Nov.png + daily summary
```
```python
import pandas as pd

# Full 2 months, 1 s
df = pd.read_parquet("Historian_Wide_Oct_Nov.parquet")

# Or one period only
oct_df = pd.read_parquet("Historian_Wide_Oct01_Nov14.parquet")
nov_df = pd.read_parquet("Historian_Wide_Nov15_Nov30.parquet")

# Production only (TOT active) and dosing-active (FIC40 running)
prod  = df[df["TOT_Active"] == 1]
dose  = df[df["FIC40_Running"] == 1]

# Zoom on a window
df.loc["2026-11-22 11:00":"2026-11-22 15:00"]
```

> Do **not** export the 1 s data to Excel/CSV via Excel: Excel stops at 1,048,576 rows and drops seconds.

## Known data issues – filter before modelling

| Period | Issue | Action |
|---|---|---|
| Oct 15 – Oct 21 | pH flat at **3.750** (sensor stuck / saturated) | exclude pH |
| Oct 22 – Nov 4 | pH reads **0.000** (sensor down) | exclude pH |
| Nov 14 (whole day) | missing in export | NaN rows |
| Nov 24 11:43 (13 min) | missing | NaN rows |
| Nov 25 – Nov 28 | pH step up to 3.2–3.3, drop on Nov 28 | check probe calibration |
| TOT = 0 & FIC40 = 1 | HCl PV spikes up to 51 kg/h (operator manual dosing, pre-start) | classify as intervention / pre-start, not production |
| `pH` when TOT = 0 | not meaningful (−28 … 14 seen) | use pH only when TOT = 1 |

```python
# Example: valid pH for modelling
ph_ok = (df["TOT_Active"] == 1) & df["pH"].between(2.0, 3.7) & (df["pH"] != 3.75)
```
