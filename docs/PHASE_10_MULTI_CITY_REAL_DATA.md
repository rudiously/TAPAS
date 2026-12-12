# TAPAS Phase 10 · Multi-city satellite data and AI

## Verified release status

Pune remains the only active QA-verified city and the only city with a real
model and SHAP. It has 9,890 observations from 1,978 grids on five dates.
The Phase 9 Pune model, persistence exports, and original C1 artifacts were retained.
All 20 registered cities remain selectable. Other existing data retain
their legacy or unavailable status.

New Delhi catalog discovery returned Landsat scenes. A live attempt reached
the Sentinel-2 raster read and was interrupted before publishing a complete
city release. A subsequent attempt hit the configured 45-second deadline.
A separate SAS endpoint probe returned HTTP 502, and an unsigned raster probe
returned HTTP 409 because the storage account requires authorization. There are
no new verified city releases from this run. The batch status file records
attempt failures and distinguishes unprocessed cities from successful ones.

| City | Verified observations | Persistent hotspots at 750 m | Real AI and SHAP |
|---|---:|---|---|
| Pune | 9,890 | 359 recurring, 102 occasional from five dates | Available |
| New Delhi | — | Unavailable on a new QA-verified release | Unavailable |
| Other 18 registered cities | — | Unavailable on a new QA-verified release | Unavailable |

Pune recurrence is sensitive to radius. The 500 m, 750 m and 1,000 m
counts are 198, 359 and 433. Across 999 permutations the p-value floor is
0.001. At 5% BH FDR and 1,978 cells, approximately 40 ordered p-values must
reach that floor for the floor itself to pass. Exported quality reports
record the floor and its rank threshold for each new analysis. The
statistical test relies on exchangeability under the permutation null.

## Acquisition and release

The batch processes one city at a time, using the existing 500 m grid,
Landsat QA mask and a common warm-season window. Each completed date has
a checkpoint with its observations and scene provenance. Resume reuses
those dates. An existing active QA-verified release is checked and skipped.
The state manifest tracks city attempts and errors. The retry limit and
exponential backoff apply per invocation. GDAL raster reads have connection
and read timeouts. The city attempt deadline adds a separate bound.

Sentinel-2 tiles from the same acquisition day are mosaicked on the common
sample grid. QA-valid pixels from the first usable tile take priority in
overlap, and remaining pixels may be filled by another clear tile. The
runner tries nearby acquisition days and records the selected mosaic's
scene IDs, date offsets and valid sample fractions. Uncovered pixels
remain missing. Optical coverage is measured separately from grid-level
Landsat observation coverage. The earliest possible activation requires
three dates meeting the existing 50% grid and 30-cell thresholds, with
at least 50% valid thermal samples in each retained cell.

Each city quality report includes the study extent, projected grid, date
counts, duplicate count, scene and asset metadata, coverage, QA flags,
predictor source declarations, missing percentages, target stats and
training eligibility. The model gate still requires two verified predictors
with at least 30 qualifying rows. The catalog exposes the Landsat ST_QA
raster as the `qa` asset on the inspected Landsat product. The path is
recorded where available. ST_QA is not used to filter temperatures or
construct observation intervals.

A candidate gets a separate release directory. Daily and persistence
results are generated before replacing the city's active registry entry.
Other cities and legacy source files stay in place. The observation cache
holds at most two recent releases and invalidates by file version.

## Training and model scope

The existing trainer supports named city releases and a pooled release.
Each scope has a separate artifact and pointer. The serving API prefers a
city-specific release, then its existing Phase 9 release where applicable,
then a pooled release that includes that city. Real-data mode never falls
back to synthetic data. The explorer and planning report expose model scope
and scientific provenance.

All models use verified predictors and identical fold partitions. Pooled
spatial splits group repeated observations by city and grid. Pooled temporal
and joint holdouts use the latest global acquisition date and keep later
observations out of training. Per-city metrics are present where evaluations
include the city. For pooled splits with enough same-city training rows, the
trainer reports pooled and city-only scores on the same test rows. The
leave-one-city-out evaluation excludes that city's rows entirely from fitting.

The pooled command rejected the current registry because only one city
has eligible data. No cross-city metrics or new SHAP were published.
Pune's existing unconstrained XGBoost RMSE remains 2.373°C spatial,
2.439°C temporal and 2.511°C joint. There is no calibrated uncertainty
release. Cooling and optimisation remain assumption-based.

## Reproduce on macOS

From the project root with the `tapas` environment and network access:

```bash
conda activate tapas
python -m pipeline.tapas_batch --dates 5 --attempts 2 --city-timeout 900 --retry-failed --activate
```

Omit `--cities` for the entire 20-city registry. Use
`--cities new_delhi mumbai bengaluru` for a limited first pass.
Run one batch process at a time. Adding `--retry-failed` resumes earlier
failures. The output status is `data/real/batch_status.json`.

After an additional city passes activation, train its own model and run
pooled training:

```bash
python -m models.tapas_train --mode real_data --scope new_delhi --rows-per-city 0 --validation spatial_block temporal_holdout joint_holdout
python -m models.tapas_train --mode real_data --scope pooled --rows-per-city 0 --validation spatial_block temporal_holdout joint_holdout leave_one_city_out
```

Use the actual eligible city ID in the first command. Chrome verified the
Overview's QA and model coverage totals, switching between Pune and
Guwahati, Pune's acquisition list and Guwahati's unavailable real-model
state. A fresh FastAPI instance served the verified coverage response.

Verification passed with 76 Python tests, five frontend tests, ESLint and
the production build. The six original C1 artifact checksums matched.
