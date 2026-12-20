# Data audit summary

## Totals
```
     patients  sepsis_patients  patient_hours  positive_hours
ALL     40336             2932        1552210           27916
```

## Per hospital system
```
          patients  sepsis_patients  median_stay_h  p95_stay_h  max_stay_h  sepsis_patient_%  patient_hours  positive_hours  positive_hour_%
hospital                                                                                                                                    
A            20336             1790           39.0        58.0         336              8.80         790215           17136             2.17
B            20000             1142           38.0        58.0         336              5.71         761995           10780             1.41
```

## Integrity checks (expect 0 unless explained)
```
duplicate (patient, ICULOS) rows: 0
rows where ICULOS does not increase: 0
rows where label drops from 1 back to 0: 0
patients with no age recorded in any hour: 0
```

## Label onset (first hour with SepsisLabel = 1, counted from the first record)
```
count    2932.0
mean       49.3
std        59.1
min         0.0
25%         5.8
50%        28.0
75%        71.0
max       330.0
```

## 15 most-missing variables (% of patient-hours with no value)
```
hospital              A     B  overall
Bilirubin_direct   99.9  99.8     99.8
Fibrinogen         99.2  99.4     99.3
TroponinI          99.9  98.2     99.0
Bilirubin_total    98.8  98.2     98.5
AST                98.5  98.2     98.4
Alkalinephos       98.5  98.2     98.4
Lactate            96.6  98.1     97.3
PTT                95.2  99.0     97.1
SaO2               95.0  98.1     96.5
EtCO2             100.0  92.4     96.3
Phosphate          95.0  97.1     96.0
HCO3               91.9  99.8     95.8
Chloride           91.7  99.4     95.5
BaseExcess         89.6  99.8     94.6
PaCO2              91.2  97.8     94.4
```

Full tables: missingness_by_hospital.csv and value_ranges.csv in this folder.