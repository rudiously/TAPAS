# TAPAS Phase 8 · Real-data validation

## Pune pilot status

Strict acquisition stopped before processing any city. The project interpreter
has GeoPandas, PyProj, Shapely, NumPy, pandas and PyArrow. It lacks
`pystac_client`, `planetary_computer` and `rasterio`. Independent HTTPS
probes failed at DNS resolution for `planetarycomputer.microsoft.com`,
`landsatlook.usgs.gov` and `catalogue.dataspace.copernicus.eu`.
Earth Engine authentication was not tested.

| Deliverable | Actual outcome |
|---|---|
| New Landsat scenes, QA-masked dates and valid sample counts | Zero acquired. No new pixel QA measurements. |
| Bundled Pune context | 1,892 legacy grid observations from 14 April 2026. Pixel-level QA is unverified. |
| New predictor features and training dataset | No new verified inputs or eligible training dataset. |
| Persistence and neighbourhood sensitivity | Implementation available. No real results were computed. |
| Real-data ML and SHAP | No training, evaluation metrics or real SHAP. Synthetic releases remain available. |
| Intervention inventory | No verified surface inventory. Field checks for ownership, structural suitability, water and utilities remain necessary. |

## Acquisition and quality checks

The strict mode accepts a city selection or all Indian cities. It skips dates
below 30 valid cells or 50% study-grid coverage, and requires at least three
usable dates before publishing that city's observations. The 500 m run uses
the configured city study bounds. A 100 m grid remains optional. Thermal
resampling does not improve the sensor's native resolution.

The existing pipeline masks Landsat QA_PIXEL bits 0–5 and invalid ST_B10
digital numbers, applies the configured Collection 2 scale and offset and
converts Kelvin to Celsius. It records per-cell valid sample counts and
coverage. Independent review of the exported QA and auxiliary thermal quality
bands such as ST_QA remains pending. The existing optional Sentinel-2 route
uses clear SCL classes and searches within ten days of each Landsat acquisition.
Same-scene Landsat reflectance, OSM and ancillary predictor acquisition remain
pending. Real training still requires validated alignment, spatial/temporal
holdout suitability and independently verified predictor provenance.

Strict output uses a separate attempt manifest. The active city registry and
legacy observations remain available until a reviewed live release is promoted.
The persistence command consumes the strict manifest directly.

## Hotspot recurrence

Each qualified date uses symmetric, binary distance weights including the
focal cell. Inference fixes the observed-cell neighbourhood graph and shuffles
the observed temperatures across that grid under an exchangeability null.
Absolute centred local sums are used to calculate two-sided permutation
p-values with the plus-one correction. Benjamini–Hochberg correction is applied
for each date and radius. Spatial dependence, missing coverage and discrete
permutation p-value resolution limit interpretation.

Recurrence is significant hot dates divided by valid observed dates. Fewer
than three valid dates is insufficient. Two or more significant hot dates
and at least 50% frequency qualify as recurring. Other cells with a hot date
are occasional. Cells with sufficient data and no hot dates show no recurring
hotspot detected. The GeoParquet and WGS84 GeoJSON use the 750 m result. The
quality report compares recurring cell counts and Jaccard overlap at 500,
750 and 1,000 m. If both sets are empty, overlap is undefined. Frequency
describes the analyzed acquisitions and does not predict future heat.

## Reproduction

Run in a network-enabled terminal from the repository root.

```bash
curl --fail --show-error --max-time 15 https://planetarycomputer.microsoft.com/api/stac/v1
python -m pip install -r requirements-satellite.txt rasterio
python -m pipeline.tapas_real --city pune --require-live --resolution 500 --dates 5 --start 2026-03-01 --end 2026-05-31
python -m models.tapas_persistence --city pune --permutations 999 --seed 42
npm --prefix frontend run lint
npm --prefix frontend run build
node --test frontend/tests/*.test.mjs
python -m unittest discover -s tests -p 'test_tapas*.py'
```

The existing Hotspot Explorer has city camera validation, the configured study
outline, explicit pixel QA text, the recorded date count and a persistence
mode that shows availability or the generated analysis. City observation
coverage reflects the selected acquisition when daily statistics exist.

## Verification

- 73 Python tests and 5 Node tests passed. ESLint and the production build
  passed. Vite reports large bundle chunks.
- Chrome showed Pune at city zoom with the observed grid, blue study boundary
  and explicit QA status. The existing browser backend did not serve the new
  persistence route. An in-process API test passed for its unavailable state.
  This workspace denied a new loopback bind, preventing end-to-end browser
  verification of the new route.
- Acquisition-date switching and rendering a populated persistence layer
  remain unverified with real multi-date data.
