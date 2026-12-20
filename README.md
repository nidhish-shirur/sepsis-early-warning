# Sepsis Early Warning System

> **Research prototype. Not for clinical use.**
> This project is a learning and portfolio exercise built on public, de-identified data. It is not a medical device, has not been clinically validated, and must never be used to make decisions about real patient care.

A machine-learning system that estimates, hour by hour, the risk that an ICU patient will develop **sepsis**, using routinely recorded vital signs, laboratory values, and demographics. The model is served through a REST API and explored through a dashboard that shows each patient's risk over time and the reasons behind it.

**Status:** Planning / early development (see [Roadmap](#roadmap))

---

## Table of Contents

- [Background](#background)
- [Project Goals](#project-goals)
- [Dataset](#dataset)
- [Approach](#approach)
- [Results](#results)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Roadmap](#roadmap)
- [Limitations](#limitations)
- [Ethics, Privacy, and Data Use](#ethics-privacy-and-data-use)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements and References](#acknowledgements-and-references)

---

## Background

Sepsis is a life-threatening condition in which the body's response to an infection damages its own organs. Outcomes depend heavily on how quickly it is recognised and treated, but early signs overlap with many other conditions and are easy to miss on a busy ward. Simple bedside scores (SIRS, qSOFA) are quick to compute but crude, and they ignore trends over time.

This project explores whether a model that reads the **time course** of a patient's data can raise earlier, more useful warnings, and, just as importantly, how to **evaluate such a model honestly**. Healthcare ML fails most often through data leakage, ignoring alert fatigue, and poor generalisation across hospitals, so the evaluation design is treated as a core part of the project.

## Project Goals

1. Predict sepsis risk for every patient-hour and outperform rule-based baselines.
2. Evaluate rigorously: patient-level splits, cross-hospital testing, calibration, subgroup analysis, and alert-burden analysis.
3. Make every prediction explainable (top contributing factors in plain language).
4. Deliver a working end-to-end application (API plus dashboard), containerised and deployed as a demo.
5. Document limitations and intended use clearly and honestly.

**Out of scope:** real-patient use, treatment recommendations, regulatory submission, and live hospital integration.

## Dataset

**Primary dataset:** [PhysioNet/Computing in Cardiology Challenge 2019](https://physionet.org/) (Early Prediction of Sepsis from Clinical Data).

- Hourly ICU records for adult patients from two hospital systems (training sets A and B)
- About 40 variables per hour: vital signs, laboratory values, demographics, and ICU timing variables
- A binary `SepsisLabel` per patient-hour

The data is **not included in this repository**. See [Getting Started](#getting-started) to download it. Please read and follow the dataset's license and citation requirements.

**Possible later additions:** MIMIC-IV or eICU for external validation (credentialed access required).

## Approach

| Stage | What happens |
|---|---|
| **1. Data audit** | Parse raw files, check schema, missingness, ranges, and class balance per hospital |
| **2. Preprocessing** | Patient-level splits first; plausibility rules; imputation fitted on training patients only |
| **3. Feature engineering** | Causal features only: missingness flags, time since last measurement, rolling statistics, trends, clinical composites |
| **4. Modelling** | Rule-based baseline, logistic regression, LightGBM (primary), and GRU/LSTM sequence models |
| **5. Evaluation** | Hour-level, patient-level, and Challenge utility metrics; cross-hospital tests; calibration; subgroups |
| **6. Explainability** | SHAP global and per-prediction explanations in clinical language |
| **7. Application** | FastAPI backend and Streamlit dashboard with a replay demo |

```mermaid
flowchart LR
    A[Raw data] --> B[Audit and<br/>preprocessing]
    B --> C[Causal feature<br/>engineering]
    C --> D[Train and tune<br/>models]
    D --> E[Evaluate and<br/>explain]
    E --> F[FastAPI<br/>service]
    F --> G[Dashboard]
```

### Key design principles

- **No leakage:** patient-level splits, preprocessing fitted on training data only, and features that use only past information.
- **Clinically meaningful metrics:** AUPRC, patient-level sensitivity, false alarms per patient-day, and lead time, not just accuracy or AUROC.
- **Honest generalisation:** train on one hospital and test on the other.
- **Training-serving consistency:** one shared feature library used by both training code and the API.

## Results

_Results will be added as the project progresses. This section will report, with confidence intervals:_

| Model | AUROC | AUPRC | Utility score | Patient-level sensitivity | False alarms per 100 patient-days | Median lead time (h) |
|---|---|---|---|---|---|---|
| Rule-based (SIRS/qSOFA style) | TBD | TBD | TBD | TBD | TBD | TBD |
| Logistic regression | TBD | TBD | TBD | TBD | TBD | TBD |
| LightGBM | TBD | TBD | TBD | TBD | TBD | TBD |
| GRU | TBD | TBD | TBD | TBD | TBD | TBD |

Cross-hospital (train on A, test on B, and the reverse), calibration, and subgroup results will be reported in `reports/evaluation_report.md`.

## Repository Structure

```text
sepsis-early-warning/
├── README.md
├── LICENSE
├── requirements.txt
├── configs/            # data, feature, and model configuration
├── data/               # git-ignored: raw, interim, processed
├── docs/               # clinical primer, data card, model card, decision log
├── notebooks/          # audit, EDA, baselines, model comparison
├── reports/            # evaluation report and figures
├── scripts/            # data download, dataset build, training
├── src/sepsis/         # data, features, models, evaluation, explain, serving
├── api/                # FastAPI application
├── app/                # dashboard (Streamlit)
└── tests/              # unit, data, API, integration tests
```

## Getting Started

### Prerequisites

- Python 3.11 or newer
- Git
- About 16 GB RAM recommended (8 GB can work with careful data types)
- Optional: Docker, and a GPU (or free Colab/Kaggle GPU) for sequence models

### Installation

```bash
git clone https://github.com/<your-username>/sepsis-early-warning.git
cd sepsis-early-warning

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Get the data

1. Open the PhysioNet Challenge 2019 page and download training sets **A** and **B**.
2. Place the files in `data/raw/` (keeping the two hospital folders separate).
3. Confirm one `.psv` file opens and shows hourly rows with many empty cells.

> Scripts to download and convert the data to Parquet will be added in `scripts/`.

### Run the tests

```bash
pytest
```

## Usage

_These commands will be filled in as each component is built._

```bash
# Build the combined dataset
python scripts/build_dataset.py

# Train a model
python scripts/train.py --config configs/models/lightgbm.yaml

# Start the API
uvicorn api.main:app --reload

# Start the dashboard
streamlit run app/main.py
```

### Example API call (planned)

```bash
curl -X POST http://localhost:8000/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
        "patient_id": "demo-001",
        "demographics": {"age": 67, "gender": "M", "unit": "MICU"},
        "observations": [
          {"hour": 0, "HR": 88, "MAP": 74, "Resp": 18},
          {"hour": 1, "HR": 104, "MAP": 66, "Resp": 24, "Lactate": 2.9}
        ]
      }'
```

The response includes a calibrated risk probability, a risk tier, an alert flag, the top contributing factors, the model version, and a disclaimer.

## Roadmap

- [ ] **Phase 0:** Repository, environment, and tooling setup
- [ ] **Phase 1:** Clinical background and literature review
- [ ] **Phase 2:** Data audit and exploratory analysis
- [ ] **Phase 3:** Preprocessing and causal feature engineering
- [ ] **Phase 4:** Baseline models and evaluation harness
- [ ] **Phase 5:** Advanced models and tuning
- [ ] **Phase 6:** Final evaluation, calibration, and explainability
- [ ] **Phase 7:** Backend API
- [ ] **Phase 8:** Dashboard
- [ ] **Phase 9:** Integration testing and hardening
- [ ] **Phase 10:** Deployment, documentation, and `v1.0.0` release

**Possible extensions:** external validation on MIMIC-IV or eICU, time-to-onset prediction, uncertainty quantification, and a FHIR input adapter for interoperability experiments.

## Limitations

- **Not a diagnosis.** The model estimates statistical risk from a limited set of numeric variables. Real diagnosis involves clinical examination, infection source, cultures, history, and judgment.
- **Dataset bias.** Data comes from a small number of US hospital systems and an ICU population. Performance may not transfer to other hospitals, countries, or care settings (such as general wards or outpatient clinics).
- **Label limitations.** Labels are derived algorithmically and include a pre-onset window, so "early" must be interpreted carefully.
- **False alarms and misses.** Because sepsis is rare, many alerts will be false positives. Some septic patients will be missed or flagged late. The absence of an alert is never reassurance.
- **Missing risk factors.** The data lacks ethnicity, comorbidities, medications, and microbiology, so fairness cannot be fully assessed.
- **Retrospective only.** Good retrospective metrics do not show improved patient outcomes. Only prospective evaluation can.
- **Explanations are not causal.** Feature attributions describe model behaviour, not biological causes.

## Ethics, Privacy, and Data Use

- Uses only public, de-identified data. No real patient data is stored or shown.
- Do not attempt to re-identify individuals.
- If you use credentialed datasets (for example MIMIC-IV), follow their data use agreements. Do not redistribute the data or upload it to third-party online services, including hosted AI tools, unless the agreement permits it.
- Subgroup performance (age, gender) is reported; the limits of fairness analysis are documented.
- Any clinical use would require local validation, ethical approval, regulatory review, and clinical governance.

## Documentation

| Document | Purpose |
|---|---|
| `SEPSIS_PROJECT_BLUEPRINT.md` | Full project blueprint and requirements |
| `docs/clinical_primer.md` | Clinical background on sepsis |
| `docs/data_card.md` | Dataset provenance and quality notes |
| `docs/model_card.md` | Model intended use, performance, and limitations |
| `docs/feature_catalogue.md` | Definition and rationale of every feature |
| `docs/decision_log.md` | Record of key design decisions |

_(Files are added as each phase is completed.)_

## Contributing

This is a personal learning project, but suggestions and issues are welcome. Please open an issue to discuss significant changes before submitting a pull request.

## License

The source code in this repository is released under the **MIT License** (see `LICENSE`).
The datasets used are **not** covered by this license and remain subject to their own terms.

## Acknowledgements and References

- PhysioNet and the organisers of the PhysioNet/Computing in Cardiology Challenge 2019
- Reyna M. A. et al. *Early Prediction of Sepsis from Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019.* Critical Care Medicine, 2020
- Singer M. et al. *The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3).* JAMA, 2016
- Lundberg S. and Lee S.-I. *A Unified Approach to Interpreting Model Predictions* (SHAP). NeurIPS, 2017
- Wong A. et al. *External Validation of a Widely Implemented Proprietary Sepsis Prediction Model in Hospitalized Patients.* JAMA Internal Medicine, 2021

_Please verify citation details against the original sources before reuse._
