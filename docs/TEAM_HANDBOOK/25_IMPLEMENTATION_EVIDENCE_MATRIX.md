# Implementation evidence and audit scope

The evidence table separates a feature being present from a scientific claim being validated. Repository-native identifiers are included so reviewers can follow the implementation.

| Claim | Status | Evidence scope | Trace |
| --- | --- | --- | --- |
| Active satellite release | IMPLEMENTED AND VERIFIED | Parquet direct read, active registry, QA code | pipeline/tapas_real.py:landsat_celsius,live_observations; data/real/city_data_status.json |
| Legacy satellite summaries | IMPLEMENTED BUT NOT FULLY VALIDATED | Bundled summaries without independent pixel QA audit | pipeline/tapas_real.py:legacy_observations |
| Gi* and recurring heat | IMPLEMENTED AND VERIFIED | Date stats, Parquet case and recurrence manifests | models/tapas_hotspots.py:analyze_date; models/tapas_persistence.py:recurrence |
| Six-feature real ML and SHAP | IMPLEMENTED AND VERIFIED | Selected reports, importance and live local inference | models/tapas_train.py:make_model,tree_shap; models/tapas_reliability.py:explain_cell |
| OSM candidate limits | IMPLEMENTED BUT NOT FULLY VALIDATED | Small local synthetic-free caches and mapped evidence | models/tapas_inventory.py:evidence; scripts/acquire_hotspot_osm.py |
| Cooling and optimizer | ASSUMPTION-BASED SIMULATION | Physical and resource calculation source; earlier browser workflow | models/tapas_cooling.py:record_effect; models/tapas_optimizer.py:optimize |
| Historical demo | SYNTHETIC DEMONSTRATION | Separate training and serving modes | pipeline/generate_synthetic.py; models/tapas_train.py:demo_city_data |
| Expanded verified predictors | PLANNED / FUTURE WORK | Unavailable in real training artifacts | pipeline/tapas_real.py:PREDICTOR_RANGES |
| PINNs and coupled site climate | NOT IMPLEMENTED | Tree model and reduced calculator are the active methods | models/tapas_train.py:make_model; models/tapas_cooling.py:record_effect |
| Guaranteed field cooling | UNVERIFIED | No controlled field study in active evidence | docs/PHASE_11_INTERVENTION_FEASIBILITY.md |
| Production hosting health | UNVERIFIED | Deployment configuration shows startup only | nixpacks.toml |

## Discrepancies to explain

- The active registry supersedes early availability snapshots. Twenty selectable cities, QA-verified city counts and real-model coverage are different quantities.
- Delhi has 32,552 observed rows and 32,480 model-eligible rows. Pune's 9,890 appear in both counts. Historical snapshots can describe checkpoints rather than active releases.
- The satellite requirements comment describes the legacy acquisition path. The active acquisition module also imports catalog and signing libraries. `ST_QA` asset names are included in provenance discovery. `acquisition_frame` uses `QA_PIXEL` and DN validation, so a quantitative ST_QA mask is not confirmed.
- Historical Sentinel, ERA5, ECOSTRESS and C1 code does not establish that those sources supplied all current model inputs. The active predictors are optical Sentinel-derived features.
- C1 scenario prediction via feature edits and the TAPAS surface-energy simulator are separate engines. The active simulator withholds mixed-measure aggregate temperature change. The optimizer uses an explicit independence assumption for mixed portfolios.
- Phase 11 records historical test results. The current documented audit encountered a TestClient dependency failure. The present packaging files do not list `httpx2` in the developer extras.
- Remove claims of nation-wide generalization, verified physical cooling, causal heat drivers, a calibrated confidence score, guaranteed optimal siting, 30 m independent thermal detail, or live satellite refresh from slides unless new evidence supports them.

## Source inventory

Python module and symbol index, collected by parsing source in the API, model, pipeline, scripts and tests directories. The core implementation and artifacts received detailed checks. This inventory is a navigation aid and does not imply line-by-line validation of each historical helper.

| Python source | Top-level symbols |
| --- | --- |
| `api/__init__.py` | Module configuration or package marker |
| `api/deps.py` | get_city_id |
| `api/main.py` | get_cities, get_overview, get_validation, health_check |
| `api/routers/__init__.py` | Module configuration or package marker |
| `api/routers/drivers.py` | get_drivers, get_hotspot_drivers |
| `api/routers/grid.py` | get_grid, get_grid_stats |
| `api/routers/hotspots.py` | get_hotspots, _phase1_info, get_gi_star_stats, get_gi_star_map, get_observed_map, get_persistence |
| `api/routers/ml.py` | status, metrics, drivers, explain |
| `api/routers/optimization.py` | configuration, run |
| `api/routers/planning.py` | availability, verified_predictors, observed_summary, observed_overview, city_reliability, Selection, ScenarioRecord, OptimizationRecord, ReportRequest, allocation_csv, planning_report, generate_report |
| `api/routers/scenarios.py` | simulate_scenario, get_presets, get_tapas_interventions, get_tapas_feasibility, run_tapas_simulation, get_priority, get_mapped_grids |
| `api/schemas.py` | GridCellProperties, CityStats, HotspotCluster, HotspotResponse, FeatureImportance, ShapValue, CellExplanation, DriversResponse, InterventionInput, ScenarioRequest, ScenarioSummary, CellResult, ScenarioResponse, PresetScenario, OverviewResponse |
| `models/__init__.py` | Module configuration or package marker |
| `models/explain.py` | _load_shap_df, get_global_importance, get_cell_explanation, get_top_drivers_for_hotspots |
| `models/simulate.py` | load_model_and_data, _validate_intervention, _cover_changes, apply_intervention, simulate_scenario, load_preset_scenarios |
| `models/tapas_cooling.py` | parameter, area, albedo, Intervention, CoolingRequest, UnknownLocation, location_context, verified_inputs, record_effect, portfolio, feasibility, simulate |
| `models/tapas_hotspots.py` | city_analysis_root, read_observation_release, load_city_observations, distance_weights, gi_star, adjust_bh, classify, identify_clusters, analyze_date, base_status, process_city, main |
| `models/tapas_inventory.py` | cache_folder, measures, evidence, priority |
| `models/tapas_optimizer.py` | Limits, Allocation, OptimizationRequest, coefficients, constraint_matrix, dominance, non_dominated_sort, crowding_distance, unique_allocations, pareto_indices, evolve, recommended, optimize, example_request |
| `models/tapas_persistence.py` | permutation_significance, recurrence, main, publish_persistence |
| `models/tapas_reliability.py` | read_json, model_report, city_status, reliability, explain_cell, calibrate_spatial |
| `models/tapas_train.py` | data_status, source_hash, safe_predictors, real_city_data, demo_city_data, training_data, spatial_groups, temporal_partition, validation_splits, monotonic_vector, make_model, scores, evaluate, tree_shap, train, main |
| `models/train_hotspot.py` | Module configuration or package marker |
| `pipeline/01_download.py` | download_landsat, download_ecostress, download_sentinel2, download_era5, download_osm, download_all |
| `pipeline/02_preprocess_lst.py` | calibrate_landsat_lst, composite_lst_scenes, fuse_landsat_ecostress, run |
| `pipeline/03_classify_lulc.py` | compute_indices, classify_lulc_rf, compute_class_fractions, run |
| `pipeline/04_extract_weather.py` | load_era5_netcdf, compute_daily_aggregates, interpolate_to_grid, run |
| `pipeline/05_extract_osm.py` | extract_buildings, extract_roads, extract_green_spaces, extract_water_features, compute_grid_features, run |
| `pipeline/06_build_grid.py` | create_fishnet, run |
| `pipeline/07_feature_engineering.py` | compute_zonal_stats, compute_spatial_lag, assign_hotspot_tiers, run |
| `pipeline/__init__.py` | Module configuration or package marker |
| `pipeline/config.py` | utm_epsg_for, is_valid_city, list_cities, city_processed_dir, city_scenarios_dir, city_grid_file, city_features_file, city_presets_file |
| `pipeline/feature_transforms.py` | compute_derived_features |
| `pipeline/fetch_real_lst.py` | _search_best_scene, FetchError, fetch_real_lst, fetch_many |
| `pipeline/generate_synthetic.py` | generate_grid, generate_features, generate_grid_geojson, generate_scenario_results, run_for_city, run |
| `pipeline/ml_features.py` | Module configuration or package marker |
| `pipeline/tapas_batch.py` | AcquisitionDeadline, acquisition_deadline, read, audit, coverage, publish_active, main |
| `pipeline/tapas_real.py` | city_crs, city_bbox, build_grid, landsat_celsius, ratio, optical_features, validate, load_training_data, raster_layout, diagnostic, read_band, aggregate, sentinel_reflectance, scene_entry, acquisition_frame, add_sentinel, fill_unavailable, open_catalog, live_observations, legacy_observations, quality_report, unavailable_report, write_json, publish, process_city, main |
| `scripts/acquire_hotspot_osm.py` | convert, osm_ways, main |
| `scripts/demo_probe.py` | workflow, main |
| `scripts/promote_pune_phase9.py` | main |
| `scripts/recover_delhi.py` | checkpoints, main |
| `tests/test_tapas_batch.py` | BatchTests |
| `tests/test_tapas_cooling.py` | intervention, hypothetical, LegacySimulatorTests, PhysicsScenarioTests, CoolingApiTests |
| `tests/test_tapas_hotspots.py` | GiStarTests, HotspotIntegrationTests |
| `tests/test_tapas_inventory.py` | InventoryTests |
| `tests/test_tapas_ml.py` | context, ValidationTests, EligibilityTests, MlApiTests |
| `tests/test_tapas_multicity.py` | MultiCityTests |
| `tests/test_tapas_optimizer.py` | example, EvolutionTests, OptimizerApiTests |
| `tests/test_tapas_persistence.py` | PersistenceTests |
| `tests/test_tapas_product.py` | ProductWorkflowTests |
| `tests/test_tapas_real.py` | RealDataTests |

Frontend review used `frontend/package.json`, `frontend/vite.config.js`, `frontend/src/App.jsx`, page components, `frontend/src/planningContext.js`, `frontend/src/api.js`, styles and test files. Configuration and context references include `README.md`, `frontend/README.md`, `requirements.txt`, `requirements-satellite.txt`, `pyproject.toml` and `nixpacks.toml`.

Phase history file inventory: `docs/PHASE_10A_OFFLINE_RECOVERY.md`, `docs/PHASE_10_MULTI_CITY_REAL_DATA.md`, `docs/PHASE_11_INTERVENTION_FEASIBILITY.md`, `docs/PHASE_1_REAL_DATA.md`, `docs/PHASE_2_HOTSPOTS.md`, `docs/PHASE_3_COOLING_SIMULATION.md`, `docs/PHASE_4_OPTIMIZATION.md`, `docs/PHASE_5_PHYSICS_ML.md`, `docs/PHASE_6_PRODUCT_INTEGRATION.md`, `docs/PHASE_7_FINAL_READINESS.md`, `docs/PHASE_8_REAL_DATA_VALIDATION.md`, `docs/PHASE_9_REAL_DATA_ML.md`. Major implementation claims in this handbook were checked against the active source and artifacts rather than inherited from the phase notes. Additional evidence includes city release metadata, selected ML reports, importance JSON, three local infrastructure caches, and hotspot and persistence quality outputs.
