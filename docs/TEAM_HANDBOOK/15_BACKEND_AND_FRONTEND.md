# Backend API and frontend implementation

A REST API exposes data and operations through HTTP. A GET reads information such as a map. A POST submits a JSON request body such as a scenario. JSON is a text representation of structured data. Uvicorn accepts the HTTP request, FastAPI matches the route, Pydantic checks typed inputs, and city dependencies resolve the city. Loaders read the selected release or model artifact. A handler returns JSON, GeoJSON or CSV, or raises a typed HTTP error for invalid or unavailable inputs. Frontend handlers render loading, errors and availability separately.

Vite proxies `/api` and `/health` locally. Separate hosting uses `VITE_API_BASE_URL`. `App.jsx` sets a finite city-list timeout with `AbortSignal.timeout`. Acquisition has separate STAC and raster request timeouts. No universal API request deadline is asserted. FastAPI's generated OpenAPI schema provides exact defaults and enum constraints. The table inventories declared application routes. City dependencies appear under their Python argument names.

| Endpoint | Method | Handler and purpose | Inputs | Response family | Source |
| --- | --- | --- | --- | --- | --- |
| `/api/v1/cities` | GET | get_cities | None | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:49` |
| `/api/v1/overview` | GET | get_overview | mode (Literal['synthetic_demo', 'observed_data']), city_id (str) | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:62` |
| `/api/v1/validation` | GET | get_validation | city_id (str) | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:105` |
| `/health` | GET | health_check | None | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:124` |
| `/api/v1/drivers` | GET | get_drivers | city_id (str), grid_id (Optional[str]) | Historical model contribution information. | `api/routers/drivers.py:20` |
| `/api/v1/drivers/hotspot-drivers` | GET | get_hotspot_drivers | city_id (str) | Historical model contribution information. | `api/routers/drivers.py:52` |
| `/api/v1/grid` | GET | get_grid | city_id (str), tier (Optional[str]), bbox (Optional[str]) | Grid GeoJSON or grid statistics. | `api/routers/grid.py:16` |
| `/api/v1/grid/stats` | GET | get_grid_stats | city_id (str) | Grid GeoJSON or grid statistics. | `api/routers/grid.py:56` |
| `/api/v1/hotspots` | GET | get_hotspots | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:23` |
| `/api/v1/hotspots/gi-star/stats` | GET | get_gi_star_stats | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:115` |
| `/api/v1/hotspots/gi-star` | GET | get_gi_star_map | observation_date (date \| None), city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:131` |
| `/api/v1/hotspots/observed` | GET | get_observed_map | observation_date (date \| None), city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:153` |
| `/api/v1/hotspots/persistence` | GET | get_persistence | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:177` |
| `/api/v1/ml/status` | GET | status | mode (ml.Mode), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:14` |
| `/api/v1/ml/metrics` | GET | metrics | mode (ml.Mode), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:19` |
| `/api/v1/ml/drivers` | GET | drivers | mode (ml.Mode), variant (ml.Variant), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:32` |
| `/api/v1/ml/explain` | GET | explain | mode (ml.Mode), variant (ml.Variant), grid_id (str), observation_date (date \| None), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:49` |
| `/api/v1/optimization/config` | GET | configuration | None | Configuration or feasible/nondominated portfolios. | `api/routers/optimization.py:13` |
| `/api/v1/optimization/run` | POST | run | request (optimizer.OptimizationRequest), city (str) | Configuration or feasible/nondominated portfolios. | `api/routers/optimization.py:22` |
| `/api/v1/reliability/cities` | GET | city_reliability | None | Reliability data or planning report JSON/CSV. | `api/routers/planning.py:102` |
| `/api/v1/reports/generate` | POST | generate_report | request (ReportRequest), format (Literal['json', 'csv']) | Reliability data or planning report JSON/CSV. | `api/routers/planning.py:308` |
| `/api/v1/scenarios/simulate` | POST | simulate_scenario | request (ScenarioRequest), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:19` |
| `/api/v1/scenarios/presets` | GET | get_presets | city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:43` |
| `/api/v1/scenarios/interventions` | GET | get_tapas_interventions | None | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:56` |
| `/api/v1/scenarios/feasibility` | GET | get_tapas_feasibility | grid_id (str \| None), cluster_id (str \| None), observation_date (date \| None), period_hours (float), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:66` |
| `/api/v1/scenarios/tapas/simulate` | POST | run_tapas_simulation | request (tapas_cooling.CoolingRequest), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:84` |
| `/api/v1/scenarios/priority` | GET | get_priority | grid_id (str), observation_date (date \| None), weights (str \| None), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:96` |
| `/api/v1/scenarios/mapped-grids` | GET | get_mapped_grids | city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:113` |

## Dashboard pages

| Page | Inputs and state | Primary dependencies |
|---|---|---|
| Overview `/` | City, summary, preview, acquisition trend | Overview, observed map, Gi* stats and persistence |
| Hotspot Explorer `/hotspots` | City, layer, date, grid or cluster | Hotspot observed, Gi*, persistence, feasibility and priority |
| AI Heat Drivers `/drivers` | City, mode, validation split, model variant, selected row | ML status, metrics, drivers and explain |
| Cooling Simulator `/scenarios` | Surface inputs, treatments, physical coefficients and mode | Interventions, feasibility and TAPAS simulate |
| Optimisation Lab `/optimization` | Budget, area, water, assumptions and portfolio selection | Optimization config and run |
| Planning Reports `/reports` | Grid or cluster, scenario and portfolio records | Reports generate, browser print and downloads |
| Data & Model Reliability `/reliability` | City coverage, QA and model status | Reliability cities, mapped grids |

React Router maps URLs to page components. App-level state owns city selection and planning records. `frontend/src/planningContext.js` carries the selected grid or cluster and acquisition date, rejects stale response contexts and clears dependent records on selection changes. Theme state is managed in `ThemeContext.jsx` and related modules. Recharts handles analytic graphs and MapLibre/deck.gl render geography. The browser fallback basemap is separate from analytic overlay data.
