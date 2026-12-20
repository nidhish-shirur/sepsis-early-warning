import pandas as pd

d = pd.read_parquet("data/interim/sepsis_raw.parquet")

stay = d.groupby("patient_id").size()
print("Patients with exactly 336 hours:", (stay == 336).sum())

onset = d[d["SepsisLabel"] == 1].groupby("patient_id")["hour_idx"].min()
print("Sepsis patients whose label starts by hour 6:", (onset <= 6).sum())
print("As a share of sepsis patients:", round((onset <= 6).mean() * 100, 1), "%")

print("Share of hours with lactate measured:", round(d["Lactate"].notna().mean() * 100, 1), "%")