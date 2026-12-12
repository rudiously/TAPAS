# Feature guide and user benefits

Choose a row based on the task you need to teach. Frontend files below are under `frontend/src/pages/` or `frontend/src/components/`. Backend evidence lives in `api/routers/` or `models/`. Map reset, full-screen toggle, expandable information, light and dark themes, searchable cities and navigation collapse help users manage screen space without altering the analysis.

| Feature | Input | Processing | Output and user benefit | Trace | Limitation |
| --- | --- | --- | --- | --- | --- |
| Overview | City and release | Overview aggregates latest supported date and platform counts | Temperature, coverage, heat preview and trend | ProductPages.jsx; api/main.py | Daily and platform denominators differ |
| Observed heat map | City/date | Render observed polygons and legend | Local temperature screening | MapView.jsx; hotspots.py | Cloud gaps may remain |
| Statistical layers | City/date and choice of layer | Use Gi* and FDR artifacts | Hot/cold cells and clusters | MapView.jsx; tapas_hotspots.py | Legacy layers have limited QA |
| Persistence | City with eligible dates | Join per-date permutation tests by grid | Frequency and recurrence class | MapView.jsx; tapas_persistence.py | Date-dependent, sensitive to radius |
| Heat drivers | Mode, variant, grid, date | Load model metrics and SHAP | Global importance and individual explanations | DriversView.jsx; tapas_reliability.py | Model associations |
| Infrastructure screening | One observed grid | Clip and union OSM, exclude overlaps | Mapped area and verification checklist | SurfaceEvidence.jsx; tapas_inventory.py | OSM coverage is incomplete |
| Priority score | Grid and editable weights | Weighted observed components | Screening rank and component values | MapView.jsx; tapas_inventory.py | Heuristic instead of probability |
| Cooling | Inputs and treatment | Energy and water accounting | Conditional change and assumed costs | CoolingScenario.jsx; tapas_cooling.py | Field efficacy unverified |
| Optimization | Constraints and interventions | Feasible seeds and NSGA-II | Portfolio trade-offs and Pareto chart | OptimizationLab.jsx; tapas_optimizer.py | Conditional and search dependent |
| Reports | Selected location and records | Generate from matched context | Site evidence and planning assumptions | ProductPages.jsx; planning.py | Availability controls sections |
| PDF printing | Generated report | Browser print action | Print or save as PDF | ProductPages.jsx | Browser pagination and saved output vary |
| CSV and JSON | Generated report or allocation | Serialize records and portfolio data | Spreadsheet-readable CSV or structured JSON | ProductPages.jsx; planning.py | Fields depend on records available |
| GeoJSON | Observed hotspot geometry | Download compatible geospatial export | Import into external GIS | ProductPages.jsx | Availability depends on layer |
| Reliability | City | Display QA, coverage and eligibility | Review evidence before decisions | ProductPages.jsx; planning.py | No calibrated uncertainty advertised |
| Synthetic demonstration | Explicit mode | Use isolated historical generated features | Demonstrate workflows | DriversView.jsx; tapas_train.py | No real-world performance claim |

The inventory clips input geometries to the grid in projected units, unions each surface type and separates overlapping candidate pools. Roads mapped as lines supply lengths. Explicit pavement polygons can supply a candidate area. Trees use a mapped park search envelope, and both roof interventions share the building footprint envelope. Water cooling has no automatic mapped candidate pool. No mapped feature should be read as authorization to intervene.

Priority is a weighted mean over available components, with defaults 0.30 positive anomaly, 0.30 recurrence, 0.20 significant hot flag, 0.15 candidate area and 0.05 infrastructure. Anomaly is clamped after dividing by 10°C. Candidate area is divided by 250,000 m² and capped at 1. Source presence is binary. Missing components are excluded from the denominator. Trace: `models/tapas_inventory.py:WEIGHTS,measures,evidence,priority`.
