# Data Card: PhysioNet/CinC Challenge 2019, Training Sets A and B

_Last updated: 2026-12-20. Numbers below come from `scripts/build_dataset.py` (see `reports/data_audit_summary.md`)._

## 1. Source and provenance

| Item | Detail |
|---|---|
| Dataset | Early Prediction of Sepsis from Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019 (v1.0.0) |
| Original source | PhysioNet, DOI 10.13026/v64v-d857 |
| Licence (original) | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Copy used in this project | Kaggle mirror: _[add dataset URL]_, uploader _[add name]_, downloaded _[add date]_ |
| Licence shown on the Kaggle page | _[add; confirm it is consistent with CC BY 4.0]_ |
| Verified against original | Patient counts match the official PhysioNet description exactly (20,336 in set A, 20,000 in set B). Column names and count (40 variables plus `SepsisLabel`) verified in the build script. File contents have not been checksum-compared with the official files. |
| Local location | `data/raw/` (git-ignored; never committed) |
| Not included | PhysioNet describes a third hospital system whose data was withheld and used only for Challenge scoring. It is not available here. |

## 2. Contents

- One file per patient (`.psv`, pipe-separated), one row per ICU hour.
- 40 time-dependent variables plus the target `SepsisLabel`:
  - 8 vital signs, 26 laboratory values, 6 demographic/context variables.
  - Full variable list with units: `docs/` blueprint, Appendix A, and the PhysioNet page.
- `NaN` means no measurement was recorded in that hour.

## 3. Label definition

- Based on Sepsis-3: suspected infection plus a 2-point SOFA increase (details on the PhysioNet page).
- **The label is shifted ahead by design.** For septic patients, `SepsisLabel = 1` from 6 hours before the computed sepsis onset time (t_sepsis - 6) onward; for non-septic patients it is always 0.
- Consequence: "early" in this project is measured relative to this shifted label, not to clinical onset. State this wherever results are reported.
- The label is algorithmic, not chart-reviewed.

## 4. Audit results (2026-12-20)

| | Set A | Set B | Total |
|---|---|---|---|
| Patients | 20,336 | 20,000 | 40,336 |
| Patients who ever have sepsis | 1,790 (8.80%) | 1,142 (5.71%) | 2,932 (7.27%) |
| Patient-hours | 790,215 | 761,995 | 1,552,210 |
| Positive hours | 17,136 (2.17%) | 10,780 (1.41%) | 27,916 (1.80%) |
| Median stay (h) | 39 | 38 | |
| 95th percentile stay (h) | 58 | 58 | |
| Maximum stay (h) | 336 | 336 | |

**Integrity checks:** 0 duplicate (patient, ICULOS) rows; 0 rows where ICULOS fails to increase; 0 rows where the label falls from 1 to 0; 0 patients with no recorded age.

**Label onset** (first positive hour, counted from each patient's first record): median 28 h, 25th percentile 5.8 h, minimum 0 h, maximum 330 h.

## 5. Observations that shape the project

1. **Heavy missingness in labs.** Examples (% of patient-hours with no value): Lactate 97.3%, Bilirubin_direct 99.8%, Fibrinogen 99.3%, TroponinI 99.0%. Vitals are far better covered (see `reports/missingness_by_hospital.csv`).
2. **The two hospitals measure different things.** HCO3 is missing in 91.9% of hours in A but 99.8% in B; BaseExcess 89.6% vs 99.8%; Chloride 91.7% vs 99.4%; EtCO2 is effectively never recorded in A. Measurement patterns can identify the hospital, which is a shortcut risk and a cross-hospital generalisation risk.
3. **Different base rates.** Sepsis prevalence is higher in A than B, so probabilities will need recalibration across sites.
4. **Early label onset.** A sizeable share of septic patients turn label-positive within the first hours of their record, leaving little history for early prediction. 778 sepsis patients (26.5% of all sepsis patients) have a positive label by hour 6 of their record.
5. **Stay length cap.** Maximum stay is exactly 336 h in both sets, which suggests truncation. Only 10 patients sit at exactly 336 h, so the cap affects very few patients.
6. **Lactate coverage.** Share of hours with lactate measured: Lactate is recorded in 2.7% of patient-hours.

## 6. Known limitations

- Adult ICU data from US hospital systems only; may not transfer to other countries, wards or outpatient settings.
- No ethnicity, comorbidities, medications or microbiology; fairness analysis is limited to age and gender.
- Hourly resolution only; no free text, imaging or waveforms.
- Label noise: algorithmic definition, shifted window, and clinician actions (antibiotics, cultures) feed into the label definition.
- Age is capped at 100 for patients aged 90 or older (per PhysioNet's description).

## 7. Handling and ethics

- Public, de-identified data. Do not attempt re-identification.
- Raw data is never committed to git and not redistributed by this repository.
- Cite the dataset and the original paper (below) in any write-up.

## 8. Citation

- Reyna M., Josef C., Jeter R., Shashikumar S., Moody B., Westover M. B., Sharma A., Nemati S., Clifford G. D. *Early Prediction of Sepsis from Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019 (version 1.0.0).* PhysioNet. https://doi.org/10.13026/v64v-d857
- Reyna M. A. et al. *Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019.* Critical Care Medicine 48(2):210-217. https://doi.org/10.1097/CCM.0000000000004145
