# HCl auto-monitoring – Adaptive HCl Dosing & pH Control

Data-science MVP to predict pH, track the HCl dosing coefficient (alpha = FIC40_PID.SP / Feed_04.SP),
detect abnormal HCl flow and, later, recommend HCl setpoints (operator-advisory only).

| File | Purpose |
|---|---|
| `DataProcess.ipynb` | Step 1 – pivot Historian export, alignment/gap checks, TOT filter, alpha → `Historian_Wide.parquet`, `HCl_pH_Model_Data.csv` |
| `EDA.ipynb` | Step 2 – EDA: alpha history, per-run pH behaviour, step changes, HCl spikes, HCl→pH lag |
| `copilot-instructions.md` | Working rules for Copilot on this use case |
| `tools/strip_nb_outputs.py` | Git filter that strips notebook outputs on commit |

Raw Historian export (`Historian_Raw_Data.csv`, from `Runtime.dbo.AnalogHistory`) and derived data are not committed.

After cloning, enable the output filter once:
```
git config filter.stripoutput.clean "python tools/strip_nb_outputs.py"
git config filter.stripoutput.smudge cat
```
