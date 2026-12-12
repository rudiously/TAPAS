# TAPAS Phase 11 · Intervention feasibility

## Data and storage

The workspace had 1.5 GiB available before implementation. The raw and
processed city directories contained no reusable Pune or Delhi vector
inventory. The active 500 m GeoParquet releases supplied the grid geometry
and existing Sentinel-2 vegetation and water fraction proxies.
The work used no new raster data and did not restart satellite acquisition.

Bounded Overpass attempts returned invalid responses, timeouts or HTTP 502.
The public OpenStreetMap map API then returned three valid vector responses.
The cache is approximately 187 KiB in actual JSON bytes. Each record stores
the query bounds, endpoint, retrieval timestamp, OpenStreetMap way IDs
and ODbL attribution. Queries cover one 500 m grid plus a 0.001° margin.
The acquisition command checks for 256 MiB free space, uses at most two
requests per grid with a 25-second per-request network timeout and rejects
responses larger than 2 MiB. A valid local cache is reused.

## Measured inventory

| City grid | Building footprint m² | Road centreline m | Mapped water m² | Cached ways by surface |
|---|---:|---:|---:|---:|
| Pune · 774-4117 | 963.51 | 2,440.89 | Unknown | 103 |
| Delhi · 1415-6322 | 9,055.18 | 4,982.96 | 6,348.85 | 108 |
| Delhi · 1380-6297 | Unknown | 658.87 | Unknown | 9 |

No mapped park or explicitly paved polygon was available inside these
grids. The source includes closed tagged ways and highway lines.
Multipolygon relations and data completeness checks are outside this
sample. Mapped water and optical water can disagree because their
source dates, geometry and methods differ.

Features are projected to the observation grid's local UTM CRS,
clipped to its polygon and unioned by surface type. Roof candidate
envelopes come from building footprint area. Explicitly mapped pavement
excludes building and water geometry. Mapped park search envelopes
exclude building, water and explicit pavement polygons. Centreline
length is kept in metres. It does not become pavement area.

## Intervention screening

| Intervention | Evidence rule | Field checks |
|---|---|---|
| Cool roofs | Building footprint gives a candidate upper bound | Actual roof geometry, material, ownership and coating compatibility |
| Green roofs | Same shared building footprint envelope | Structural load, drainage, access and irrigation |
| Tree planting | Mapped park search envelope after known overlap exclusions | Plantable area, utilities, existing trees, ownership and irrigation |
| Reflective pavement | Explicitly mapped paved area | Material, glare, traffic and pedestrian conditions |
| Water-based cooling | Existing water contributes inventory context | A permitted candidate site, water source and maintenance are required |

The UI labels candidate areas and insufficient evidence explicitly. Where
known mapped overlap consumes a park or paved search envelope, the screen
reports exclusion by known constraints. A successful mapped-limit
simulation is conditionally feasible under its stated assumptions.
These classifications do not establish permission, engineering
suitability, effectiveness or risk to people.

## Cooling, optimisation and prioritisation

Mapped limits are optional and require one observed grid. The existing
energy balance remains assumption-based. The simulator caps user-entered
available area and checks combined treated footprints against their shared
pool limit. The optimiser uses the same measured caps and shared roof
budget for cool and green roofs. Unsupported options receive zero
allocation capacity in mapped mode. Separate candidate pools have
mapped overlaps removed. Independent combined effects still require the
explicit disjoint and independent assumption. Installation, maintenance
and water assumptions are supplied by the user.

API verification used a 250,000 m² reference grid, 50% roof treatment,
600 W/m² solar input, albedo 0.20 to 0.60 and a 20 W/m²/K transfer
coefficient. The demonstration produced 481.75 m² treated and −0.023°C
conditional grid-average change in Pune, and 4,527.59 m² and −0.217°C
in the supported Delhi grid. These values are sensitivity examples for
the supplied physical assumptions. The API returned 18 and 30 feasible
Pareto portfolios respectively for the tested bounded optimiser setup.
In each test, combined roof allocations stayed within the measured cap.
The report replay retained the evidence, scenario, portfolio, costs
and water assumptions.

Hotspot Explorer exposes editable planning weights. The score is the
weighted mean of observed components. Defaults are 0.30 for positive
daily LST anomaly (capped at 10°C and divided by 10), 0.30 for recurrence
fraction, 0.20 for the daily significant-hot flag, 0.15 for distinct
candidate area as a fraction of a grid, and 0.05 for infrastructure
evidence availability. Missing components are omitted and the remaining
weights normalised. This is a planning priority score. It has no
population exposure or health-risk interpretation.

## Reproduction and verification

The three mapped grids are selectable in Hotspot Explorer. The overlay
shows clipped OpenStreetMap ways and the surface inventory includes the
optical proxies and intervention field checks. Cooling Simulator,
Optimisation Lab and Planning Reports reuse that grid evidence. Existing
standalone hypothetical planning remains available. No ML retraining or
prediction-interval changes were needed.

The cached vectors can be reproduced when needed with:

```bash
conda activate tapas
python -m scripts.acquire_hotspot_osm pune --provider osm
python -m scripts.acquire_hotspot_osm new_delhi --provider osm
python -m scripts.acquire_hotspot_osm new_delhi --provider osm --grid-id new_delhi-32643-500-1415-6322
```

Chrome verified the Pune mapped-grid selector, priority, overlay control
and mapped-limit control in Cooling Simulator. Live API checks verified
both cities' inventories, conditional cooling, shared caps and reports.

Verification passed with 79 Python tests, five frontend tests, ESLint and
the production build. The six original C1 artifact checksums matched.
