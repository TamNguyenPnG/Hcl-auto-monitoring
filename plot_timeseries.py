"""Plot Oct 1 - Nov 30 time series: pH, HCl PV vs SP, alpha, TOT / FIC40 status.

Run combine_data.py first (creates Historian_Wide_Oct_Nov.parquet).
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

DATA_FILE      = "Historian_Wide_Oct_Nov.parquet"
RESAMPLE       = "1min"            # 1 s is too dense to plot 2 months; use 1-min statistics
PH_RISK        = 2.9               # high-risk pH
START, END     = "2026-10-01", "2026-11-30 23:59:59"   # zoom here, e.g. "2026-11-22 11:00", "2026-11-22 15:00"
OUT_PNG        = "timeseries_Oct_Nov.png"

w = pd.read_parquet(DATA_FILE).loc[START:END]
w["Alpha"] = (w["HCl_SP"] / w["Feed04_SP"]).where(w["Feed04_SP"] > 0)

# 1-min mean for levels, 1-min max for HCl PV so short spikes stay visible
m = w.resample(RESAMPLE).mean()
m["HCl_PV_max"] = w["HCl_PV"].resample(RESAMPLE).max()
tot = m["TOT_Active"] > 0.5
fic_only = (m["FIC40_Running"] > 0.5) & ~tot       # HCl dosing while TOT is off

fig, ax = plt.subplots(5, 1, figsize=(16, 13), sharex=True,
                       gridspec_kw={"height_ratios": [3, 3, 1.5, 1.5, 1]})

# pH (only while TOT active - pH is not meaningful when the line is stopped)
ax[0].plot(m.index, m["pH"].where(tot), lw=0.6, label="pH (TOT active)")
ax[0].axhline(PH_RISK, c="r", ls="--", lw=1, label=f"risk {PH_RISK}")
ax[0].set_ylim(2.5, 3.5); ax[0].set_ylabel("pH"); ax[0].legend(loc="upper left")

# HCl flow: PV (1-min max) and SP
ax[1].plot(m.index, m["HCl_PV_max"], lw=0.5, c="tab:green", label="HCl PV (1-min max)")
ax[1].plot(m.index, m["HCl_SP"], lw=1, c="gold", label="HCl SP")
ax[1].set_ylabel("kg/h"); ax[1].legend(loc="upper left")

# Feed04 SP (formula reference)
ax[2].plot(m.index, m["Feed04_SP"], lw=0.8, c="tab:purple")
ax[2].set_ylabel("Feed04 SP")

# Alpha
ax[3].plot(m.index, m["Alpha"], lw=0.8, c="tab:red")
ax[3].set_ylabel("alpha\nSP/Feed04")

# Status bands
ax[4].fill_between(m.index, 0, 1, where=tot, color="green", alpha=0.5, step="post", label="TOT active")
ax[4].fill_between(m.index, 0, 1, where=fic_only, color="orange", alpha=0.8, step="post", label="FIC40 on, TOT off")
ax[4].set_yticks([]); ax[4].legend(loc="upper left", ncol=2)

# Shade TOT-off/FIC-on periods on the HCl panel too (where most spikes are)
ax[1].fill_between(m.index, 0, 1, where=fic_only, transform=ax[1].get_xaxis_transform(),
                   color="orange", alpha=0.2)

ax[-1].xaxis.set_major_locator(mdates.AutoDateLocator())
ax[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d-%b\n%H:%M"))
fig.suptitle(f"HCl dosing & pH  {START} -> {END}  (plant local time, {RESAMPLE} resolution)")
plt.tight_layout()
plt.savefig(OUT_PNG, dpi=110)
plt.show()

# Daily summary to go with the plot
daily = pd.DataFrame({
    "TOT_h": w["TOT_Active"].eq(1).resample("D").sum() / 3600,
    "FIC_on_TOT_off_h": (w["FIC40_Running"].eq(1) & w["TOT_Active"].eq(0)).resample("D").sum() / 3600,
    "pH_mean_TOT": w["pH"].where(w["TOT_Active"].eq(1)).resample("D").mean(),
    "pct_pH_above_risk": w["pH"].where(w["TOT_Active"].eq(1)).gt(PH_RISK)
                          .where(w["TOT_Active"].eq(1)).resample("D").mean() * 100,
    "HCl_PV_max": w["HCl_PV"].resample("D").max(),
    "alpha_mean": w["Alpha"].where(w["TOT_Active"].eq(1)).resample("D").mean(),
})
print(daily.round(3).to_string())
