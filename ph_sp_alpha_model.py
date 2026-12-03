"""
pH <-> HCl SP correction model and alpha recommendation (operator-advisory only).

Model (strong acid, first principles, with a buffering gain k):
    pH_after = pH_before - k * log10(SP_new / SP_old)
    => SP_new = SP_old * 10 ** ((pH_forecast - pH_target) / k)
    alpha     = HCl_SP / Feed04_SP          (Feed04_SP = formula reference)

k = 1  -> no buffering (pH moves the full log amount)
k < 1  -> buffered (bigger SP change needed). k is re-estimated from SP step tests when available.
"""
import numpy as np
import pandas as pd

# ---------- Parameters ----------
DATA_FILE     = "HCl_pH_Model_Data.csv"   # TOT active only (1 s), from DataProcess.ipynb
PH_TARGET     = 2.80     # aim point (risk limit is 2.9)
PH_RISK       = 2.90     # pH above this = high risk
DEADBAND      = 0.03     # no action if |forecast - target| <= DEADBAND
K_PRIOR       = 1.0      # pH gain prior (1 = unbuffered strong acid) - replace with step-test estimate
FORECAST_MIN  = 30       # forecast pH this many minutes ahead
TREND_MIN     = 15       # use last 15 min to estimate pH trend
MAX_STEP_PCT  = 5.0      # max SP change per recommendation (%)
ALPHA_MIN, ALPHA_MAX = 0.50, 0.70   # hard limits for alpha (to be agreed with process/safety)
WAIT_MIN      = 30       # minimum time between recommendations (process dead time + settling)
STEP_MIN_PCT  = 1.0      # SP change >= this is treated as a step for estimating k
TAU_MIN       = 10       # minutes after a step to read the pH response


# ---------- 1. Alpha ----------
def alpha(hcl_sp, feed_sp):
    return np.where((feed_sp > 0) & np.isfinite(feed_sp), hcl_sp / feed_sp, np.nan)


# ---------- 2. Estimate k from SP steps (if any) ----------
def estimate_k(m: pd.DataFrame) -> tuple[float, int]:
    """m: 1-min data with pH, HCl_SP, TOT_Run_ID. Returns (k, number_of_steps)."""
    rows = []
    for _, r in m.groupby("TOT_Run_ID"):
        sp = r["HCl_SP"]
        steps = sp.pct_change().abs() * 100 >= STEP_MIN_PCT
        for t in sp.index[steps]:
            before = r.loc[:t - pd.Timedelta(minutes=1), "pH"].tail(5).mean()
            after = r.loc[t + pd.Timedelta(minutes=TAU_MIN):, "pH"].head(5).mean()
            sp0 = sp.loc[:t - pd.Timedelta(minutes=1)].iloc[-1] if (sp.index < t).any() else np.nan
            if np.isfinite([before, after, sp0]).all():
                rows.append({"dlogSP": np.log10(sp.loc[t] / sp0), "dpH": after - before})
    s = pd.DataFrame(rows)
    if len(s) < 3:
        return K_PRIOR, len(s)
    k = -(s["dlogSP"] @ s["dpH"]) / (s["dlogSP"] @ s["dlogSP"])   # least squares through origin
    return float(np.clip(k, 0.05, 2.0)), len(s)


# ---------- 3. pH forecast (simple trend, per run) ----------
def forecast_ph(r: pd.DataFrame, t) -> float:
    w = r.loc[t - pd.Timedelta(minutes=TREND_MIN):t, "pH"].dropna()
    if len(w) < 5:
        return np.nan
    x = (w.index - w.index[-1]).total_seconds() / 60
    slope, icpt = np.polyfit(x, w.values, 1)
    return icpt + slope * FORECAST_MIN


# ---------- 4. Recommendation ----------
def recommend(ph_fc, sp_now, feed_sp, k):
    """Return recommended HCl SP, alpha and reason."""
    if not np.isfinite(ph_fc):
        return sp_now, sp_now / feed_sp, "no forecast"
    err = ph_fc - PH_TARGET
    if abs(err) <= DEADBAND:
        return sp_now, sp_now / feed_sp, "in deadband"
    ratio = 10 ** (err / k)                                     # full correction
    ratio = np.clip(ratio, 1 - MAX_STEP_PCT / 100, 1 + MAX_STEP_PCT / 100)   # rate limit
    sp_new = np.clip(sp_now * ratio, ALPHA_MIN * feed_sp, ALPHA_MAX * feed_sp)  # alpha limits
    reason = "raise SP (pH high)" if sp_new > sp_now else "lower SP (pH low)"
    if sp_new in (ALPHA_MIN * feed_sp, ALPHA_MAX * feed_sp):
        reason += " - at alpha limit"
    return sp_new, sp_new / feed_sp, reason


if __name__ == "__main__":
    df = pd.read_csv(DATA_FILE, parse_dates=["DateTime"]).set_index("DateTime")
    m = (df.groupby("TOT_Run_ID")[["pH", "HCl_SP", "Feed04_SP"]].resample("1min").mean()
           .dropna().reset_index(level=0))
    m["Alpha"] = alpha(m["HCl_SP"], m["Feed04_SP"])

    k, n_steps = estimate_k(m)
    print(f"SP steps >= {STEP_MIN_PCT}% found: {n_steps} -> k = {k:.2f} "
          f"({'estimated from data' if n_steps >= 3 else 'PRIOR - run step tests to estimate'})")
    print(f"Alpha history: min {m['Alpha'].min():.4f}, max {m['Alpha'].max():.4f}")

    # Historical what-if: every WAIT_MIN minutes, what would the model have recommended?
    rec = []
    for rid, r in m.groupby("TOT_Run_ID"):
        for t in r.index[TREND_MIN::WAIT_MIN]:
            fc = forecast_ph(r, t)
            sp_new, a_new, why = recommend(fc, r.at[t, "HCl_SP"], r.at[t, "Feed04_SP"], k)
            rec.append({"time": t, "run": rid, "pH_now": r.at[t, "pH"], "pH_forecast": fc,
                        "SP_now": r.at[t, "HCl_SP"], "SP_rec": sp_new,
                        "alpha_now": r.at[t, "Alpha"], "alpha_rec": a_new, "reason": why})
    rec = pd.DataFrame(rec).set_index("time")
    rec["SP_change_%"] = (rec["SP_rec"] / rec["SP_now"] - 1) * 100

    # Full (unlimited) SP that the model says is needed to reach target from the current forecast
    rec["SP_full_needed"] = rec["SP_now"] * 10 ** ((rec["pH_forecast"] - PH_TARGET) / k)
    rec["alpha_full_needed"] = rec["SP_full_needed"] / (rec["SP_now"] / rec["alpha_now"])

    print("\nDaily summary of recommendations:")
    print(rec.resample("D").agg(pH_mean=("pH_now", "mean"),
                                n_checks=("reason", "size"),
                                n_raise=("reason", lambda s: s.str.startswith("raise").sum()),
                                n_lower=("reason", lambda s: s.str.startswith("lower").sum()),
                                alpha_full_needed=("alpha_full_needed", "median"))
             .dropna().round(3).to_string())
    print("\nExample recommendations:")
    print(rec[rec["reason"].str.contains("SP")].iloc[::25].round(3).to_string())
