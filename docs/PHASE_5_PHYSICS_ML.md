# TAPAS Phase 5 · Physics-constrained ML and AI Heat Drivers

Phase 5 replaces the historical training entry point with an explicit-mode
trainer that writes separate, versioned releases. Existing C1 models, scaler,
metrics and SHAP files remain byte-identical. Satellite maps and Gi* remain
usable independently of either model. No real model trained in this release.

## Modes and data policy

| Mode | Current coverage | Interpretation |
|---|---:|---|
| Observed data | Landsat in 19 cities and Gi* in 15 | Satellite observations and spatial statistics |
| Synthetic demo | Phase 5 release covering 20 cities | Training, validation and SHAP from synthetic C1 data |
| Real data | 0 cities | Unavailable until verified predictors and pixel-QA-verified observed targets are available |

The real loader uses the Phase 1 eligibility and training checks. It accepts
only the city's declared release inside its real-data directory. It also
requires a true pixel-QA flag, a verified source entry for each real predictor
under `verified_predictor_sources`, and at least 30 rows per city with two
finite, approved predictor values. The source entry needs a nonempty `source`
and `verified: true`. This metadata must reflect a genuine verification
process. An altered eligibility flag alone cannot pass a legacy or synthetic
dataset through the Phase 1 loader. No missing predictor is invented.

The legacy records still lack data and provenance needed by the real model.
`pystac_client`, `planetary_computer` and `rasterio` were absent in this
workspace, and earlier networking checks blocked live ingestion. This phase
made no new download or install attempts.

## Models and preprocessing

The experiment compares Ridge regression, unconstrained XGBoost and
physics-constrained XGBoost. A fresh Ridge pipeline median-imputes only
from each training fold. Both tree models use native missing-value handling.
They receive the same ordered feature columns and use no scaling. A final
tree fit uses all eligible training rows only after the evaluations finish.
XGBoost used 40 trees, depth 4, learning rate 0.1, histogram tree construction
and seed 42 in this run.

Predictor allowlists exclude raw LST, LST anomalies, tier labels, hotspot
statistics, identifiers, dates and coordinates. Coordinates are used only to
assign validation groups. Included feature families cover vegetation and
built-up indices, surface fractions, urban form and meteorology. The
[release report](../models/tapas_artifacts/synthetic_demo/cb8a92dc766348a7a84550b7668ddea9/report.json)
contains all feature definitions and exact feature and constraint order.
The matching vectors in the manifest and model fit are assembled by iterating
over that order and using zero for an unconstrained predictor.

| Feature | Default monotonic direction |
|---|---|
| Mean NDVI | Non-increasing |
| Vegetation fraction | Non-increasing |
| Estimated surface albedo | Non-increasing when available |
| Impervious fraction | Non-decreasing |
| Remaining predictors | Unconstrained |

The constraints describe the conditional fitted response to one input with
other inputs held fixed. They are modelling assumptions, and correlated
features and local context can limit their physical interpretation.
The demo dataset has no albedo column, so no albedo constraint was applied
in the measured run.

## Validation and measured results

The demo used 120 deterministically sampled grid locations per city for
**2,400 synthetic rows across 20 cities**. The three model families received
identical splits. RMSE, MAE and R² below are pooled over held-out predictions.
The report also provides per-city metrics and actual train/test counts and
dates per fold.

| Validation | Model | RMSE °C | MAE °C | R² |
|---|---|---:|---:|---:|
| Spatial block CV, 4 folds | Ridge | 1.860 | 1.473 | 0.836 |
| Spatial block CV, 4 folds | Unconstrained XGBoost | 1.853 | 1.458 | 0.837 |
| Spatial block CV, 4 folds | Physics-constrained XGBoost | 1.847 | 1.454 | 0.838 |
| Leave-one-city-out, 20 folds | Ridge | 1.991 | 1.584 | 0.812 |
| Leave-one-city-out, 20 folds | Unconstrained XGBoost | 2.100 | 1.668 | 0.791 |
| Leave-one-city-out, 20 folds | Physics-constrained XGBoost | 2.100 | 1.669 | 0.791 |

Spatial CV groups city-local projected cell centroids into 2.5 km square
blocks and keeps each repeated city/grid ID in its assigned block. Nearby
cells on opposite block boundaries can still be correlated. Leave-one-city-out
holds out one entire city at a time. Temporal holdout reserves the newest
approximately 20% of distinct valid acquisition dates and trains exclusively
on earlier dates. It allows repeated sites across periods because it measures
temporal transfer on the supplied footprint. It was **unavailable** in this
run because the synthetic data has no recorded acquisition dates.
Metrics describe synthetic behaviour only. The real-data run exited before
model fitting and has no metrics or predictions.

## Explainability and reliability

Global and by-city importance use mean absolute exact TreeSHAP over the
fitted model's reference rows. On-demand explanations use the selected model
and original compatible finite inputs in the training feature order.
Each release records data sources and SHA-256 fingerprints. City/grid
lookups refuse stale or incompatible input snapshots and require a date if
multiple acquisition rows match. The response supplies the model bias,
all signed contributions and their associated input values. For example,
the synthetic constrained prediction for Pune `cell_0000` was **35.204°C**
with a **40.323°C** model baseline and a **−2.686°C** air-temperature feature
contribution. Feature contributions describe the model's prediction rather
than causal heat effects. The historical C1 explanation routes remain
available with a synthetic-demo notice.

The reliability response includes city-specific coverage, model mode,
provenance, features, validation availability and uncertainty status.
Spatial split conformal calibration is prepared using a finite-sample
quantile of held-out block maximum absolute residuals. Before deployment it
requires independent, eligible calibration blocks and a defensible block
exchangeability assumption. The API currently reports uncertainty unavailable
for every city and emits no intervals or confidence values.

## API and dashboard

| GET endpoint | Response |
|---|---|
| `/api/v1/ml/status?city=pune&mode=real_data` | City coverage, mode availability, validation, provenance and missing requirements |
| `/api/v1/ml/metrics?city=pune&mode=synthetic_demo` | Comparison, folds, feature contract and training provenance |
| `/api/v1/ml/drivers?city=pune&mode=synthetic_demo&variant=constrained` | Global and city-specific SHAP importance |
| `/api/v1/ml/explain?city=pune&mode=synthetic_demo&grid_id=cell_0000` | Full cell explanation for the selected model or explicit unavailability |

The AI Heat Drivers dashboard keeps the existing global city selector and adds
observed, real and synthetic-demo choices. The observed default reports
availability without a model chart. The synthetic mode displays the required
notice, measured model comparison, global and city importance, and cell
explanations. Real mode lists the missing eligibility requirements.

## Reproduce and verify

```bash
python -m models.tapas_train --mode synthetic_demo --rows-per-city 120 --trees 40 --block-m 2500 --seed 42
python -m models.tapas_train --mode real_data
python -m unittest discover -s tests -p 'test_tapas*.py' -v
python -m uvicorn api.main:app --reload
npm --prefix frontend run dev
```

The real-data command currently exits with code 2 and a structured eligibility
report. The original `models.train_hotspot` entry point accepts the same
explicit options. The trainer publishes separate artifacts under
`models/tapas_artifacts/<mode>/<run_id>/`, with a mode-specific latest pointer.

The complete suite passed **61 tests**, including **11 Phase 5 tests** for
fold preprocessing, leakage protection, splits, eligibility, monotonic order,
SHAP, uncertainty and API validation across all 20 cities. Artifact SHA-256
checks confirmed all six original C1 files were unchanged. The updated
Drivers view passed JSX transpilation. Full Vite build and browser validation
remain blocked because the frontend dependencies are absent.

[XGBoost contribution prediction API](https://xgboost.readthedocs.io/en/stable/python/python_api.html)
