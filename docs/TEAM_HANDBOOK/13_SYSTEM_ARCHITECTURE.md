# System architecture

A box is a component or stage. An arrow shows what the downstream stage receives. All diagrams describe repository paths. Validation beyond shipped evidence is future work.

## 1. High-level system

```mermaid
flowchart TD
  N0["Satellite releases"] --> N1["Analysis artifacts"] --> N2["FastAPI"] --> N3["React dashboard"]
```

Artifacts carry observed and derived values into API views. Trace: `pipeline/tapas_real.py; api/main.py; frontend/src/App.jsx`.

## 2. End-to-end data flow

```mermaid
flowchart TD
  N0["Satellite scenes"] --> N1["QA and grid summary"] --> N2["Validated GeoParquet"] --> N3["Hotspots and models"] --> N4["Planning workflow"]
```

The release is a reproducible boundary between acquisition and downstream analytics. Trace: `pipeline/tapas_real.py; models/tapas_hotspots.py; models/tapas_train.py`.

## 3. Satellite acquisition

```mermaid
flowchart TD
  N0["City extent and dates"] --> N1["Planetary Computer STAC"] --> N2["Signed raster windows"] --> N3["Dated checkpoints"]
```

Catalog metadata selects candidate scenes. Windows and manifests preserve data context. Trace: `pipeline/tapas_real.py:open_catalog,live_observations; pipeline/tapas_batch.py`.

## 4. Geospatial preprocessing

```mermaid
flowchart TD
  N0["Raw grids and raster"] --> N1["Projected sample lattice"] --> N2["Masked pixel features"] --> N3["Grid-date rows"]
```

Pixels are assigned to projected cell labels and summarized within each cell. Trace: `pipeline/tapas_real.py:raster_layout,read_band,aggregate`.

## 5. Hotspot detection

```mermaid
flowchart TD
  N0["Daily LST records"] --> N1["Centroid neighborhoods"] --> N2["Gi* and FDR"] --> N3["Connected clusters"]
```

A separate permutation branch calculates recurrence across days. Trace: `models/tapas_hotspots.py; models/tapas_persistence.py`.

## 6. Model training

```mermaid
flowchart TD
  N0["Eligible observations"] --> N1["Feature contract"] --> N2["Spatial and temporal splits"] --> N3["Fit and evaluate variants"] --> N4["Reports and models"]
```

Evaluation splits determine metrics. Full eligible rows supply serving artifacts. Trace: `models/tapas_train.py:training_data,validation_splits,evaluate,train`.

## 7. Physics-informed modelling

```mermaid
flowchart TD
  N0["Ordered predictors"] --> N1["Constraint vector"] --> N2["Constrained XGBoost"] --> N3["Validation comparison"]
```

Directions apply in model input order. Ridge and unconstrained trees supply comparisons. Trace: `pipeline/ml_features.py; models/tapas_train.py:monotonic_vector,make_model`.

## 8. SHAP explainability

```mermaid
flowchart TD
  N0["Grid and date selection"] --> N1["Check source provenance"] --> N2["XGBoost contributions"] --> N3["Local explanation and baseline"]
```

The stored model produces additive contributions. Global importance summarizes reference rows. Trace: `models/tapas_reliability.py:explain_cell; models/tapas_train.py:tree_shap`.

## 9. Cooling simulation

```mermaid
flowchart TD
  N0["Site evidence and assumptions"] --> N1["Validate treatment and water"] --> N2["Energy change and cost"] --> N3["Conditional scenario results"]
```

Mapped footprint evidence can cap eligible area. Coefficients convert flux to a conditional temperature change. Trace: `models/tapas_inventory.py; models/tapas_cooling.py:record_effect,simulate`.

## 10. NSGA-II optimization

```mermaid
flowchart TD
  N0["Resources and interventions"] --> N1["Compute objective rates"] --> N2["Feasible seeding and evolution"] --> N3["Nondominated portfolios"]
```

Constraint matrices cap allocation. Selection weighs Pareto rank and diversity. Trace: `models/tapas_optimizer.py:constraint_matrix,evolve,optimize`.

## 11. Frontend and backend

```mermaid
flowchart TD
  N0["React page state"] --> N1["HTTP request"] --> N2["FastAPI validation"] --> N3["JSON or GeoJSON response"]
```

The browser builds a city/date-specific request and renders the response or error state. Trace: `frontend/src/api.js; frontend/vite.config.js; api/deps.py; api/routers/`.

## 12. User workflow

```mermaid
flowchart TD
  N0["Select city and date"] --> N1["Inspect hotspot and drivers"] --> N2["Run a scenario"] --> N3["Compare portfolios"] --> N4["Generate report"]
```

Shared planning state carries grid and date and invalidates stale selections. Trace: `frontend/src/planningContext.js; frontend/src/App.jsx; api/routers/planning.py`.

## 13. Deployment

```mermaid
flowchart TD
  N0["Browser"] --> N1["Vite or hosted frontend"] --> N2["Uvicorn FastAPI"] --> N3["Local release files"]
```

Local dev proxy forwards API traffic. Nixpacks defines a separate backend start command. Live hosted status is unverified. Trace: `frontend/vite.config.js; frontend/src/api.js; nixpacks.toml`.

## 14. Reliability

```mermaid
flowchart TD
  N0["Active registry and manifests"] --> N1["Check data and model provenance"] --> N2["Report availability and limits"] --> N3["Reliability dashboard"]
```

Mode, observations, QA, training and uncertainty are surfaced at city scope. Trace: `models/tapas_reliability.py; api/routers/planning.py:city_reliability; frontend/src/pages/ProductPages.jsx`.
