# TAPAS Phase 6 · Product integration and planning reports

## Navigation and context

| Section | Route |
|---|---|
| Overview | `/` |
| Hotspot Explorer | `/hotspots` |
| AI Heat Drivers | `/drivers` |
| Cooling Simulator | `/scenarios` |
| Optimisation Lab | `/optimization` |
| Planning Reports | `/reports` |
| Data and Model Reliability | `/reliability` |

The city is application-level state and persists in local storage after it is
validated against the registry. The in-memory planning state stores a city,
observed grid or cluster, acquisition date, completed scenario input, and
selected portfolio input. Changing the city clears this state and remounts
city-specific views. City-scoped updates reject late responses from a former
city. A changed location invalidates previously attached results.

Choose a grid or a displayed cluster on the observed map. Open Heat Drivers
for contextual availability and continue to Cooling Simulator. The simulator
revalidates the area and reloads baseline LST. Optimisation can prefill editable
physical assumptions, surface capacities and costs from the scenario. Unspecified
values remain editable examples. Multi-intervention independence is a new
explicit opt-in. Fixed service water is outside the optimiser's variable-demand
formulation. Verified real-data predictions are unnecessary for this workflow.

## Observed data, quality and reports

The overview counts observations and FDR-significant cells from generated data
artifacts. A selected acquisition provides city-specific metrics. Missing
observations or hotspot counts are shown as unavailable. Demo heat tiers,
before/after demo simulations and historical comparison statistics remain
separately labelled. Hardcoded historical cooling claims were removed.

A report request sends a validated area and optional scenario and optimisation
inputs. Each attached input includes the city in which it was run. The server
replays the established scientific engines, verifies the city and acquisition
against the report area, and resolves the selected Pareto solution from that
replay. Reports carry authoritative observations, hotspot statistics and
provenance, available heat-driver information, full planning assumptions and
limitations. Synthetic drivers appear only on explicit opt-in and have their
own section. Observed location context stays distinct from assumption-based
results.

The report page offers a print layout for browser Print / Save as PDF, a JSON
export, and an allocation CSV with units, assumptions, constraints and scene
references. GeoJSON downloads reference generated observed Gi* results and
include acquisition provenance and limitations. Cluster reports link to the
date-filtered city hotspot layer, with cluster identifiers in the features.

## API

| Request | Result |
|---|---|
| GET `/api/v1/overview?city=pune&mode=observed_data` | Platform and selected-city observation KPIs |
| GET `/api/v1/overview?city=pune` | Historical synthetic demo KPI shape with unavailable unsupported estimates |
| GET `/api/v1/reliability/cities` | Data and model availability, scene provenance, coverage and QA for the registry |
| POST `/api/v1/reports/generate` | Authoritative report JSON |
| POST `/api/v1/reports/generate?format=csv` | Allocation CSV for the same report request |
| GET `/api/v1/hotspots/gi-star?city=pune&observation_date=2026-04-14` | Observed hotspot layer used by the report map reference |

Minimal observational report example:

```bash
curl --json '{"city":"pune","area":{"cluster_id":"pune-2026-04-14-H001"}}' \
  http://localhost:8000/api/v1/reports/generate
```

To attach computed records, include `scenario: {city, inputs}` and
`optimization: {city, inputs, solution_id}`. The inputs follow the same public
schemas as the cooling and optimisation run endpoints. Use the identical area
and date, and the solution ID returned from a completed run.

## Verification

- The full TAPAS Python suite passed **70 tests**, including 9 integration tests.
- In-process HTTP tests covered Pune observations → cluster → cooling →
  optimisation → JSON/CSV/GeoJSON, and New Delhi's observed cluster workflow.
- Mumbai passed sparse observed LST → Gi* unavailable → standalone planning.
  Guwahati passed absent observed LST → standalone planning → limited report.
- Other tests exercised invalid areas, wrong-city scenario records, missing
  manifests, observed and legacy overview contracts, selected-grid significance
  and synthetic report opt-in.
- Three Node tests passed for city-switch isolation, location invalidation and
  scenario-to-optimisation parameter transfer. All 13 frontend JSX modules
  transpiled with zero diagnostics. Isolated loading/error rendering was checked.
- Node v25.6.1 and npm 11.9.0 were used. Normal `npm ci` rejected missing
  optional WASM peer entries in the existing lockfile. The compatibility retry
  could not complete, and a registry probe failed DNS resolution.
  `npm --prefix frontend run build` failed because Vite was not installed.
  A full browser session and browser print/PDF output were therefore unverified.

## Reproduce

```bash
python -m unittest discover -s tests -p 'test_tapas*.py' -v
node --test frontend/tests/planningContext.test.mjs
python -m uvicorn api.main:app --reload
```

In a normal terminal with npm registry access:

```bash
npm --prefix frontend ci --legacy-peer-deps
npm --prefix frontend run build
npm --prefix frontend run dev
```

Bundled observations still lack independently verified pixel-level QA. No city
currently supports real-data ML, site-specific cooling, site-specific
optimisation or calibrated prediction uncertainty. The backend workflows are
ready for a live demonstration after the frontend is installed and verified
on the presentation machine.
