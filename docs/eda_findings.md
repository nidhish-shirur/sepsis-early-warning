# EDA findings

- Before label onset, sepsis patients show rising HR and Resp and falling MAP, as clinically expected.
- Labs (lactate, WBC, creatinine) are measured more often as onset approaches.
- The two hospitals have similar stay lengths but very different measurement patterns
  (HCO3, BaseExcess, Chloride, EtCO2), which is a shortcut and generalisation risk.
- Few implausible values: Resp has 466 values at 1 and 5 at 100; Temp has 2 values of 50 C
  and one of 20.9 C. Values at exactly 20 and 300 are rare, so the data does not appear
  clipped (likely filtered; not confirmed).
- Open questions: is the MAP dip in Figure 1 real or noise?