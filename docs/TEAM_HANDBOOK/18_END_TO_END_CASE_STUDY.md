# A real Pune grid from imagery to report

The observed grid is **pune-32643-500-774-4117** on **2026-04-30**. All its measurements, statistics and SHAP values below come from the active artifacts or inference. Intervention calculations are hypothetical.

1. **Scene selection.** Landsat scene `LC09_L2SP_147047_20260430_02_T1` supplies LST. Sentinel scene `S2B_MSIL2A_20260428T052639_R105_T43QCA_20260428T091040` supplies optical features from two days earlier.
2. **Pixel QA and grid.** The active 500 m UTM release records 289 aligned valid thermal samples, 100% thermal sample coverage and 100% optical sample coverage. Pixel time series and raw DN arithmetic for this grid were not reconstructed.
3. **Observation.** The valid thermal samples aggregate to **53.913°C**. Actual predictors were computed before model inference using chapter 4.
4. **Hotspot.** Daily Gi* is 6.465 and adjusted p is 1.06e-08. It belongs to `pune-2026-04-30-H008`. Recurrence is 5/5 valid dates.
5. **Prediction and explanation.** The unconstrained Pune model predicts **47.937°C**. Baseline is 43.556°C. Observed-minus-predicted residual is **+5.976°C**. This serving explanation is an illustration of model behavior.

| Predictor | Actual value | SHAP contribution °C |
| --- | --- | --- |
| ndbi_mean | 0.16521 | +4.25603 |
| frac_vegetation | 0.00000 | -0.44235 |
| estimated_albedo | 0.16047 | +0.21114 |
| ndwi_mean | -0.31333 | +0.20228 |
| ndvi_mean | 0.17304 | +0.15308 |
| frac_water | 0.00000 | +0.00044 |

6. **Screen.** Open mapped evidence. A building footprint can indicate a roof search envelope. Field staff still need roof condition, ownership, geometry and coating compatibility.
7. **Hypothetical scenario.** On the full 250,000 m² grid footprint, suppose 100 m² of roof is treated and solar irradiance is 600 W/m². Albedo increases from 0.2 to 0.6. Treated fraction of the grid is 0.0004. The average shortwave change is −0.096 W/m². With effective coefficient 20, conditional grid-average ΔT is −0.0048°C. A neighborhood or roof-only reference area would change the denominator and the meaning of the result.
8. **Hypothetical cost.** At ₹500/m² and ₹50/m²/year, 100 m² costs ₹50,000 installation and ₹5,000/year. The modelled reflective mechanism itself has zero water demand.
9. **Portfolio selection.** Hand the scenario inputs to the optimiser, retain budget and candidate cap, and compare its returned feasible options. At these rates, 80 m² of the same roof intervention costs ₹40,000 and gives −0.0768 W/m²; 100 m² costs more and removes more energy. These arithmetic comparison points illustrate the trade-off. They were not taken from an optimisation run for this handbook.
10. **Report.** Generate a report with this grid/date and selected actual scenario/portfolio records. Include the observed value, the model explanation, scenario assumptions and verification requirements. The earlier Chrome demo generated a planning report for this grid. This chapter's arithmetic is an additional teaching scenario.

Evidence: active Pune Parquet, Pune hotspot and persistence Parquet, `models/tapas_reliability.py:explain_cell`, and the run ID in chapter 17.
