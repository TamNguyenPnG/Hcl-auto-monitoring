# HCl auto-monitoring – Adaptive HCl Dosing & pH Control

Data-science MVP to predict pH, track the HCl dosing coefficient (alpha = FIC40_PID.SP / Feed_04.SP),
detect abnormal HCl flow and, later, recommend HCl setpoints (operator-advisory only).

| File | Purpose |
|---|---|
| `Historian_Wide_Oct01_Nov14.parquet` | 1 s wide Historian data, Oct 1 – Nov 14 (Nov 14 missing in export) |
| `Historian_Wide_Nov15_Nov30.parquet` | 1 s wide Historian data, Nov 15 – Nov 30 |
| `combine_data.py` | Joins the two parquet files → `Historian_Wide_Oct_Nov.parquet` (local) |
| `plot_timeseries.py` | Oct–Nov time-series plot (pH, HCl PV/SP, Feed04 SP, alpha, TOT/FIC40 status) + daily summary |
| `DataProcess.ipynb` | Step 1 – pivot, alignment/gap checks, TOT filter, alpha |
| `EDA.ipynb` | Step 2 – EDA: alpha history, per-run pH behaviour, HCl spikes, HCl→pH lag |
| `ph_sp_alpha_model.py` | pH ↔ HCl SP correction model and alpha recommendation (advisory) |
| `copilot-instructions.md` | Working rules for Copilot on this use case |
| `tools/strip_nb_outputs.py` | Git filter that strips notebook outputs on commit |

Parquet columns: `pH, HCl_PV, HCl_SP, Feed04_SP, FIC40_Running, TOT_Active` (index `DateTime`, plant local time).
Known data issues: pH sensor stuck at 3.75 (Oct 15–21) and 0.00 (Oct 22 – Nov 4); Nov 14 missing.

See **DATA_GUIDE.md** for columns, loading code and known data issues.

Quick start: `python combine_data.py` then `python plot_timeseries.py`.

Raw Historian export (`Historian_Raw_Data.csv`, from `Runtime.dbo.AnalogHistory`) and derived data are not committed.

After cloning, enable the output filter once:
```
git config filter.stripoutput.clean "python tools/strip_nb_outputs.py"
git config filter.stripoutput.smudge cat
```


