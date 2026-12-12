# TAPAS Phase 1 · Real satellite observations

The offline extraction checked all 20 Indian city bundles and exported
**41,431 of 54,828** grid cells with Landsat-derived LST across
**19 GeoParquets**. Every city has a quality report. Guwahati's bundle
contains scene metadata and grid geometry but zero valid LST cells.
The existing Pune observation file was preserved byte-for-byte.

## Reproduce

```bash
python -m pipeline.tapas_real --all-cities --offline
python -m pipeline.tapas_real --city pune --offline
python -m pipeline.tapas_real --city pune kolkata --offline
python -m unittest discover -s tests -p 'test_tapas*.py' -v
```

For live acquisition, use a Python environment with access to package indexes,
Planetary Computer STAC and asset-token endpoints, and Azure Blob Storage.

```bash
python -m pip install -r requirements.txt -r requirements-satellite.txt
python -m pipeline.tapas_real --city pune
python -m pipeline.tapas_real --city pune --pilot --dates 1
python -m pipeline.tapas_real --all-cities --dates 1
python -m pipeline.tapas_real --city pune kolkata --resolution 500 --dates 1
```

The catalog client requests asset tokens at runtime. Live search defaults to
March through May 2026. Use `--start` and `--end` for another date range.
`--legacy-validation` remains an alias for `--offline`. The default city
is Pune. Phoenix remains available as an explicit legacy CLI selection.
The registry, API, frontend, existing model and source records were preserved.

## Bundled coverage and data status

| City | Scene date (UTC) | LST cells / grid cells | Coverage | Min / max / mean °C | Status |
|---|---|---:|---:|---:|---|
| Ahmedabad | 2026-05-15 | 2,258 / 2,288 | 98.69% | 40.50 / 56.87 / 49.30 | Legacy, QA unverified |
| Bengaluru | 2026-04-01 | 4,225 / 4,225 | 100.00% | 29.45 / 48.12 / 40.25 | Legacy, QA unverified |
| Bhopal | 2026-05-26 | 2,346 / 2,346 | 100.00% | 30.24 / 57.88 / 50.28 | Legacy, QA unverified |
| Chandigarh | 2026-04-22 | 986 / 986 | 100.00% | 28.54 / 47.04 / 42.58 | Legacy, QA unverified |
| Chennai | 2026-06-06 | 2,774 / 2,774 | 100.00% | 28.01 / 61.70 / 44.08 | Legacy, QA unverified |
| Coimbatore | 2026-04-01 | 1,938 / 1,938 | 100.00% | 21.64 / 50.23 / 42.73 | Legacy, QA unverified |
| Guwahati | 2026-05-02 | 0 / 2,244 | 0.00% | — | Insufficient coverage |
| Hyderabad | 2026-04-01 | 4,290 / 4,290 | 100.00% | 28.64 / 47.59 / 39.05 | Legacy, QA unverified |
| Jaipur | 2026-06-09 | 634 / 1,800 | 35.22% | 39.31 / 48.90 / 45.07 | Insufficient coverage |
| Kochi | 2026-04-01 | 1,980 / 1,980 | 100.00% | 1.50 / 43.37 / 27.45 | Legacy, QA unverified |
| Kolkata | 2026-04-23 | 1,845 / 1,845 | 100.00% | 30.00 / 45.34 / 39.03 | Legacy, QA unverified |
| Lucknow | 2026-05-27 | 112 / 1,800 | 6.22% | 36.37 / 47.18 / 42.91 | Insufficient coverage |
| Mumbai | 2026-04-13 | 33 / 3,864 | 0.85% | 35.53 / 46.20 / 41.59 | Insufficient coverage |
| Nagpur | 2026-05-03 | 2,596 / 2,596 | 100.00% | 32.30 / 61.53 / 50.72 | Legacy, QA unverified |
| New Delhi | 2026-06-09 | 6,739 / 9,792 | 68.82% | 36.08 / 58.12 / 46.64 | Legacy, QA unverified |
| Patna | 2026-04-12 | 2,343 / 2,343 | 100.00% | 26.85 / 46.73 / 37.72 | Legacy, QA unverified |
| Pune | 2026-04-14 | 1,892 / 1,892 | 100.00% | 34.99 / 58.03 / 47.25 | Legacy, QA unverified |
| Surat | 2026-04-13 | 1,892 / 1,892 | 100.00% | 33.76 / 52.44 / 45.18 | Legacy, QA unverified |
| Vijayawada | 2026-04-19 | 163 / 1,548 | 10.53% | 36.20 / 50.34 / 43.58 | Insufficient coverage |
| Visakhapatnam | 2026-04-12 | 2,385 / 2,385 | 100.00% | 27.54 / 47.67 / 37.27 | Legacy, QA unverified |

Every row represents a bundled Landsat 8 or 9 Collection 2 Level-2 scene
from Microsoft Planetary Computer. Scene IDs, acquisition timestamps and
local provenance references are in [city_data_status.json](../data/real/city_data_status.json).
Coverage is the share of a city's **bundled nominal 500 m grid cells**
with finite satellite-derived LST. The original scene-level cloud percentage
cannot establish per-pixel QA. All cities have zero populated real predictor
columns in the offline export and fail the Phase 2 training guard.

Exploratory hotspot eligibility requires at least 50% city coverage and 30
valid cells on at least one date. These are Phase 1 screening thresholds.
All 15 cities labeled legacy with unverified QA meet them for exploratory
use. Formal QA-verified hotspot conclusions require QA-masked input.
The four sparse exports preserve all finite observations for inspection.
Guwahati has a quality report only. Kochi has a reported minimum of 1.50°C.
That unusually low value was preserved from the source and needs a raw-pixel
check before interpreting the local cold tail.

The report uses `real_data_qa_verified`, `legacy_satellite_qa_unverified`,
`insufficient_observation_coverage`, `synthetic_demo_only`, or
`data_unavailable`. Separate fields record verification and eligibility even
when coverage is insufficient. The `synthetic_demo_only` status means a demo
table exists and no bundled satellite record is available. Its row count can
describe the demo footprint, and its temperatures are never read by this pipeline.

## Processing and outputs

- Offline records are checked against city ID, Landsat platform and scene
  date, recorded counts, grid ID uniqueness, footprint, and geometry. The
  original grid is retained and reprojected into the city's local UTM CRS.
  The 100 m and 500 m switches apply to live ingestion. Offline extraction
  keeps the source grid because the original Landsat pixels are absent.
- The live path uses Landsat ST_B10 and QA_PIXEL. It removes pixels flagged
  by QA bits 0–5 or outside the documented 293–61440 DN range. Temperature
  is `DN × 0.00341802 + 149.0 − 273.15` in Celsius. Reprojected 30 m
  samples are aggregated to stable 100 m or 500 m city grid IDs, requiring
  at least 50% valid samples per retained cell by default. Aggregation
  preserves the limits of the satellite measurement resolution.
- Sentinel-2 L2A is tried within ten days of each Landsat scene. Product
  reflectance offsets and quantification and clear SCL classes 4–7 are
  applied. The code derives NDVI, NDBI, NDWI, estimated albedo, and
  SCL vegetation and water fractions. These proxies have no local
  calibration. Impervious fraction, buildings, elevation and weather remain
  null. OSM, ERA5-Land, SRTM and GHSL were not ingested.
- The offline path writes under `data/real/<city>/legacy_validation/`.
  Live output goes under `data/real/<city>/<region>_<resolution>m/`.
  One city's processing failure is reported independently. A failed live
  acquisition falls back to the bundle, with the live error recorded in
  that run's report. The catalog is opened once per run and scene attempts
  are bounded. All-city runs write `city_data_status.json` and explicit
  selections write `city_data_status_selected.json`.

Each legacy GeoParquet has **23 columns** and one row per finite observed cell. The identity and target
columns are `grid_id`, `city`, `observation_date`, `geometry`, and
`observed_lst_celsius`. Provenance and quality columns are `landsat_scene_id`,
`sentinel_scene_id`, `data_classification`, `valid_lst_samples`,
`lst_sample_coverage`, and `optical_sample_coverage`. The 12 predictor columns
are `ndvi_mean`, `ndbi_mean`, `ndwi_mean`, `estimated_albedo`,
`frac_vegetation`, `frac_water`, `frac_impervious`, `building_density`,
`elevation_m`, `air_temp_max`, `wind_speed_mean`, and `solar_radiation`.
All 12 predictors are null in all legacy exports.

## Verification and blockers

- **14 tests passed**, including offline batch isolation, sparse and empty
  bundles, per-city CRS, and training rejection. Readback of all 19
  GeoParquets confirmed the exact source LST values by grid ID. All 20
  quality reports matched their consolidated entries. All 19 exports
  were rejected by the real-data training loader.
- The all-city live command was also exercised. Catalog setup stopped at
  missing `pystac_client`, `planetary_computer`, and `rasterio`. The batch
  completed using the offline records, and the consolidated deliverable
  was regenerated in offline mode afterward.
- No live Landsat or Sentinel-2 data was fetched. The earlier workspace
  DNS failures for PyPI and Planetary Computer remain a live connectivity
  dependency. Raw pixel-level QA and usable real predictor coverage are
  required before the exported data can support Phase 2 model training.

## References

- [USGS Landsat Collection 2 Surface Temperature](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature)
- [USGS Landsat Collection 2 Quality Assessment Bands](https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands)
- [Planetary Computer Landsat Collection 2 Level-2](https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2)
- [Planetary Computer Sentinel-2 Level-2A](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a)
