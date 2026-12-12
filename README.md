# TAPAS

**Thermal Analysis & Planning for Adaptive Sustainability**

TAPAS combines bundled Landsat surface temperatures, exploratory Gi* spatial
statistics, physics-informed cooling scenarios, and multi-objective planning
for 20 Indian cities. The historical C1 models and maps remain available as
explicit synthetic demonstrations.

## Current data and planning coverage

| Capability | Coverage |
|---|---:|
| Supported cities | 20 |
| Bundled Landsat-derived observations | 75,242 grid-date rows across 19 cities |
| Gi* analysis | 74,300 grid-date rows across 15 eligible cities |
| FDR-significant hot / cold cells | 12,083 / 12,051 |
| Connected hotspot clusters | 304 |
| Physics-informed cooling interventions | 5 |
| Real-data ML | Pune and New Delhi |
| Verified site cooling and verified site optimisation | 0 eligible cities |

Pune and New Delhi use five and four QA-masked Landsat acquisitions, respectively. The other bundled Landsat zonal summaries lack independent pixel-level QA.
Surface temperature measures the land surface. The scenarios and NSGA-II
portfolios depend on supplied assumptions and require field verification.
Model metrics and SHAP in Synthetic demo describe C1 synthetic data.
Calibrated uncertainty is unavailable.

## Run locally

Use two terminals at the repository root with the existing project dependencies installed:

```bash
# Terminal 1
bash scripts/start_backend.sh

# Terminal 2
bash scripts/start_frontend.sh
```

If dependencies are missing, run `bash scripts/setup.sh` in a network-enabled
terminal. Set `PYTHON_BIN` to an existing project interpreter when necessary.
The Vite dev and preview servers proxy requests to the local API.
Set `VITE_API_BASE_URL` before building for separately hosted deployments.

Open [TAPAS at localhost:5173](http://localhost:5173). API documentation is at
[localhost:8000/docs](http://localhost:8000/docs).

**Phase 7 status:** The production build and backend integration tests passed.
A real Chrome session confirmed the frontend shell and API timeout state.
Receiving city data, map interactions and print output in a connected browser
remain to be verified on the presentation machine.

## Planning workflow

1. Pick a city in **Overview**.
2. In **Hotspot Explorer**, select an observed grid or switch to Hotspot clusters
   and click a cluster. The area follows you through the dashboard for that city.
3. **AI Heat Drivers** reports model and predictor availability. Continue
   to **Cooling Simulator** even when the real-data model is unavailable.
4. Run a scenario with your physical assumptions. Transfer the surface and cost
   inputs to **Optimisation Lab**, review budgets and inspect the Pareto frontier.
5. Generate a **Planning Report** for a selected portfolio or standalone scenario.
   Print or save as PDF in the browser, export JSON/CSV, or download observed
   hotspot GeoJSON where available.
6. **Data and Model Reliability** explains city-level data availability, QA,
   provenance, and model status.

Changing cities clears the planning area and results. The selected city
persists across page changes and browser refreshes. Unavailable city data does
not block standalone hypothetical planning.

## Tests and documentation

```bash
python -m unittest discover -s tests -p 'test_tapas*.py' -v
node --test frontend/tests/planningContext.test.mjs
```

- [Hackathon presentation and offline backup](docs/HACKATHON_DEMO.md)
- [Phase 11 intervention feasibility](docs/PHASE_11_INTERVENTION_FEASIBILITY.md)
- [Phase 10A offline Delhi recovery](docs/PHASE_10A_OFFLINE_RECOVERY.md)
- [Phase 10 multi-city acquisition and AI](docs/PHASE_10_MULTI_CITY_REAL_DATA.md)
- [Phase 9 Pune real-data ML](docs/PHASE_9_REAL_DATA_ML.md)
- [Phase 7 readiness and measured timings](docs/PHASE_7_FINAL_READINESS.md)
- [Phase 6 integration, API and verification](docs/PHASE_6_PRODUCT_INTEGRATION.md)
- [Phase 5 model methodology](docs/PHASE_5_PHYSICS_ML.md)
- [Phase 4 optimisation and sample frontiers](docs/PHASE_4_OPTIMIZATION.md)
- [Phase 3 cooling physics](docs/PHASE_3_COOLING_SIMULATION.md)
- [Phase 2 exploratory hotspots](docs/PHASE_2_HOTSPOTS.md)
- [Phase 1 satellite data](docs/PHASE_1_REAL_DATA.md)
