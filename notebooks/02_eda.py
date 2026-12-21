# %% [markdown]
# # 02: Exploratory data analysis (EDA)
#
# **Goal:** check whether the data shows the patterns doctors expect before sepsis,
# and learn which problems preprocessing must fix.
#
# **How to run**
# - In VS Code: click "Run Cell" above each `# %%` block (plots appear beside the code), or
# - In the terminal: `python notebooks/02_eda.py` (plots are saved as PNG files in `reports/figures/`).
#
# **Input:** `data/interim/sepsis_raw.parquet` (made by `scripts/build_dataset.py`).
# This script only reads that file. It never changes it.

# %%
import matplotlib

try:
    get_ipython()          # exists only inside Jupyter / the VS Code interactive window
    INTERACTIVE = True
except NameError:
    INTERACTIVE = False
    matplotlib.use("Agg")  # no pop-up windows when run from the terminal

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = Path("data/interim/sepsis_raw.parquet")
FIG_DIR = Path("reports/figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)
MIN_COUNT = 100   # hide points in a trajectory that average fewer than this many patients
rng = np.random.default_rng(42)


def finish(filename: str) -> None:
    """Save the current figure, show it if interactive, then close it."""
    plt.tight_layout()
    plt.savefig(FIG_DIR / filename, dpi=150, bbox_inches="tight")
    if INTERACTIVE:
        plt.show()
    plt.close()
    print(f"saved reports/figures/{filename}")


# %%
d = pd.read_parquet(DATA)
d["hospital"] = d["hospital"].astype(str)
FEATURES = [c for c in d.columns if c not in ["patient_id", "hospital", "hour_idx", "SepsisLabel"]]
print(d.shape, "|", d["patient_id"].nunique(), "patients |", len(FEATURES), "variables")

# %% [markdown]
# ## Step 1: put every patient on a common time axis
#
# For sepsis patients, **hour 0 = the first hour the label turns on** (the label is shifted
# 6 hours before the computed sepsis onset, so this is a bit before clinical onset).
#
# Non-sepsis patients have no onset, so each one gets a **random hour** as a stand-in.
# This lets us compare "what a sepsis patient looks like around hour 0" with
# "what a typical patient looks like at a random hour".

# %%
g = d.groupby("patient_id", sort=False)
pat = pd.DataFrame(
    {
        "hospital": g["hospital"].first(),
        "stay": g.size(),
        "ever_sepsis": g["SepsisLabel"].max().astype("int64"),
    }
)
pat["onset_idx"] = d[d["SepsisLabel"] == 1].groupby("patient_id")["hour_idx"].min()

non = pat["ever_sepsis"] == 0
pat.loc[non, "onset_idx"] = (rng.random(non.sum()) * pat.loc[non, "stay"].to_numpy()).astype(int)

d = d.join(pat[["onset_idx", "ever_sepsis"]], on="patient_id")
d["rel"] = d["hour_idx"].astype("int32") - d["onset_idx"].astype("int32")

MEASURED = ["Lactate", "WBC", "Creatinine"]
for v in MEASURED:
    d["m_" + v] = d[v].notna().astype("float32")

window = d[(d["rel"] >= -48) & (d["rel"] <= 12)]
GROUPS = [(1, "Sepsis patients", "tab:red"), (0, "Non-sepsis (random hour)", "tab:blue")]
print("sepsis patients:", int(pat["ever_sepsis"].sum()), "| non-sepsis:", int((pat["ever_sepsis"] == 0).sum()))

# %% [markdown]
# ## Figure 1: do vital signs change before sepsis?
#
# **What doctors expect:** before sepsis, heart rate and breathing rate rise, blood pressure
# (MAP, SBP) falls, and temperature moves away from normal. Shaded bands show the uncertainty.
# **If your plots disagree with this, suspect a bug before suspecting the data.**

# %%
VITALS_SHOWN = ["HR", "Resp", "MAP", "SBP", "Temp", "O2Sat"]
grp = window.groupby(["ever_sepsis", "rel"])
cnt = grp[VITALS_SHOWN].count()
mean = grp[VITALS_SHOWN].mean().where(cnt >= MIN_COUNT)
sem = grp[VITALS_SHOWN].sem().where(cnt >= MIN_COUNT)

fig, axes = plt.subplots(2, 3, figsize=(15, 7), sharex=True)
for ax, v in zip(axes.ravel(), VITALS_SHOWN):
    for flag, label, color in GROUPS:
        x = mean.loc[flag].index
        y = mean.loc[flag, v]
        e = sem.loc[flag, v]
        ax.plot(x, y, color=color, label=label)
        ax.fill_between(x, y - 1.96 * e, y + 1.96 * e, color=color, alpha=0.2)
    ax.axvline(0, color="black", linestyle="--", linewidth=1)
    ax.set_title(v)
    ax.set_xlabel("hours relative to label onset")
axes[0, 0].legend()
fig.suptitle("Average vital signs around label onset (dashed line = label turns on)")
finish("fig1_vital_trajectories.png")

# %% [markdown]
# ## Figure 2: are labs ordered more often before sepsis?
#
# Most lab values are missing, but **the fact that a lab was ordered is itself a clue**:
# doctors order tests when they are worried. This is why the model gets "was it measured?"
# features later.

# %%
m_cols = ["m_" + v for v in MEASURED]
meas = window.groupby(["ever_sepsis", "rel"])[m_cols].mean() * 100

fig, axes = plt.subplots(1, 3, figsize=(15, 4), sharex=True)
for ax, v in zip(axes, MEASURED):
    for flag, label, color in GROUPS:
        ax.plot(meas.loc[flag].index, meas.loc[flag, "m_" + v], color=color, label=label)
    ax.axvline(0, color="black", linestyle="--", linewidth=1)
    ax.set_title(f"{v}: share of patients measured in that hour")
    ax.set_xlabel("hours relative to label onset")
    ax.set_ylabel("% measured")
axes[0].legend()
finish("fig2_measurement_rates.png")

# %% [markdown]
# ## Figure 3: how different are the two hospitals?
#
# Left: how long patients stay. Right: the 15 variables whose missingness differs most
# between hospital A and B. Big gaps mean the hospitals measure different things, so a model
# could learn "which hospital" instead of "which patient is sick".

# %%
miss = d[FEATURES].isna().groupby(d["hospital"]).mean().T * 100
gap = (miss["A"] - miss["B"]).abs().sort_values(ascending=False).head(15)
top = miss.loc[gap.index]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
for h, color in [("A", "tab:green"), ("B", "tab:orange")]:
    ax1.hist(pat.loc[pat["hospital"] == h, "stay"].clip(upper=200), bins=50,
             alpha=0.5, density=True, color=color, label=f"Hospital {h}")
ax1.set_xlabel("ICU stay (hours, capped at 200 for display)")
ax1.set_ylabel("share of patients")
ax1.set_title("Stay length")
ax1.legend()

y = np.arange(len(top))
ax2.barh(y - 0.2, top["A"], 0.4, color="tab:green", label="Hospital A")
ax2.barh(y + 0.2, top["B"], 0.4, color="tab:orange", label="Hospital B")
ax2.set_yticks(y)
ax2.set_yticklabels(top.index)
ax2.invert_yaxis()
ax2.set_xlabel("% of patient-hours with no value")
ax2.set_title("Variables whose missingness differs most between hospitals")
ax2.legend()
finish("fig3_hospital_differences.png")

# %% [markdown]
# ## Table: possibly impossible values
#
# The ranges below are a **rough first draft, not clinical truth**. They only show roughly how
# many values look implausible, to guide the real plausibility rules later.
# Values *inside* a plausible range are kept even when extreme, because extreme values
# (such as a very high lactate) are often the real signal.

# %%
PLAUSIBLE_DRAFT = {
    "HR": (20, 300), "O2Sat": (20, 100), "Temp": (25, 45), "SBP": (20, 300),
    "MAP": (15, 250), "DBP": (10, 200), "Resp": (3, 80),
}
rows = []
for v, (lo, hi) in PLAUSIBLE_DRAFT.items():
    s = d[v]
    observed = int(s.notna().sum())
    bad = int(((s < lo) | (s > hi)).sum())
    rows.append(
        {"variable": v, "draft_range": f"{lo} to {hi}", "observed_min": float(s.min()),
         "observed_max": float(s.max()), "values_outside": bad,
         "pct_of_observed": round(100 * bad / observed, 4)}
    )
print(pd.DataFrame(rows).to_string(index=False))

# %% [markdown]
# ## Figure 4: one real patient
#
# Looking at a single sepsis patient makes the averages concrete.
# Change `CASE_NUMBER` to look at a different patient.

# %%
CASE_NUMBER = 0
sep = pat[pat["ever_sepsis"] == 1]
candidates = sep[(sep["stay"] >= 48) & (sep["onset_idx"] >= 24)]
if candidates.empty:
    candidates = sep.sort_values("stay", ascending=False)
case_id = candidates.index[CASE_NUMBER % len(candidates)]
case = d[d["patient_id"] == case_id]
onset_h = int(pat.loc[case_id, "onset_idx"])

fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
for ax, v in zip(axes, ["HR", "MAP", "Resp", "Temp"]):
    ax.plot(case["hour_idx"], case[v], marker="o", markersize=3)
    ax.axvline(onset_h, color="red", linestyle="--", linewidth=1, label="label turns on")
    ax.set_ylabel(v)
axes[0].legend()
axes[0].set_title(f"Patient {case_id}: hospital {pat.loc[case_id, 'hospital']}, {len(case)} hours")
axes[-1].set_xlabel("hours since first record")
finish("fig4_case_study.png")

# %% [markdown]
# ## What to write down
#
# 1. Do HR and Resp rise, and MAP / SBP fall, before the dashed line? (Figure 1)
# 2. Are labs ordered more often just before onset? (Figure 2)
# 3. Which variables differ most between the hospitals? (Figure 3)
# 4. Which variables have values outside the draft ranges? (table)
# 5. Anything surprising. Put it in `docs/eda_findings.md`.
