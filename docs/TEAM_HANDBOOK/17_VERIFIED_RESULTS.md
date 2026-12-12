# Verified data coverage, results and achievements

The active registry contains **20 cities**, **19 with bundled observations**, and **15 eligible for hotspot analysis** under their declared quality scope. Direct Parquet reads confirmed **42,442 QA-masked grid-date rows**, 12,280 city-scoped grids, and zero duplicate grid-date records in both active verified releases. Some legacy summaries also contain observations. The 42,442 total refers to QA-masked Pune and Delhi records only.

| City | Active status | Rows | Unique observed grids | Listed dates | Reported grid coverage % | Hotspots eligible | Real ML eligible |
| --- | --- | --- | --- | --- | --- | --- | --- |
| New Delhi | real_data_qa_verified | 32552 | 10302 | 4 | 78.99 | Yes | Yes |
| Mumbai | insufficient_observation_coverage | 33 | 33 | 1 | 0.85 | No | No |
| Bengaluru | legacy_satellite_qa_unverified | 4225 | 4225 | 1 | 100.00 | Yes | No |
| Chennai | legacy_satellite_qa_unverified | 2774 | 2774 | 1 | 100.00 | Yes | No |
| Kolkata | legacy_satellite_qa_unverified | 1845 | 1845 | 1 | 100.00 | Yes | No |
| Hyderabad | legacy_satellite_qa_unverified | 4290 | 4290 | 1 | 100.00 | Yes | No |
| Pune | real_data_qa_verified | 9890 | 1978 | 5 | 100.00 | Yes | Yes |
| Ahmedabad | legacy_satellite_qa_unverified | 2258 | 2258 | 1 | 98.69 | Yes | No |
| Jaipur | insufficient_observation_coverage | 634 | 634 | 1 | 35.22 | No | No |
| Lucknow | insufficient_observation_coverage | 112 | 112 | 1 | 6.22 | No | No |
| Surat | legacy_satellite_qa_unverified | 1892 | 1892 | 1 | 100.00 | Yes | No |
| Kochi | legacy_satellite_qa_unverified | 1980 | 1980 | 1 | 100.00 | Yes | No |
| Chandigarh | legacy_satellite_qa_unverified | 986 | 986 | 1 | 100.00 | Yes | No |
| Nagpur | legacy_satellite_qa_unverified | 2596 | 2596 | 1 | 100.00 | Yes | No |
| Patna | legacy_satellite_qa_unverified | 2343 | 2343 | 1 | 100.00 | Yes | No |
| Bhopal | legacy_satellite_qa_unverified | 2346 | 2346 | 1 | 100.00 | Yes | No |
| Visakhapatnam | legacy_satellite_qa_unverified | 2385 | 2385 | 1 | 100.00 | Yes | No |
| Guwahati | insufficient_observation_coverage | 0 | 0 | 1 | 0.00 | No | No |
| Vijayawada | insufficient_observation_coverage | 163 | 163 | 1 | 10.53 | No | No |
| Coimbatore | legacy_satellite_qa_unverified | 1938 | 1938 | 1 | 100.00 | Yes | No |

## Pune

Release `data/real/pune/pune_500m/observations.parquet` uses EPSG:32643 and a 500 m grid. The six optical predictors each have 0.000% missing values according to the active declaration. Zero duplicate records were confirmed by direct read. Counts below use daily artifacts and daily grid coverage. Daily Gi* significance and permutation recurrence use different tests.

| Date | Rows | Grid coverage % | Mean °C | Max °C | FDR hot | FDR cold | Clusters |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-03-05 | 1978 | 100.00 | 40.711 | 48.744 | 358 | 336 | 8 |
| 2026-03-13 | 1978 | 100.00 | 42.517 | 50.488 | 383 | 379 | 10 |
| 2026-03-21 | 1978 | 100.00 | 41.160 | 50.287 | 357 | 348 | 9 |
| 2026-04-14 | 1978 | 100.00 | 47.324 | 58.033 | 369 | 407 | 9 |
| 2026-04-30 | 1978 | 100.00 | 46.071 | 54.135 | 346 | 347 | 14 |

| Recurrence class | Cells |
| --- | --- |
| no_recurring_hotspot_detected | 1517 |
| recurring_hotspot | 359 |
| occasional_hotspot | 102 |

| Radius m | Recurring cells | Jaccard vs 750 m |
| --- | --- | --- |
| 500 | 198 | 0.552 |
| 750 | 359 | 1.000 |
| 1000 | 433 | 0.821 |

Sources: `data/real/pune/hotspots/hotspot_stats.json` and `data/real/pune/persistence/quality.json`.

## New Delhi

Release `data/real/new_delhi/offline_798587c4eea0288e/observations.parquet` uses EPSG:32643 and a 500 m grid. The six optical predictors each have 0.221% missing values according to the active declaration. Zero duplicate records were confirmed by direct read. Counts below use daily artifacts and daily grid coverage. Daily Gi* significance and permutation recurrence use different tests.

| Date | Rows | Grid coverage % | Mean °C | Max °C | FDR hot | FDR cold | Clusters |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-04-14 | 6265 | 60.81 | 41.455 | 50.897 | 1259 | 1157 | 19 |
| 2026-04-15 | 10302 | 100.00 | 43.881 | 54.202 | 1711 | 1649 | 40 |
| 2026-04-22 | 5683 | 55.16 | 44.397 | 53.997 | 1112 | 999 | 23 |
| 2026-04-23 | 10302 | 100.00 | 44.550 | 52.678 | 1752 | 1616 | 35 |

| Recurrence class | Cells |
| --- | --- |
| no_recurring_hotspot_detected | 4701 |
| insufficient_observations | 4036 |
| recurring_hotspot | 1342 |
| occasional_hotspot | 223 |

| Radius m | Recurring cells | Jaccard vs 750 m |
| --- | --- | --- |
| 500 | 613 | 0.456 |
| 750 | 1342 | 1.000 |
| 1000 | 1674 | 0.794 |

Sources: `data/real/new_delhi/offline_798587c4eea0288e/hotspots/hotspot_stats.json` and `data/real/new_delhi/offline_798587c4eea0288e/persistence/quality.json`.

## Real-data model results

Scores below come from manifest-selected reports. Lower RMSE and MAE and larger R² are preferred within an equivalent split. The Delhi training gate excludes 72 rows without sufficient optical predictors. All models in a split share evaluation partitions.

### Pune

Training rows: 9,890. Training grids: 1,978. Manifest-selected report: `models/tapas_artifacts/real_data/219fd265a6c04c94ac0c3ba789518bad/report.json`.

| Validation | Variant | Evaluation rows | RMSE °C | MAE °C | R² |
| --- | --- | --- | --- | --- | --- |
| spatial_block | ridge | 9890 | 2.711 | 2.115 | 0.527 |
| spatial_block | unconstrained | 9890 | 2.373 | 1.724 | 0.638 |
| spatial_block | constrained | 9890 | 3.566 | 2.982 | 0.182 |
| temporal_holdout | ridge | 1978 | 2.788 | 2.193 | 0.063 |
| temporal_holdout | unconstrained | 1978 | 2.439 | 1.919 | 0.283 |
| temporal_holdout | constrained | 1978 | 4.018 | 3.596 | -0.946 |
| joint_holdout | ridge | 1978 | 2.912 | 2.314 | -0.022 |
| joint_holdout | unconstrained | 1978 | 2.511 | 1.964 | 0.240 |
| joint_holdout | constrained | 1978 | 4.111 | 3.683 | -1.037 |

- spatial_block: lowest aggregate RMSE was unconstrained (2.373°C).

- temporal_holdout: lowest aggregate RMSE was unconstrained (2.439°C).

- joint_holdout: lowest aggregate RMSE was unconstrained (2.511°C).


| Model | Feature | Mean absolute SHAP °C |
| --- | --- | --- |
| unconstrained | estimated_albedo | 2.096 |
| unconstrained | ndbi_mean | 1.419 |
| unconstrained | frac_vegetation | 0.447 |
| unconstrained | ndwi_mean | 0.261 |
| unconstrained | ndvi_mean | 0.085 |
| unconstrained | frac_water | 0.003 |
| constrained | ndbi_mean | 1.005 |
| constrained | ndvi_mean | 0.499 |
| constrained | ndwi_mean | 0.474 |
| constrained | frac_water | 0.207 |
| constrained | frac_vegetation | 0.001 |
| constrained | estimated_albedo | 0.000 |

### New Delhi

Training rows: 32,480. Training grids: 10,302. Manifest-selected report: `models/tapas_artifacts/real_data/new_delhi/4d8e1988ece041b8bad12f1949d1b96c/report.json`.

| Validation | Variant | Evaluation rows | RMSE °C | MAE °C | R² |
| --- | --- | --- | --- | --- | --- |
| spatial_block | ridge | 32480 | 1.611 | 1.233 | 0.655 |
| spatial_block | unconstrained | 32480 | 1.520 | 1.175 | 0.692 |
| spatial_block | constrained | 32480 | 1.607 | 1.229 | 0.656 |
| temporal_holdout | ridge | 10302 | 1.583 | 1.151 | 0.571 |
| temporal_holdout | unconstrained | 10302 | 1.462 | 1.107 | 0.634 |
| temporal_holdout | constrained | 10302 | 1.539 | 1.152 | 0.595 |
| joint_holdout | ridge | 10302 | 1.590 | 1.153 | 0.568 |
| joint_holdout | unconstrained | 10302 | 1.490 | 1.126 | 0.620 |
| joint_holdout | constrained | 10302 | 1.563 | 1.156 | 0.582 |

- spatial_block: lowest aggregate RMSE was unconstrained (1.520°C).

- temporal_holdout: lowest aggregate RMSE was unconstrained (1.462°C).

- joint_holdout: lowest aggregate RMSE was unconstrained (1.490°C).


| Model | Feature | Mean absolute SHAP °C |
| --- | --- | --- |
| unconstrained | ndbi_mean | 1.318 |
| unconstrained | estimated_albedo | 0.382 |
| unconstrained | frac_vegetation | 0.338 |
| unconstrained | ndwi_mean | 0.248 |
| unconstrained | frac_water | 0.076 |
| unconstrained | ndvi_mean | 0.049 |
| constrained | ndbi_mean | 1.233 |
| constrained | frac_vegetation | 0.479 |
| constrained | ndwi_mean | 0.322 |
| constrained | ndvi_mean | 0.150 |
| constrained | frac_water | 0.127 |
| constrained | estimated_albedo | 0.000 |

### Pooled

Training rows: 42,370. Training grids: 12,280. Manifest-selected report: `models/tapas_artifacts/real_data/pooled/0c36e109309f458589c4604238869551/report.json`.

| Validation | Variant | Evaluation rows | RMSE °C | MAE °C | R² |
| --- | --- | --- | --- | --- | --- |
| spatial_block | ridge | 42370 | 2.086 | 1.566 | 0.537 |
| spatial_block | unconstrained | 42370 | 1.959 | 1.451 | 0.591 |
| spatial_block | constrained | 42370 | 2.279 | 1.717 | 0.447 |
| temporal_holdout | ridge | 12280 | 2.017 | 1.501 | 0.379 |
| temporal_holdout | unconstrained | 12280 | 1.875 | 1.339 | 0.464 |
| temporal_holdout | constrained | 12280 | 2.176 | 1.714 | 0.277 |
| joint_holdout | ridge | 12280 | 2.018 | 1.505 | 0.378 |
| joint_holdout | unconstrained | 12280 | 1.902 | 1.362 | 0.448 |
| joint_holdout | constrained | 12280 | 2.200 | 1.723 | 0.262 |
| leave_one_city_out | ridge | 42370 | 2.871 | 2.306 | 0.122 |
| leave_one_city_out | unconstrained | 42370 | 3.099 | 2.605 | -0.023 |
| leave_one_city_out | constrained | 42370 | 2.548 | 1.980 | 0.308 |

- spatial_block: lowest aggregate RMSE was unconstrained (1.959°C).

- temporal_holdout: lowest aggregate RMSE was unconstrained (1.875°C).

- joint_holdout: lowest aggregate RMSE was unconstrained (1.902°C).

- leave_one_city_out: lowest aggregate RMSE was constrained (2.548°C).


| Held-out city | Variant | Evaluation rows | RMSE °C | MAE °C | R² |
| --- | --- | --- | --- | --- | --- |
| new_delhi | ridge | 32480 | 2.713 | 2.153 | 0.020 |
| pune | ridge | 9890 | 3.339 | 2.807 | 0.282 |
| new_delhi | unconstrained | 32480 | 2.959 | 2.487 | -0.166 |
| pune | unconstrained | 9890 | 3.519 | 2.995 | 0.203 |
| new_delhi | constrained | 32480 | 2.029 | 1.576 | 0.452 |
| pune | constrained | 9890 | 3.781 | 3.307 | 0.080 |


| Model | Feature | Mean absolute SHAP °C |
| --- | --- | --- |
| unconstrained | ndbi_mean | 1.362 |
| unconstrained | estimated_albedo | 0.867 |
| unconstrained | ndwi_mean | 0.265 |
| unconstrained | frac_vegetation | 0.106 |
| unconstrained | ndvi_mean | 0.063 |
| unconstrained | frac_water | 0.052 |
| constrained | ndbi_mean | 1.356 |
| constrained | ndwi_mean | 0.306 |
| constrained | ndvi_mean | 0.206 |
| constrained | frac_water | 0.155 |
| constrained | frac_vegetation | 0.061 |
| constrained | estimated_albedo | 0.000 |

## Planning and verification status

Cooling and portfolio requests are implemented for user-supplied assumptions. Selected Pune and Delhi grids have local infrastructure caches. Data-supported cooling checks require additional verified physical inputs. The evidence does not establish verified site cooling or calibrated prediction intervals.

The documentation audit reran six frontend tests and ESLint successfully. Python unittest discovery reported 24 test entries with six errors from missing `httpx2` in Starlette TestClient imports. The Phase 11 notes record a historical 79-test Python pass, five frontend tests, lint and a build. The prior redesign run recorded six passing frontend tests, ESLint and a Vite build with a bundle-size warning. No new build, dependencies, training or satellite acquisition were performed for the handbook.
