# Limitations and follow-up studies

A strong demo names what the system can establish and what requires additional data.

| Current limitation | Effect | Future work |
|---|---|---|
| Clouds and missing samples | Varying coverage across study extents and dates. | Acquire additional eligible dates and document factors contributing to masked samples. |
| Pixel and grid scales | Within-square variation is averaged. Thermal pixel spacing differs from native sensor detail. | Quantify sensitivity across scales and validate against higher-resolution reference data. |
| Optical and thermal mismatch | Nonidentical dates can miss recent land or weather changes. | Set and validate tighter time matching or add date sensitivity analysis. |
| Limited seasons and two ML cities | Models have limited evidence for transfer and annual variation. | Expand powered tests across seasons and geographies. |
| Missing meteorology and morphology | Optical variables capture incomplete causes of heat. | Independently validate weather, material, height, shade and terrain features. |
| LST and human exposure | Surface temperature alone cannot determine comfort or health risk. | Pair air temperature, humidity, wind and radiation with exposure data. |
| Proxy and correlated features | SHAP decomposes model output. | Use field designs and controlled interventions for causal estimates. |
| Assumption-based physics | Effective coefficient and parameter choices change outputs. | Calibrate against instrumented pilots across sites and conditions. |
| Predictive uncertainty unavailable | No calibrated interval is served for active models. | Reserve independent calibration units and verify empirical coverage. |
| Sparse mapped evidence | Candidate envelopes may omit or overstate usable infrastructure. | Conduct surveys with owners and engineering staff. |
| Costs are assumptions | Estimates vary by scope and local market. | Collect contractor quotes and lifecycle costs. |
| Synthetic mode | Demonstrates workflow under generated assumptions. | Keep visible labels and report empirical data separately. |
| Local development uptime | Launch sessions can stop while browser tabs stay open. | Run frontend and backend from persistent terminals during the demo. |
