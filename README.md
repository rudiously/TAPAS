TAPAS
Thermal Analysis & Planning for Adaptive Sustainability

TAPAS helps urban planners decide where to investigate recurring surface heat and which cooling options to compare. An interactive dashboard connects Landsat observations, hotspot analysis, explainable temperature models, and intervention planning.
 
Pune on 30 April 2026. Colours represent observed land surface temperature averaged into 500 m cells. [View the New Delhi example](preview/TAPAS_Delhi_QA_Heatmap.png)
What you can do
Feature	What it gives you
Hotspot Explorer	Switch satellite acquisition dates and identify statistically significant hot cells, connected clusters, and recurring hotspots.
AI Heat Drivers	Compare observed and modelled temperatures and see which inputs moved an individual XGBoost prediction up or down using SHAP.
Cooling Simulator	Compare urban trees, cool roofs, green roofs, reflective pavements, and water-based cooling under explicit area and physical assumptions.
Optimisation Lab	Use NSGA-II to compare feasible portfolios across cooling, installation cost, maintenance, and water use.
Planning Reports	Turn a selected site and portfolio into a printable report with satellite evidence, assumptions, and field checks.
Data & Model Reliability	Check city-level coverage, quality assurance, and model availability before interpreting results.


Results at a glance
- 20 selectable Indian cities, with bundled Landsat-derived observations for 19.
- 42,442 quality-masked Landsat grid-date observations across Pune and New Delhi. Landsat supplies the observed temperature and Sentinel-2 supplies six optical model inputs.
- 2.37°C in Pune and 1.52°C in New Delhi spatial holdout RMSE for the city-specific unconstrained XGBoost models.
The maps show land surface temperature. Cooling and portfolio outputs are conditional estimates for planning and field verification.
Try the Pune demo
Select Pune → Hotspot Explorer, switch the acquisition from 30 April to 14 April 2026, then select a grid. Open AI Heat Drivers to inspect the prediction. Run one Cool Roofs scenario, compare two portfolios in Optimisation Lab, and generate a Planning Report.
Run locally
From the project root, install dependencies once with bash scripts/setup.sh if needed. With your Python environment active, run these commands in separate terminal tabs.
# Terminal 1
bash scripts/start_backend.sh
# Terminal 2
bash scripts/start_frontend.sh
Open the dashboard or the API documentation.

Stack: Python, FastAPI, GeoPandas, Rasterio, XGBoost, React, Vite, MapLibre GL, and deck.gl.IZATION.md)
- [Phase 3 cooling physics](docs/PHASE_3_COOLING_SIMULATION.md)
- [Phase 2 exploratory hotspots](docs/PHASE_2_HOTSPOTS.md)
- [Phase 1 satellite data](docs/PHASE_1_REAL_DATA.md)
