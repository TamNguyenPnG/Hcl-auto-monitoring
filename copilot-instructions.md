# Copilot instructions: WCQ Ben Cat use-case repo

> **How to use:** copy this file into your team's repo as `.github/copilot-instructions.md`.
> GitHub Copilot in VS Code reads it automatically for every chat in that repo.
> Fill in **"Our use case"** at the bottom on Day 1, and update it as you learn.

## Who you are helping

You are helping a plant team (process engineers, digital champions) build a first ML model
(an MVP) from manufacturing data: historian/PLC tags, lab results and maintenance events.
They know the process well. Many are new to Python. Explain your work so they can check it.

## How to work

1. **One step at a time.** Do only the step asked for. Do not jump ahead to modelling
   unless asked.
2. **List your assumptions** at the top of every answer: column meanings, units, time zone,
   how gaps and duplicates are handled. If something is unclear, ask instead of guessing.
3. **Comment the code** in plain English. Short comments, one per logical step.
4. **Never handle data silently.** Whenever you drop rows, fill gaps, resample or remove
   outliers, print how many rows were affected and why.
5. **Show a check** after each step: a row count, a plot, or a known case.

## Rules for manufacturing time-series data

- **Time order matters.** Sort by time. Keep timestamps in UTC for logic; show local time
  (Asia/Ho_Chi_Minh for Ben Cat) only for people.
- **Train/test split by time**: train on the earlier period, test on the latest period.
  Never use a random split or shuffled K-fold on time series. Use `TimeSeriesSplit` for CV.
- **Joining process and lab/event data:** join on **production time**, not report time.
  Aggregate process signals over a window that **ends at production time** (mean, std,
  min, max). Make the lag and window size parameters. Use `pandas.merge_asof`.
  Always print the match rate.
- **Forward-fill historian gaps only up to a stated limit.** Longer gaps stay missing
  (sensor down or line stopped).
- **No target leakage.** Never use a feature computed from the target, or a value that is
  only known after the prediction time (e.g. lab result minus sensor, in-spec flags).
- **Baseline first.** Always compare with "predict the training mean" and with a simple
  rule or linear model before any complex model.
- **Metrics must match the decision.**
  - Regression / soft sensor: MAE in real units, compared with the spec tolerance; plot
    predicted vs actual over time.
  - Rare failures: never report accuracy alone. Report recall (failures caught), precision,
    and **false alarms per week**. With fewer than ~30 failures, prefer anomaly detection
    trained on normal operation, and use the failures as the validation set.
- Prefer simple, explainable models (linear, tree, Isolation Forest) unless asked otherwise.

## Libraries

pandas, numpy, matplotlib (plotly for interactive charts), scikit-learn, scipy, statsmodels.
On Databricks: PySpark. Do not add other packages without saying why.

---

## Our use case (fill this in)

- **Use case # and name:**
- **Line / machine:**
- **Problem in one sentence:**
- **Target (what we predict) and how it is measured:**
- **Inputs (tags) and sampling rate:**
- **Lab or event data: when it is measured, and the delay until it is reported:**
- **Number of events / failures in the history:**
- **Known data issues (gaps, line stops, recipe changes, sensor swaps):**
- **Decision the model supports (who acts, and how):**
- **Acceptable error or false-alarm budget:**
