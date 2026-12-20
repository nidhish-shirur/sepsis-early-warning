"""Combine the PhysioNet/CinC 2019 per-patient .psv files into one Parquet table
and print a first data-quality audit.

Run from the repository root (with the virtual environment active):

    python scripts/build_dataset.py

If your folders are not auto-detected, point to them explicitly:

    python scripts/build_dataset.py --dir-a "data/raw/<set A folder>" --dir-b "data/raw/<set B folder>"

Outputs
-------
data/interim/sepsis_raw.parquet            one row per patient-hour, all 40,336 patients
reports/data_audit_summary.md              headline numbers and integrity checks
reports/missingness_by_hospital.csv        % of patient-hours missing, per variable
reports/value_ranges.csv                   min / 1% / median / 99% / max per variable

Nothing here modifies the raw files.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

VITALS = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2"]
LABS = [
    "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN",
    "Alkalinephos", "Calcium", "Chloride", "Creatinine", "Bilirubin_direct",
    "Glucose", "Lactate", "Magnesium", "Phosphate", "Potassium",
    "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC",
    "Fibrinogen", "Platelets",
]
DEMOGRAPHICS = ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"]
FEATURES = VITALS + LABS + DEMOGRAPHICS          # 40 variables
TARGET = "SepsisLabel"
EXPECTED_COLUMNS = FEATURES + [TARGET]           # 41 columns


def infer_hospital(path: Path, root: Path) -> str | None:
    """Guess hospital system ('A' or 'B') from the folder names above the file."""
    try:
        parts = path.relative_to(root).parts[:-1]
    except ValueError:
        parts = path.parts[:-1]
    for part in reversed(parts):
        norm = re.sub(r"[^a-z0-9]", "", part.lower())
        if norm.endswith("seta") or norm in {"a", "traininga"}:
            return "A"
        if norm.endswith("setb") or norm in {"b", "trainingb"}:
            return "B"
    return None


def find_files(raw_dir: Path, dir_a: str | None, dir_b: str | None) -> list[tuple[Path, str]]:
    if dir_a or dir_b:
        if not (dir_a and dir_b):
            sys.exit("Please provide both --dir-a and --dir-b, or neither.")
        files = [(p, "A") for p in sorted(Path(dir_a).rglob("*.psv"))]
        files += [(p, "B") for p in sorted(Path(dir_b).rglob("*.psv"))]
    else:
        files, unknown = [], []
        for p in sorted(raw_dir.rglob("*.psv")):
            hospital = infer_hospital(p, raw_dir)
            if hospital is None:
                unknown.append(p)
            else:
                files.append((p, hospital))
        if unknown:
            folders = sorted({str(p.parent) for p in unknown})[:10]
            sys.exit(
                f"Could not tell which hospital {len(unknown)} files belong to.\n"
                f"Folders involved (first 10): {folders}\n"
                "Re-run with --dir-a and --dir-b pointing at the two folders."
            )
    if not files:
        sys.exit(f"No .psv files found under {raw_dir}. Check the path, or use --dir-a / --dir-b.")
    return files


def load_all(files: list[tuple[Path, str]]) -> pd.DataFrame:
    frames = []
    start = time.time()
    for i, (path, hospital) in enumerate(files, start=1):
        df = pd.read_csv(path, sep="|")
        if list(df.columns) != EXPECTED_COLUMNS:
            sys.exit(
                f"Unexpected columns in {path}.\n"
                f"Expected {len(EXPECTED_COLUMNS)} columns, got {len(df.columns)}:\n{list(df.columns)}"
            )
        df.insert(0, "patient_id", f"{hospital}_{path.stem}")
        df.insert(1, "hospital", hospital)
        df.insert(2, "hour_idx", np.arange(len(df), dtype="int16"))
        frames.append(df)
        if i % 5000 == 0 or i == len(files):
            print(f"  loaded {i:>6}/{len(files)} files  ({time.time() - start:.0f}s)")
    data = pd.concat(frames, ignore_index=True)

    for col in FEATURES:
        data[col] = data[col].astype("float32")
    data[TARGET] = data[TARGET].astype("int8")
    data["hospital"] = data["hospital"].astype("category")
    return data


def audit(data: pd.DataFrame, reports_dir: Path) -> str:
    reports_dir.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 140)
    pd.set_option("display.max_columns", 20)

    g = data.groupby("patient_id", sort=False)
    patients = pd.DataFrame(
        {
            "hospital": g["hospital"].first(),
            # int8 would overflow when summed or multiplied by 100, so widen it
            "ever_sepsis": g[TARGET].max().astype("int64"),
            "stay_hours": g.size(),
        }
    )

    summary = patients.groupby("hospital", observed=True).agg(
        patients=("ever_sepsis", "size"),
        sepsis_patients=("ever_sepsis", "sum"),
        median_stay_h=("stay_hours", "median"),
        p95_stay_h=("stay_hours", lambda s: s.quantile(0.95)),
        max_stay_h=("stay_hours", "max"),
    )
    summary["sepsis_patient_%"] = (100 * summary["sepsis_patients"] / summary["patients"]).round(2)
    label = data[TARGET].astype("int64")
    rows = label.groupby(data["hospital"], observed=True).agg(patient_hours="size", positive_hours="sum")
    rows["positive_hour_%"] = (100 * rows["positive_hours"] / rows["patient_hours"]).round(2)
    summary = summary.join(rows)

    total = pd.DataFrame(
        {
            "patients": [len(patients)],
            "sepsis_patients": [int(patients["ever_sepsis"].sum())],
            "patient_hours": [len(data)],
            "positive_hours": [int(data[TARGET].sum())],
        },
        index=["ALL"],
    )

    # Integrity checks (all counts should be 0, or explainable)
    dup_rows = int(data.duplicated(["patient_id", "ICULOS"]).sum())
    iculos_not_increasing = int((g["ICULOS"].diff() <= 0).sum())
    label_drops = int((g[TARGET].diff() < 0).sum())
    onset = data.loc[data[TARGET] == 1].groupby("patient_id")["hour_idx"].min()
    checks = {
        "duplicate (patient, ICULOS) rows": dup_rows,
        "rows where ICULOS does not increase": iculos_not_increasing,
        "rows where label drops from 1 back to 0": label_drops,
        "patients with no age recorded in any hour": int((g["Age"].count() == 0).sum()),
    }

    # Missingness per variable and hospital (% of patient-hours with no value)
    miss = data[FEATURES].isna().groupby(data["hospital"], observed=True).mean().T * 100
    miss["overall"] = data[FEATURES].isna().mean() * 100
    miss = miss.round(1).sort_values("overall", ascending=False)
    miss.to_csv(reports_dir / "missingness_by_hospital.csv")

    # Value ranges, to help define plausibility limits later
    ranges = (
        data[FEATURES]
        .describe(percentiles=[0.01, 0.5, 0.99])
        .T[["min", "1%", "50%", "99%", "max"]]
        .round(2)
    )
    ranges.to_csv(reports_dir / "value_ranges.csv")

    lines = [
        "# Data audit summary",
        "",
        "## Totals",
        "```",
        total.to_string(),
        "```",
        "",
        "## Per hospital system",
        "```",
        summary.to_string(),
        "```",
        "",
        "## Integrity checks (expect 0 unless explained)",
        "```",
        "\n".join(f"{k}: {v}" for k, v in checks.items()),
        "```",
        "",
        "## Label onset (first hour with SepsisLabel = 1, counted from the first record)",
        "```",
        onset.describe().round(1).to_string(),
        "```",
        "",
        "## 15 most-missing variables (% of patient-hours with no value)",
        "```",
        miss.head(15).to_string(),
        "```",
        "",
        "Full tables: missingness_by_hospital.csv and value_ranges.csv in this folder.",
    ]
    text = "\n".join(lines)
    (reports_dir / "data_audit_summary.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw-dir", default="data/raw", help="folder searched recursively for .psv files")
    parser.add_argument("--dir-a", default=None, help="folder with hospital system A files")
    parser.add_argument("--dir-b", default=None, help="folder with hospital system B files")
    parser.add_argument("--out", default="data/interim/sepsis_raw.parquet")
    parser.add_argument("--reports-dir", default="reports")
    args = parser.parse_args()

    files = find_files(Path(args.raw_dir), args.dir_a, args.dir_b)
    n_a = sum(1 for _, h in files if h == "A")
    n_b = len(files) - n_a
    print(f"Found {len(files)} patient files: {n_a} in set A, {n_b} in set B")
    print("(Official counts: 20,336 in set A and 20,000 in set B, 40,336 in total.)")

    data = load_all(files)

    if data["patient_id"].nunique() != len(files):
        sys.exit("Duplicate patient IDs detected: the same file may appear in more than one folder.")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_parquet(out_path, index=False)
    print(f"\nSaved {len(data):,} rows x {data.shape[1]} columns to {out_path}\n")

    print(audit(data, Path(args.reports_dir)))
    print(f"\nAudit files written to {args.reports_dir}/")


if __name__ == "__main__":
    main()
