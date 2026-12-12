# TAPAS Phase 2 · Spatial hotspot intelligence

TAPAS processed all 15 eligible Indian cities using the existing Landsat-derived
city exports. It generated Gi* for one acquisition per city. The other five
cities received status reports.

## Reproduce

With the Phase 1 observation files and status report in place, run:

```bash
python -m models.tapas_hotspots --radius-m 750
python -m unittest discover -s tests -p 'test_tapas*.py' -v
python -m uvicorn api.main:app --reload
```

To run the map locally in a separate terminal with npm registry access:

```bash
npm --prefix frontend ci --legacy-peer-deps
npm --prefix frontend run dev
```

## Algorithm

The CLI reads the Phase 1 consolidated report and checks eligible dates and
their actual valid-cell counts again. The exploratory screen is at least
50% observation coverage and 30 valid cells for a city-date.
Every city-date is analyzed independently. Missing or nonfinite LST values
are excluded from neighbourhoods, reference moments and hypothesis testing.

Phase 1 cells are projected to their city's local UTM CRS. A SciPy cKDTree
builds a sparse binary weight matrix using cell centroids and an inclusive
750 m search radius by default. Each finite cell includes itself.
There is no row standardization or distance decay. For nominal 500 m grids,
the radius generally includes the immediate side and diagonal neighbours.

For valid LST values $x_j$, binary weights $w_{ij}$, sample count $n$, population
mean $\bar{x}$, and population standard deviation $S$, the standardized Gi* score is

$$
z_i = \frac{\sum_j w_{ij} x_j - \bar{x}\sum_j w_{ij}}
 {S \sqrt{[n\sum_j w_{ij}^2 - (\sum_j w_{ij})^2]/(n-1)}}.
$$

Cells with no other valid neighbour, constant-temperature groups, and
degenerate neighbourhoods have undefined scores and no significance flags.
LST anomaly is each cell's observed temperature minus the mean of valid cells
for that city and acquisition. Nominal p-values are two-sided normal-tail
probabilities $2\Phi(-|z_i|)$. Nominal map categories use thresholds at
$\pm1.645$, $\pm1.96$, and $\pm2.576$. These categories are kept separate
from Benjamini–Hochberg adjusted p-values. Adjustment is applied once per
city-date across all evaluable cells, using both hot and cold tails. The
adjusted significance threshold is 0.05.

Hot clusters are connected components of positively signed FDR-significant
cells whose polygons touch by an edge or corner, within a 1 cm numerical
tolerance. Isolated components of one significant cell count as one cluster.
Area is the sum of projected cell areas. Cluster significance status describes
member-cell results and carries no separate cluster-level hypothesis test.

## Results by city

| City | Landsat date | Evaluated cells | Nominal hot | Nominal cold | BH hot | BH cold | Hot clusters |
|---|---|---:|---:|---:|---:|---:|---:|
| Ahmedabad | 2026-05-15 | 2,258 | 553 | 594 | 351 | 376 | 16 |
| Bengaluru | 2026-04-01 | 4,225 | 998 | 1,106 | 711 | 708 | 14 |
| Bhopal | 2026-05-26 | 2,346 | 684 | 440 | 380 | 272 | 6 |
| Chandigarh | 2026-04-22 | 986 | 232 | 169 | 136 | 114 | 5 |
| Chennai | 2026-06-06 | 2,774 | 973 | 631 | 227 | 582 | 7 |
| Coimbatore | 2026-04-01 | 1,938 | 404 | 355 | 183 | 259 | 16 |
| Hyderabad | 2026-04-01 | 4,290 | 807 | 639 | 276 | 343 | 22 |
| Kochi | 2026-04-01 | 1,980 | 590 | 488 | 415 | 342 | 11 |
| Kolkata | 2026-04-23 | 1,845 | 449 | 401 | 242 | 300 | 6 |
| Nagpur | 2026-05-03 | 2,596 | 735 | 820 | 555 | 580 | 6 |
| New Delhi | 2026-06-09 | 6,739 | 1,783 | 1,985 | 1,343 | 1,387 | 14 |
| Patna | 2026-04-12 | 2,343 | 462 | 448 | 258 | 256 | 10 |
| Pune | 2026-04-14 | 1,892 | 462 | 591 | 352 | 378 | 9 |
| Surat | 2026-04-13 | 1,892 | 442 | 347 | 158 | 223 | 11 |
| Visakhapatnam | 2026-04-12 | 2,385 | 898 | 511 | 544 | 458 | 7 |
| **Total** | | **40,489** | **10,472** | **9,525** | **6,131** | **6,578** | **160** |

Mumbai, Jaipur, Lucknow and Vijayawada have observed LST layers with sparse
coverage. Guwahati has a documented Landsat acquisition and zero valid
observations. All five return unavailable Gi* responses.

## Files and API

- `data/real/<city>/hotspots/hotspots.parquet` stores projected cell geometry,
  grid IDs, acquisition dates, observed LST, anomaly, Gi* z, nominal and
  BH-adjusted p-values, nominal class, adjusted significance flag, cluster ID
  and data quality. `hotspots.geojson` exposes equivalent results in WGS84.
- `data/real/<city>/hotspots/hotspot_stats.json` contains per-date counts,
  eligibility and provenance, plus cluster sizes, areas, temperatures and scores.
  Ineligible cities receive this status file only.
- [hotspot_summary.json](../data/real/hotspot_summary.json) consolidates all
  20 city records. Rerun Phase 2 after updating Phase 1 observations.

| GET route | Response |
|---|---|
| `/api/v1/hotspots/observed?city=pune` | Observed LST GeoJSON, including sparse real observations where available |
| `/api/v1/hotspots/gi-star?city=pune` | Gi* GeoJSON with nominal and adjusted significance, or empty FeatureCollection and reason |
| `/api/v1/hotspots/gi-star/stats?city=pune` | City and date statistics, availability, clusters, satellite provenance and pixel QA status |
| `/api/v1/hotspots?city=pune` | Existing C1 demo DBSCAN response |

Map endpoints accept an optional `observation_date=YYYY-MM-DD`. The dashboard
defaults to observed LST and offers Gi*, adjusted hot cells, and cluster
layers. It includes a separately selectable C1 demo, date-wise statistics,
a nominal-category legend, and the legacy QA notice.

## Verification and limitations

- **26 tests passed** (12 Phase 2 and 14 Phase 1). Tests covered the hand-computed
  Gi* case, neighbour weights, classifications, BH correction, missing and
  degenerate observations, clusters, eligibility, all-city exports, and the
  legacy and new API contracts. An additional API sweep verified the 20 city
  statuses and all 15 generated GeoJSON layers.
- `MapView.jsx` transpiled with zero JSX diagnostics using the locally installed
  TypeScript compiler. An isolated component check using generated data verified
all four Pune layer filters and tooltips and the empty Guwahati layer. A full
Vite build and browser validation could not run:
  the package cache lacked dependencies and the npm registry was not resolvable.
- These are exploratory results from pre-aggregated Landsat-derived LST.
  Pixel-level QA has not been independently verified. Coverage gaps change
  neighbourhoods, the radius affects results, and overlapping local tests
  are spatially dependent. BH is used as requested; no permutation testing
  or broader validation of the nominal p-values was performed.
- The observed LST is surface temperature for one acquisition per city.
  These results do not establish persistent hotspots or enable real-data ML
  training. No new satellite downloads or model training ran.

[Getis–Ord Gi* statistic and equations](https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-statistics/h-how-hot-spot-analysis-getis-ord-gi-spatial-stati.html) ·
[SciPy false discovery rate adjustment](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html)
