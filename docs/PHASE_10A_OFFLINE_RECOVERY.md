# TAPAS Phase 10A · Offline Delhi recovery

Delhi's four saved checkpoint pairs were readable and passed validation.
The active registry now contains 42,442 QA-masked observations across Pune
and Delhi. All 20 registered cities remain selectable. Recovery used local
GeoParquet and JSON files and made no satellite requests. Legacy Delhi data
and the Phase 9 Pune release were retained. All six original C1 artifact
checksums matched the pre-change baseline.

## Checkpoint and hotspot results

| Delhi acquisition | Valid 500 m cells | Grid coverage | Daily Gi* BH hot / cold cells | Hot clusters |
|---|---:|---:|---:|---:|
| 14 April 2026 | 6,265 | 60.81% | 1,259 / 1,157 | 19 |
| 15 April 2026 | 10,302 | 100.00% | 1,711 / 1,649 | 40 |
| 22 April 2026 | 5,683 | 55.16% | 1,112 / 999 | 23 |
| 23 April 2026 | 10,302 | 100.00% | 1,752 / 1,616 | 35 |

The verified total is **32,552 grid-date observations** across 10,302
unique EPSG:32643 cells. There were zero duplicate grid-date keys.
Every polygon matched its registered 500 m grid cell. The recovery manifest
under `data/real/new_delhi/offline_798587c4eea0288e/quality.json` records
SHA-256 digests for all four checkpoint Parquets, Landsat and Sentinel-2
scene IDs, quality checks, and date offsets. The previous interrupted-attempt
status was replaced with a verified offline-recovery record.

Minimum and mean thermal sample coverage were 52.25% and 99.92% among
retained rows. Mean optical sample coverage was 99.29%, including rows
with zero optical coverage. All six optical predictors were available on
32,480 rows. Seventy-two rows lacked all six predictors and contributed
only to observation and hotspot outputs. Observed thermal minimum, mean
and maximum were 29.92°C, 43.72°C and 54.20°C. The stored QA fields and asset
metadata passed inspection. Independent raw-pixel replay and ST_QA filtering
remain outside this offline recovery.

Sample coverage measures valid thermal pixels within each retained cell.
The table reports the share of the full Delhi study grid with observations on each date.

Persistence used 999 seeded permutations, with a two-sided plus-one
p-value and Benjamini–Hochberg correction at 5% separately by date and radius.
Missing observations were excluded from the recurrence denominator.
At 750 m there were **1,342 recurring hotspots**, 223 occasional hotspots,
4,701 cells with no recurring hotspot detected and 4,036 cells with fewer
than three valid dates. The recurring count was 613 at 500 m and 1,674
at 1,000 m. Jaccard overlap against 750 m was 0.456 and 0.794, respectively.
At the largest date sample of 10,302 cells, the 0.001 p-value floor equals
the BH threshold at approximately rank 207. Local recurrence is
radius-sensitive and time-window-specific.

## Model experiments

The existing Pune-only release was reused. Delhi-only models trained on
32,480 eligible rows and pooled models on 42,370. Metrics below are
RMSE °C / MAE °C / R². Models used identical partitions within each experiment.

| Training scope and validation | Ridge | Unconstrained XGBoost | Constrained XGBoost |
|---|---:|---:|---:|
| Pune spatial | 2.711 / 2.115 / 0.527 | 2.373 / 1.724 / 0.638 | 3.566 / 2.982 / 0.182 |
| Pune temporal | 2.788 / 2.193 / 0.063 | 2.439 / 1.919 / 0.283 | 4.018 / 3.596 / −0.946 |
| Pune joint | 2.912 / 2.314 / −0.022 | 2.511 / 1.964 / 0.240 | 4.111 / 3.683 / −1.037 |
| Delhi spatial | 1.611 / 1.233 / 0.655 | 1.520 / 1.175 / 0.692 | 1.607 / 1.229 / 0.656 |
| Delhi temporal | 1.583 / 1.151 / 0.571 | 1.462 / 1.107 / 0.634 | 1.539 / 1.152 / 0.595 |
| Delhi joint | 1.590 / 1.153 / 0.568 | 1.490 / 1.126 / 0.620 | 1.563 / 1.156 / 0.582 |
| Pooled spatial | 2.086 / 1.566 / 0.537 | 1.959 / 1.451 / 0.591 | 2.279 / 1.717 / 0.447 |
| Pooled temporal | 2.017 / 1.501 / 0.379 | 1.875 / 1.339 / 0.464 | 2.176 / 1.714 / 0.277 |
| Pooled joint | 2.018 / 1.505 / 0.378 | 1.902 / 1.362 / 0.448 | 2.200 / 1.723 / 0.262 |
| Pune → Delhi | 2.713 / 2.153 / 0.020 | 2.959 / 2.487 / −0.166 | 2.029 / 1.576 / 0.452 |
| Delhi → Pune | 3.339 / 2.807 / 0.282 | 3.519 / 2.995 / 0.203 | 3.781 / 3.307 / 0.080 |

Spatial and joint validation use projected 2.5 km blocks and group repeated
grid cells. Temporal-only evaluation can revisit training locations. Delhi's
22 April rows were purged from temporal training because they use Sentinel-2
tiles shared with the 23 April test date. The pooled temporal evaluation used
a common 23 April cutoff, 24,407 earlier training rows after purging and
12,280 test rows from 23 April in Delhi and 30 April in Pune. Joint folds
also withhold spatial blocks. Pooled and city-only predictions on matched
test rows are reported inside the pooled artifact. Transfer folds test one
entire city at a time. Their performance describes these two cities and
acquisition periods.

Delhi's unconstrained SHAP mean absolute importance was led by NDBI
(1.318°C), estimated albedo (0.382°C) and vegetation fraction (0.338°C).
The pooled model's leading features were NDBI (1.362°C), estimated albedo
(0.867°C) and NDWI (0.265°C). City selection serves the city-specific
model when available. The real Delhi SHAP response was verified against an
observed grid row. SHAP describes fitted predictions. Independently
calibrated uncertainty remains unavailable. Cooling and optimisation remain
assumption-based.

- Delhi release `4d8e1988ece041b8bad12f1949d1b96c`
- Pooled release `0c36e109309f458589c4604238869551`
- Preserved Pune release `219fd265a6c04c94ac0c3ba789518bad`

## Storage and safe cleanup

Free space was 296 MiB before recovery and 182 MiB at the final check after
recovery, builds and browser checks. The four required JSON/Parquet pairs
occupy 2.5 MiB. The recovered release including all hotspot exports uses
34 MiB. New model releases together use under 1 MiB. Budget about 50 MiB
for persistent output and retain additional temporary-write headroom.
The activation command requires 192 MiB free as a safety margin.
The repository scan found no acquisition GeoTIFF or JP2 cache.

Retain the checkpoint pairs, the recovered release, both active scientific
city releases, and the original and new model artifacts. The 5.6 MiB
legacy Delhi hotspot directory is retained for rollback. No files were
deleted. If more space is needed, review the 193 MiB pip cache first and
use the browser's cached-files clearing controls if desired. The audited
Google cache directory was about 1.6 GiB. Avoid clearing passwords or site
data. This optional cleanup does not touch TAPAS scientific files.

## Offline reproduction

```bash
conda activate tapas
python -m scripts.recover_delhi
python -m scripts.recover_delhi --activate
python -m models.tapas_train --mode real_data --scope new_delhi --rows-per-city 0 --validation spatial_block temporal_holdout joint_holdout
python -m models.tapas_train --mode real_data --scope pooled --rows-per-city 0 --validation spatial_block temporal_holdout joint_holdout leave_one_city_out
```

Chrome verified switching Delhi dates, partial coverage labelling, the
four-date Delhi persistence layer, Delhi real metrics and SHAP importance,
and Pune's real metrics. Local API verification confirmed both scientific
city releases and 20 city selections.

Verification passed with 77 Python tests, five frontend tests, ESLint and
the Vite production build.
