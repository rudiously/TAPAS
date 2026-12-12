# TAPAS Phase 9 · Pune real-data ML

Pune is the only real-model city in release `219fd265a6c04c94ac0c3ba789518bad`.
The active registry uses the 500 m Pune acquisition release. The prior bundled
Pune observations and registry records are retained under `legacy_validation`.
The other 19 city entries and original C1 model artifacts were preserved.
The six original artifact checksums matched their pre-change baseline.

## Dataset audit

The GeoParquet contains 9,890 valid rows, 1,978 unique cells and five dates,
with every cell present on every date. CRS is EPSG:32643. Each cell covers
250,000 m² and its geometry is identical across dates. There were zero duplicate
grid-date keys and zero identical full-grid temperature profiles across dates.
Observed LST min, mean and max were 30.4905, 43.5566 and 58.0331°C.
All six training features passed range and finite-value checks with zero
missing rows.

| Landsat date | Landsat scene | Sentinel date offset (rounded days) | Mean LST °C | Min thermal sample coverage | Min optical sample coverage |
|---|---|---:|---:|---:|---:|
| 2026-03-05 | LC08_L2SP_147047_20260305_02_T1 | −1 | 40.711 | 100% | 79.68% |
| 2026-03-13 | LC09_L2SP_147047_20260313_02_T1 | +1 | 42.517 | 100% | 57.12% |
| 2026-03-21 | LC08_L2SP_147047_20260321_02_T1 | −2 | 41.160 | 99.31% | 74.08% |
| 2026-04-14 | LC09_L2SP_147047_20260414_02_T1 | −1 | 47.324 | 100% | 89.76% |
| 2026-04-30 | LC09_L2SP_147047_20260430_02_T1 | −2 | 46.071 | 100% | 92.32% |

All 1,978 cells cleared the 50% thermal-sample threshold on every date, giving
100% grid coverage. Thermal grid-date rows had 256–289 valid samples. Optical
sample coverage averaged 99.69%. Sample coverage refers to the resampled
aggregation layout. Satellite measurements have their own native resolutions.

| Predictor | Range | Mean |
|---|---:|---:|
| NDVI | 0.08188 to 0.71480 | 0.27181 |
| NDBI | −0.30905 to 0.33153 | 0.03909 |
| NDWI | −0.67852 to −0.12661 | −0.33803 |
| Estimated albedo | 0.06644 to 0.23202 | 0.15746 |
| SCL vegetation fraction | 0 to 0.90720 | 0.09625 |
| SCL water fraction | 0 to 0.39040 | 0.00518 |

Impervious fraction, building density, elevation, air temperature, wind speed
and solar radiation are absent. Optical fractions and albedo are proxies.
The scene IDs, timestamps and assets are retained in the quality report.

Pipeline code applies Landsat ST_B10 scaling of DN × 0.00341802 + 149 K
and converts to Celsius. QA_PIXEL bits 0–5 and the configured valid DN range
filter samples. ST_QA uncertainty, emissivity effects and cloud proximity
were not evaluated separately. Sentinel uses per-band BOA offsets and the
quantification value read from the product XML. Code inspection confirmed
the offset is required for baseline ≥4 and fill DN is masked before conversion.
The released aggregate files do not retain the raw XML values or masked
rasters for independent pixel replay. The optical acquisition after the
13 March thermal target also makes these retrospective estimates.

References are the [USGS Landsat Surface Temperature product page](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature)
and the [Sentinel-2 Product Specification](https://sentiwiki.copernicus.eu/web/s2-documents).

## Validation and model comparison

Metrics are RMSE °C / MAE °C / R². All models share each split. Ridge uses
training-fold median imputation and default alpha 1. XGBoost uses 40 trees,
depth 4, learning rate 0.1, histogram splits and seed 42. The constrained
model uses non-increasing NDVI, estimated albedo and vegetation fraction.
No hyperparameter search was performed against these holdouts.

| Holdout | Ridge | Unconstrained XGBoost | Constrained XGBoost |
|---|---|---|---|
| Spatial | 2.711 / 2.115 / 0.527 | **2.373 / 1.724 / 0.638** | 3.566 / 2.982 / 0.182 |
| Temporal | 2.788 / 2.193 / 0.063 | **2.439 / 1.919 / 0.283** | 4.018 / 3.596 / −0.946 |
| Joint | 2.912 / 2.314 / −0.022 | **2.511 / 1.964 / 0.240** | 4.111 / 3.683 / −1.037 |

- **Spatial:** four folds over 90 projected 2.5 km × 2.5 km blocks.
  Every cell's five dates stay together. Each fold trains on 7,415–7,420
  rows and tests on 2,470–2,475 with zero shared grids.
- **Temporal:** train on 7,912 rows from the first four dates, evaluate on
  1,978 rows from 30 April. All 1,978 physical grid locations recur in both sets.
- **Joint:** earlier dates in training blocks only, 30 April in held-out
  blocks only. Each fold trains on 5,932–5,936 rows and tests on 494–495
  with zero shared grids. These folds share one test date.
- **Uncertainty:** the 90 geometric blocks are not demonstrated independent.
  Adjacent blocks may remain spatially correlated and only one date is held
  out temporally. The delivered model is refit on all rows, so no independent
  calibration partition applies to it. Interval coverage and width remain
  unavailable. No cross-city validation was performed.

The release's [report.json](../models/tapas_artifacts/real_data/219fd265a6c04c94ac0c3ba789518bad/report.json)
contains actual per-fold and per-date metrics, dates, counts and source hash.

## SHAP and persistence

Exact TreeSHAP runs on both real XGBoost variants. Global and city summaries
display mean absolute contributions. Sign fractions describe the contributions
relative to the fitted baseline. Per-grid and date results include feature
values, signed contributions, prediction, observed LST, residual and release ID.
The final model saw these reference rows. Cell residuals are fitted residuals.

The rerun used all five dates and all 1,978 cells. At 750 m there are 359
recurring, 102 occasional, 1,517 with no recurring hotspot detected and zero
insufficient cells. Recurrence requires ≥3 valid dates, ≥2 significant hot
dates and ≥50% significant-hot frequency. Gi* inference shuffles temperature
over each fixed observed neighbourhood graph, uses two-sided plus-one
permutation p-values and applies Benjamini–Hochberg at 5% by date and radius.
The 500 m and 1,000 m variants found 198 and 433 recurring cells, with Jaccard
overlap against 750 m of 0.552 and 0.821. Recurrence is radius-sensitive.

At 999 permutations the p-value floor is 0.001. For 1,978 tested cells BH
requires roughly 40 ranked p-values at that floor before the threshold
reaches 0.001. This limits inference for a few exceptional cells and provides
coarse tail resolution. The recurrence run kept the requested 5% threshold.

## Integration and reproduction

Observed LST, Gi*, Overview, Reliability and reports use the active Pune
release. Heat Drivers exposes real model metrics and SHAP only for Pune.
Planning reports retain the selected acquisition, model provenance and
available persistence or grid explanation. Cooling feasibility and causal
intervention effects remain outside the model's validation.

From the repository root, with the acquired files present:

```bash
conda activate tapas
python -m scripts.promote_pune_phase9
python -m models.tapas_train --mode real_data --rows-per-city 0 --validation spatial_block temporal_holdout joint_holdout
python -m models.tapas_persistence --city pune --permutations 999 --seed 42
python -m uvicorn api.main:app --host 127.0.0.1 --port 8019
```

In a second terminal:

```bash
TAPAS_API_TARGET=http://127.0.0.1:8019 npm --prefix frontend run dev -- --host 127.0.0.1 --port 5181
npm --prefix frontend run lint
npm --prefix frontend run build
node --test frontend/tests/*.test.mjs
```

Chrome verification used the fresh API and frontend ports for Pune date
switching, the persistence layer, real metrics, per-cell SHAP and Guwahati's
unavailable-model state. Python suite verification used the existing base
Conda environment because the `tapas` Starlette TestClient needs `httpx2`.

The unconstrained model's mean absolute TreeSHAP contributions in °C were
2.096 for estimated albedo, 1.419 for NDBI, 0.447 for vegetation fraction,
0.261 for NDWI, 0.085 for NDVI and 0.003 for water fraction. The constrained
variant assigned zero contribution to estimated albedo. These rankings reflect
the fitted models and cannot identify causal cooling effects.

Verification passed with 74 Python tests, five frontend tests, ESLint and the
production build. Vite warned about large output chunks.
