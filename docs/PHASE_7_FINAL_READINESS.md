# TAPAS Phase 7 · Final readiness

## Status

| Module or capability | Readiness | Evidence |
|---|---|---|
| Bundled Landsat and exploratory Gi* | Verified working through ASGI | City availability, WGS84 polygons, clusters, and FDR flags exercised |
| Cooling, NSGA-II and reports | Verified working through ASGI | Pune and New Delhi clusters plus Mumbai and Guwahati standalone scenarios |
| Synthetic demo models and SHAP | Verified working through ASGI | Synthetic explanations return with model provenance |
| Frontend dependencies and production build | Verified working with installed dependencies | Vite build completed and emitted the production bundle |
| Navigation, full browser workflow, map interaction and report printing | Implemented but not fully verified | Real Chrome rendered the frontend shell and the actionable API timeout state. City data never loaded in that browser session |
| Real-data ML and site-specific cooling / optimisation | Blocked by missing data | Independently QA-verified targets and verified predictor / site inputs remain insufficient |
| Calibrated prediction uncertainty | Unavailable | No eligible calibration dataset |

Node v25.6.1 and npm 11.9.0 were inspected. Vite 8.0.16 and the needed
project dependencies were already installed in `frontend/node_modules`
when this phase started. Registry DNS resolution still failed. A fresh
installation and lockfile repair were therefore untested. The production
build succeeded with an informational warning about chunks over 500 kB.

The environment rejected fresh loopback listener binds for Uvicorn and Vite
with an operation-not-permitted error. Uvicorn reported application startup
complete before the bind failure. The pre-existing Vite server in Chrome
served the updated TAPAS shell. The browser city request timed out and the
Retry affordance appeared. Browser map/legend/tooltips, cluster interaction,
chart/form results and Print / Save as PDF still require an API-connected
session. These are separate from the transport and rendering checks below.

## Backend and export evidence

The ASGI lifespan started successfully. Actual in-process HTTP requests verified
health, Swagger/OpenAPI, the city router, observed overview, Gi* statistics
and GeoJSON, synthetic SHAP, scenario, optimisation and report endpoints. Four
local dev and preview CORS origins passed preflight. An invalid city returned
the expected error. Data and models loaded from local artifacts. The six
original C1 model artifacts matched their prior SHA-256 checksums.

| City | Verified data and planning workflow |
|---|---|
| Pune | 1,892 observed cells, 1,892 Gi* features and selected cluster → cooling → NSGA-II → JSON/CSV/observed GeoJSON |
| New Delhi | Observed cluster → cooling scenario → NSGA-II |
| Mumbai | 33 sparse observed cells, Gi* unavailable → standalone hypothetical planning |
| Guwahati | No observed LST, Gi* unavailable → standalone hypothetical planning and explicit report limitations |

The Pune probe selected `pune-2026-04-14-H001` from the returned cluster
list. The report was checked against the scenario effect and chosen portfolio.
CSV allocations were parsed and compared numerically with the report.
[Report JSON](demo_outputs/pune-report.json),
[allocation CSV](demo_outputs/pune-allocation.csv) and
[observed Gi* GeoJSON](demo_outputs/pune-hotspots.geojson) are saved as an
offline backup. The GeoJSON includes observation provenance, limitations and
temperature units.

## Measured timings

One Pune run in this workspace, including ASGI request/response construction
and serialization but excluding TCP and browser rendering. Startup measures
app import and TestClient lifespan entry, rather than production launch to
first TCP response.

| Operation | Time (ms) |
|---|---:|
| ASGI import and startup | 1,362.79 |
| Overview | 1.71 |
| Observed LST | 253.84 |
| Gi* statistics / GeoJSON | 1.19 / 52.76 |
| Cooling scenario | 27.92 |
| NSGA-II | 95.44 |
| Report JSON / CSV | 121.30 / 117.78 |

Full inputs and timing evidence are in [performance.json](demo_outputs/performance.json).
The observed map has the largest single API time in this replay. Gi* uses
the existing generated files. No new cache was added.

## Tests and stability changes

- **70 Python tests and 3 Node tests passed.** The Node cases cover city-switch
  isolation, stale planning records, and scenario parameter transfer.
- Vite dev and preview now proxy API requests to the local backend, avoiding
  cross-origin requests for the normal startup flow.
- A timed-out city request reaches a retryable browser error. The observed
  maps can use a neutral background when external styles or tiles fail. A
  separate cluster selector supports keyboard operation.
- Data remains separated into Landsat observations, exploratory statistics,
  hypothetical cooling and optimisation, synthetic-demo predictions, and
  unavailable real-data ML. The report requires field checks rather than
  presenting approved construction plans.

## Startup

With the existing project dependencies installed, from the repository root
in separate macOS or Linux terminals:

```bash
bash scripts/start_backend.sh
bash scripts/start_frontend.sh
```

Set `PYTHON_BIN` to an activated project's interpreter if the default
`python3` is unsuitable. If dependencies are missing, use
`bash scripts/setup.sh` in a network-enabled terminal. The setup script
leaves an existing incomplete dependency directory intact. Manual commands:

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
npm --prefix frontend ci --legacy-peer-deps
npm --prefix frontend run build
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [localhost:5173](http://localhost:5173) and confirm Pune becomes
selectable. To use the local production bundle, run
`npm --prefix frontend run preview -- --host 127.0.0.1 --port 4173`
with FastAPI running. For a separately hosted production frontend, set
`VITE_API_BASE_URL` before building and configure an appropriate API origin.
There was no public deployment in this phase.

With a running backend, run `bash scripts/check_readiness.sh` and
`python scripts/demo_probe.py` for live HTTP checks. Use
`python scripts/demo_probe.py --in-process` to replay the ASGI evidence.

The presentation sequence and offline backup are in
[HACKATHON_DEMO.md](HACKATHON_DEMO.md). A live demo remains conditional on
a successful browser connection to the API on the presentation machine.
