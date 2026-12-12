---
title: TAPAS Complete Project Handbook
subtitle: Team preparation and implementation reference
lang: en
---

# Table of contents

- [00 Start here](#chapter-00)
- [01 What TAPAS does](#chapter-01)
- [02 Urban climate fundamentals](#chapter-02)
- [03 Satellites and remote sensing](#chapter-03)
- [04 Spectral indices and features](#chapter-04)
- [05 From satellite scenes to a model-ready table](#chapter-05)
- [06 Spatial statistics and recurring heat](#chapter-06)
- [07 Machine learning and regression](#chapter-07)
- [08 Physics-informed constraints](#chapter-08)
- [09 How SHAP explains one prediction](#chapter-09)
- [10 Validation and what model scores mean](#chapter-10)
- [11 Cooling scenarios and conditional physics](#chapter-11)
- [12 Multi-objective optimization and NSGA-II](#chapter-12)
- [13 System architecture](#chapter-13)
- [14 Technology stack](#chapter-14)
- [15 Backend API and frontend implementation](#chapter-15)
- [16 Feature guide and user benefits](#chapter-16)
- [17 Verified data coverage, results and achievements](#chapter-17)
- [18 A real Pune grid from imagery to report](#chapter-18)
- [19 Mathematical formula reference](#chapter-19)
- [20 Research gap and contribution](#chapter-20)
- [21 Limitations and follow-up studies](#chapter-21)
- [22 Glossary](#chapter-22)
- [23 Viva and judge preparation with 105 questions](#chapter-23)
- [24 Presentation and live demonstration guide](#chapter-24)
- [25 Implementation evidence and audit scope](#chapter-25)

# Start here {#chapter-00}
TAPAS stands for **Thermal Analysis & Planning for Adaptive Sustainability**. Begin with chapters 1–5 if terms like vegetation index and satellite pixel are new. Then follow the Pune case study in chapter 18. Read the results and limitations before rehearsing the presentation. Chapters 19 and 25 help technical reviewers check the mathematics and evidence.

| Status | Meaning in this handbook |
|---|---|
| IMPLEMENTED AND VERIFIED | Repository implementation is corroborated by a shipped artifact, a test, or direct inspection. The evidence is stated alongside the claim. |
| IMPLEMENTED BUT NOT FULLY VALIDATED | Code exists, with evidence limited to the stated scope. |
| ASSUMPTION-BASED SIMULATION | Calculations depend on scenario inputs and conditional physical assumptions. |
| SYNTHETIC DEMONSTRATION | Generated inputs illustrate behavior separately from observations. |
| PLANNED / FUTURE WORK | Candidate improvement. |
| NOT IMPLEMENTED | Outside the inspected active feature or release. |
| UNVERIFIED | Evidence is missing, incomplete, or was not independently checked. |

Evidence order for product claims is active city registry, selected model manifest, source code, shipped artifacts, then historical documentation. Read phases as snapshots. Counts of cities, cells, grid-date rows, model training rows and hotspot cells use different denominators. Hypothetical worked examples are labelled.

Suggested study schedule: data lead reads 2–6, ML lead reads 7–10, planning lead reads 11–12, application lead reads 13–17. Everyone reads 18 and rehearses 23–24.

# What TAPAS does {#chapter-01}
A planner with money for one pilot needs to know which consistently hot neighborhood to investigate and which options deserve a field survey. A temperature map alone cannot answer these follow-up questions. TAPAS links a heat map, model explanations, conditional intervention scenarios and report generation into a single decision-support workflow.

| Planning question | TAPAS output |
|---|---|
| Where is it hot? | Date-specific Landsat-derived surface temperature and statistical hotspot map. |
| Is it repeatedly hot? | Recurrence across eligible acquisitions. |
| Why might the model predict a high temperature? | Signed feature contributions from a fitted tree model. |
| Where can we investigate an intervention? | A selected grid and mapped candidate surface envelopes where present. |
| How much difference could it make? | Surface-energy and conditional surface-temperature changes under stated parameters. |
| What could it cost? | Treated area multiplied by user-supplied unit costs, with portfolio constraints. |

Imagine a hypothetical Pune neighborhood with paved streets, sun-exposed roofs and a small park. Pick a warm grid and check whether its surrounding grids are also unusually warm. Read the model explanation to understand what vegetation or built-up signals contributed to its prediction. Inspect the mapped building envelope, test a reflective roof scenario, then ask the planner to verify roof ownership, condition, material and accessibility.

Users include planners, GIS analysts, sustainability teams, students and researchers. Primary applications include hotspot screening, study-area comparison and preparation of pilot proposals. Experimental cooling requires field observations and a credible comparison design. Current evidence is concentrated in Pune and New Delhi.

Repository entry points are `frontend/src/App.jsx`, `api/main.py` and `api/routers/planning.py:planning_report`.

# Urban climate fundamentals {#chapter-02}
Stand barefoot on shaded grass, then on sunlit pavement. Their surface temperatures can differ even while a weather station reports the same air temperature for both places.

| Concept | Scientific meaning and example | TAPAS relevance |
|---|---|---|
| Urban heat island (UHI) | Urban warmth relative to a reference such as surrounding rural land, defined for a specific measurement and time. | Background. City-internal Gi* does not establish a rural contrast. |
| Surface UHI (SUHI) | Urban–reference contrast in surface skin temperature. A paved core may appear warmer than nearby vegetated land. | Observes LST. No universal rural-reference SUHI calculation is demonstrated. |
| Atmospheric UHI | Urban–reference contrast in air temperature, often defined by measurement height. | Background for active satellite analysis. |
| Land surface temperature (LST) | Radiometric temperature of the visible surface. Roofs, soil and canopy contribute to the measured scene. | Observed target and prediction in °C. |
| Air temperature | Thermal state of the surrounding air measured by a sheltered sensor. | Historical synthetic predictor. Absent from active real model. |
| Heat stress | Human physiological burden affected by air temperature, humidity, wind, radiation, activity and clothing. | Background. No human comfort index is validated. |
| Urban hotspot | Locally concentrated warm values. A formal hotspot also passes a spatial test. | Gi* and recurrence layers. |
| Urbanization | Conversion to urban land uses and infrastructure. | Background framing. |
| Urban morphology | Shape, height, density and spacing of buildings and streets. A street canyon changes shade and ventilation. | Background and legacy proxies. Active real model lacks causal morphology measurements. |
| Land use and land cover (LULC) | Land use is purpose, such as recreation. Cover is surface material, such as grass. | Sentinel classification proxies and optional mapped land use. |
| Emissivity | Ratio of thermal radiation emitted by a real surface to a blackbody at the same temperature. | Relevant to upstream Landsat retrieval. TAPAS reads the Level-2 temperature product. |
| Solar radiation | Incoming energy from the sun, commonly expressed as irradiance in W/m². | Scenario input, historical predictor. |
| Thermal radiation | Longwave energy emitted by surfaces and atmosphere. | Background. No separate longwave solver in active scenario engine. |
| Albedo | Reflected fraction of incident shortwave energy. Light roofs commonly reflect more than dark roofs. | Optical proxy and a separate material assumption in simulation. |
| Evapotranspiration (ET) | Combined evaporation and plant transpiration. Water changing phase removes energy. | Prescribed additional water depth in scenarios. |
| Vegetation cooling | Shading and evaporation can reduce surface heating. | Proxy features, monotonic assumptions and tree scenario. |
| Urban shading | A canopy or building blocks part of incoming shortwave radiation. | Tree shading fraction and maturity. |
| Impervious surface | Surface resisting infiltration, such as asphalt. | Legacy and candidate feature contract. Absent from active optical-only training. |
| Heat absorption and storage | Surfaces absorb radiation and store energy according to their material properties. | Background with a legacy thermal-mass proxy. |
| Surface energy balance | Energy accounting across incoming and outgoing radiation, sensible heat, latent heat, ground and storage fluxes. | Active simulator estimates changed shortwave and latent terms and uses an effective coefficient. |

Supporting theory often writes net radiation as $R_n=H+LE+G$ in a simplified surface balance, where sensible heat $H$, latent heat $LE$ and ground heat $G$ are energy fluxes in W/m². Urban formulations may add storage and anthropogenic terms. Chapter 11 gives the code's reduced calculation. LST supplies useful surface evidence, while air observations and exposure inputs are required for thermal comfort analysis.

Trace: `pipeline/tapas_real.py:landsat_celsius,optical_features`, `pipeline/ml_features.py`, `models/tapas_cooling.py:record_effect`.

# Satellites and remote sensing {#chapter-03}
A satellite is a spacecraft in orbit. Remote sensing measures properties from a distance. A passive optical sensor measures reflected sunlight, and a passive thermal sensor measures emitted radiation. A spectral band is a wavelength interval. Visible light supports natural-color views, near infrared (NIR) responds strongly to vegetation structure, shortwave infrared (SWIR) is sensitive to surface materials and moisture, and thermal infrared (TIR) supports temperature retrieval.

| Term | Beginner meaning and TAPAS example |
|---|---|
| Pixel and raster | A pixel is one sample in a rectangular raster grid. Landsat temperature arrives as a raster. |
| Spatial, temporal and spectral resolution | Detail on the ground, frequency of useful observations, and discrimination by band. Clouds and orbit geometry affect usable dates. |
| Revisit | Time until the sensor can observe an area again. Actual cloud-free acquisitions are often farther apart. |
| Reflectance and digital number (DN) | Reflectance is a fractional surface response. A DN is encoded data that may require scaling and an offset. |
| Vector and GeoJSON | Vectors store points, lines and polygons. GeoJSON serializes them for the web, including grid polygons. |
| GeoTIFF | Raster TIFF with spatial metadata. Remote assets may be read by window. |
| Latitude and longitude | Angular coordinates in degrees describing position on Earth. |
| Coordinate reference system (CRS) | Defines how numbers represent locations. City processing uses a projected Universal Transverse Mercator (UTM) CRS. |
| Projection and reprojection | A projection maps a curved Earth to flat coordinates. Reprojection transforms between spatial reference systems. |
| Resampling | Sampling the input raster on a different lattice. It does not add independent information. |
| Quality assurance (QA) | Product flags and checks used to decide which samples are acceptable. |
| Cloud masking | Removal of designated cloudy, shadow, snow or invalid pixels. |
| Zonal statistics | Counts and averages over polygons instead of individual pixels. |
| STAC | SpatioTemporal Asset Catalog metadata standard and searchable catalog interface. |
| Microsoft Planetary Computer | Catalog and asset access service used by the acquisition pipeline. |

| | Landsat 8/9 | Sentinel-2 |
|---|---|---|
| Instrument | Operational Land Imager and Thermal Infrared Sensor families | Multispectral Instrument |
| Active TAPAS product | Collection 2 Level-2 Surface Temperature, `landsat-c2-l2` | Level-2A bottom-of-atmosphere reflectance, `sentinel-2-l2a` |
| Assets used | `ST_B10` or `lwir11`, `QA_PIXEL` and optional `ST_QA` | B02 blue, B03 green, B04 red, B08 NIR, B11/B12 SWIR, SCL, product XML |
| Scale distinction | Thermal sampling about 100 m at sensor level. Product delivered at 30 m spacing. TAPAS samples on 30 m lattice. | Four selected visible/NIR bands at 10 m, SWIR bands at 20 m. TAPAS uses 20 m optical lattice. |
| Role | Defines observed LST target. QA rejects bits 0–5 and invalid DN. | Supplies reflectance indices and class fractions. The instrument has no thermal infrared LST channel. |

For a valid temperature DN $D$, $T_{\circ C}=0.00341802D+149-273.15$. A hypothetical DN of 50,000 gives 46.751°C. `landsat_celsius` accepts DN from 293 through 61,440. This is the code's eligibility bound. Product specifications and product variants can document wider encoding ranges.

For Sentinel reflectance, $\rho=(D+o)/Q$, with per-band offset $o$ and quantification $Q$ read from product metadata. Processing baseline 04.00 onward requires a band offset. Hypothetical $D=3500,o=-1000,Q=10000$ gives 0.25. Scene Classification Layer (SCL) classes 4, 5, 6 and 7 pass the optical mask. Class 7 is unclassified and optical validity remains an approximation.

Current release sources are Landsat and Sentinel-2. Meteorology, elevation and richer land-cover/morphology sources are future work for the active real model. Historical acquisition/extraction scripts are a separate implementation path.

Trace: `pipeline/tapas_real.py:open_catalog,read_band,landsat_celsius,sentinel_reflectance,optical_features`. Product reference: [USGS Landsat Collection 2 Surface Temperature](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature) and [Copernicus Sentinel-2 band guide](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/UserGuides/Sentinel2BandsComposites.html).

# Spectral indices and features {#chapter-04}
Healthy foliage often reflects more near infrared than red light. A normalized difference divides the difference by the sum, so its interpretation depends on how two bands compare. The code produces missing values if their sum is not positive. Reflectances are dimensionless, indices normally lie in $[-1,1]$, and fractions lie in $[0,1]$.

| Active feature | Equation applied before grid summary | Simple example and caveat |
|---|---|---|
| Normalized Difference Vegetation Index, `ndvi_mean` | $(B08-B04)/(B08+B04)$ | NIR 0.5 and red 0.1 give 0.667. High positives often indicate vegetation. Near-zero signals can be sparse vegetation or bare surfaces. Negative signals can occur over water or other surfaces. |
| Normalized Difference Built-up Index, `ndbi_mean` | $(B11-B08)/(B11+B08)$ | SWIR 0.3 and NIR 0.2 give 0.2. Dry bare soil may also produce high values. |
| Normalized Difference Water Index, `ndwi_mean` | $(B03-B08)/(B03+B08)$ | Green 0.25 and NIR 0.05 give 0.667. This is the green–NIR form. Shadows and built surfaces can interfere. |
| Estimated albedo | $0.356B02+0.130B04+0.373B08+0.085B11+0.072B12-0.0018$ | If all five reflectances are 0.2, estimate is 0.2014. Broadband-style reflectance approximation with out-of-range samples masked. Roof material albedo is a separate scenario input. |
| Vegetation fraction | Valid SCL class-4 count / valid SCL count | 3 of 5 gives 0.6. A proxy for classified vegetation. |
| Water fraction | Valid SCL class-6 count / valid SCL count | 1 of 5 gives 0.2. Open water proxy. |

Vegetation may cool by shade and ET. Wet surfaces can modify latent heat and storage. Reflective material can absorb less shortwave energy. These mechanisms motivate features. Observed statistical associations depend on time, materials, scene geometry and confounding.

**Background only:** Normalized Difference Moisture Index (NDMI) conventionally uses NIR and SWIR, while Modified Normalized Difference Water Index (MNDWI) uses green and SWIR. Neither is an active trained feature. The temperature band supplies the target, not a predictor. City, grid ID, coordinates, scene IDs and dates support provenance, joins or evaluation.

Trace: `pipeline/tapas_real.py:ratio,optical_features,aggregate`; feature contract and historical dictionary in `pipeline/ml_features.py`.

## Historical and unavailable predictor dictionary

| Feature | Meaning or units | Release scope |
| --- | --- | --- |
| frac_impervious | Impervious surface fraction | Historical demo only in current models |
| frac_vegetation | Vegetated surface fraction | Historical demo also uses this feature |
| frac_bare_soil | Bare-soil surface fraction | Historical demo only in current models |
| frac_water | Water surface fraction | Historical demo also uses this feature |
| ndvi_mean | Mean normalised difference vegetation index | Historical demo also uses this feature |
| ndvi_std | Within-cell standard deviation of vegetation index | Historical demo only in current models |
| ndbi_mean | Mean normalised difference built-up index | Historical demo also uses this feature |
| building_density | Building density feature as defined by dataset provenance | Historical demo only in current models |
| building_height_mean | Mean building height (m) | Historical demo only in current models |
| road_density | Road length density (m/km² in the C1 demo) | Historical demo only in current models |
| park_area_frac | Park area fraction | Historical demo only in current models |
| tree_canopy_frac | Tree canopy fraction | Historical demo only in current models |
| dist_to_water | Distance to water (m) | Historical demo only in current models |
| water_area_frac | Water coverage proxy | Historical demo only in current models |
| air_temp_max | Maximum air temperature (°C) | Historical demo only in current models |
| wind_speed_mean | Mean wind speed (m/s) | Historical demo only in current models |
| solar_radiation | Incoming shortwave radiation (W/m²) | Historical demo only in current models |
| veg_imperv_ratio | Vegetation fraction divided by impervious fraction plus 0.01 | Historical demo only in current models |
| green_deficit | Nonnegative deficit proxy based on vegetation and park fractions | Historical demo only in current models |
| thermal_mass_proxy | Building density times mean building height | Historical demo only in current models |
| cooling_potential | Shortwave radiation times nonvegetated fraction | Historical demo only in current models |
| sky_view_factor | C1 proxy derived from relative building height | Historical demo only in current models |
| elevation_m | Elevation in metres | Declared, absent from active models |

Synthetic land-cover, morphology and meteorological features are generated or derived by legacy scripts. Their definitions describe generator variables rather than independently measured city attributes. See `pipeline/generate_synthetic.py`, `pipeline/feature_transforms.py` and `models/train_hotspot.py`.

# From satellite scenes to a model-ready table {#chapter-05}
A grid-date record is one row for one analysis square and one Landsat acquisition date. Three visits to one square can produce three rows. A 500 m square covers 250,000 m², although usable samples may fill only part of that square.

1. Select a city bounding box from configuration and transform it to a city-specific UTM CRS.
2. Snap the extent to an integer grid. IDs encode city, CRS, resolution and grid indices.
3. Search STAC for Landsat 8/9 Level-2 scenes within the date window and extent. Candidate cloud metadata threshold is below 60%, then the code applies pixel QA.
4. Align Landsat readings and grid labels to the common thermal lattice. Discard masked or invalid DNs, convert to °C and aggregate valid temperatures. Live selection applies city-level coverage and cell-count gates.
5. Search Sentinel within ±10 days, sort by date distance and cloud metadata, group tiles by acquisition day and evaluate up to four groups. Prefer higher average optical coverage and stop at 98% or above.
6. Reproject optical bands and SCL onto the optical lattice, compute calibrated reflectances and per-pixel predictors, fill compatible mosaic gaps and summarize cells.
7. Keep missing measurements as missing. Validate schema, feature ranges, date/ID uniqueness and training eligibility. Publish GeoParquet and JSON provenance. Checkpoints record per-date observations and source information.
8. The active registry points API and training consumers at the selected release. Offline Delhi recovery reused checkpoints. Historical bundled Landsat-derived summaries retain their separate quality class.

**Hypothetical aggregation.** In a small illustrative cell with four aligned samples, two acceptable temperatures of 40°C and 44°C and two masked values yield a mean of 42°C, sample count 2 and sample coverage 50%. A city can have 100% grid coverage if every square passes a threshold while individual squares still contain masked pixels.

The active 500 m release trades within-cell detail for aggregation and compute cost. This handbook found no calibration proving 500 m uniquely optimal. The CLI has configurable resolution and the thermal and optical sample spacings are distinct. Every city appears in chapter 17's registry table. Real sensor observations should be evaluated independently of historical C1-generated observations.

Trace: `pipeline/config.py`, `pipeline/tapas_real.py:build_grid,raster_layout,read_band,aggregate,live_observations,validate,publish`, `pipeline/tapas_batch.py`, `scripts/recover_delhi.py`.

# Spatial statistics and recurring heat {#chapter-06}
One hot square is a high reading. A statistical hotspot is a square whose neighborhood has unusually high values relative to the acquisition as a whole. A connected cluster joins adjacent significant hot squares. A persistent hotspot passes the recurrence rule across multiple available dates.

Spatial autocorrelation means nearby measurements may resemble one another. A neighborhood defines which cells influence the test. TAPAS computes Euclidean distances between projected centroids. The default distance is 750 m and binary weights include the focal cell itself. Queen contiguity is a different rule used later for clusters: touching at an edge or corner counts, with 0.01 m tolerance.

$$z_i=\frac{\sum_j w_{ij}(x_j-\bar{x})}{s\sqrt{k_i(n-k_i)/(n-1)}}.$$

Here $i$ is the focal cell, $j$ indexes valid cells, $x_j$ is LST in °C, $\bar{x}$ is the date mean, $s$ is population standard deviation in °C, $n$ is the number of valid cells, $w_{ij}$ is 1 inside the radius including self and 0 otherwise, and $k_i=\sum_jw_{ij}$. A z-score is dimensionless. Isolated, constant or degenerate cases return undefined scores. LST anomaly is $x_i-\bar{x}$ in °C.

**Hypothetical example.** Four cells read 30, 32, 36 and 38°C. Mean is 34°C and population standard deviation is $\sqrt{10}$. A neighborhood containing the last two has centered sum 6, $k=2$ and $z=6/(\sqrt{10}\sqrt{4/3})\approx1.643$. That alone is below the first nominal hot threshold.

The nominal two-sided p-value is $2\Phi(-|z|)$, where $\Phi$ is the standard normal cumulative distribution. Nominal map labels use absolute thresholds 1.645, 1.96 and 2.576. A p-value concerns the test statistic under a null model. Testing many cells can create chance discoveries, so the code applies Benjamini–Hochberg false discovery rate (FDR) adjustment over finite p-values per date. If sorted p-values are $p_{(r)}$ for rank $r$ among $m$ tests, adjusted $q_{(r)}=\min(1,\min_{j\ge r}mp_{(j)}/j)$. At FDR 0.05, positive significant Gi* cells enter connected hot clusters. For example, sorted p-values 0.01, 0.04 and 0.2 become 0.03, 0.06 and 0.2.

Persistence independently permutes temperature labels at fixed valid grid positions. It compares absolute local sums and uses $p=(1+b)/(1+B)$, with $B$ permutations and $b$ exceedances inclusive of ties. With $B=999$, the smallest possible p-value is 0.001. Benjamini–Hochberg power depends on how many cells share small p-values. Recurrence is significant hot dates divided by valid dates. At least three valid dates, at least two hot dates, and frequency at least 0.5 give recurring status. Otherwise, at least one hot date with sufficient observations gives occasional status. An absent date contributes no observation.

Sensitivity compares 500, 750 and 1,000 m. Jaccard similarity is intersection size divided by union size. These results describe the selected acquisitions.

Trace: `models/tapas_hotspots.py:distance_weights,gi_star,adjust_bh,classify,identify_clusters,analyze_date`; `models/tapas_persistence.py:permutation_significance,recurrence`. Chapter 17 reports per-date counts and radius sensitivity.

# Machine learning and regression {#chapter-07}
Artificial intelligence is the broader field of systems that perform tasks such as recognizing patterns or making decisions. Machine learning estimates patterns from examples. In supervised learning each training row has inputs and a known target. TAPAS predicts continuous degrees Celsius, so the task is regression. Classification instead predicts a category, such as cloud or clear.

A feature is an input measurement. A parameter is learned during fitting, such as a tree split or a linear coefficient. A hyperparameter controls how fitting proceeds. A loss function quantifies prediction errors. Training learns from examples, inference applies the fitted model, and testing estimates how well it generalizes to unseen data. Overfitting learns details peculiar to training. Underfitting misses useful patterns. Leakage lets test information influence training and can make validation look easier than deployment.

## Ridge baseline

$$\hat y_i=\beta_0+\sum_j\beta_j x_{ij},\qquad
\min_\beta\sum_i(y_i-\hat y_i)^2+\alpha\sum_j\beta_j^2.$$

$y_i$ is observed LST, $\hat y_i$ predicted LST, $x_{ij}$ feature $j$ for row $i$, $\beta_0$ intercept, $\beta_j$ feature coefficient, and $\alpha$ strength of the squared L2 penalty. The intercept is excluded from the penalty. The real training pipeline uses median imputation inside each fit followed by default scikit-learn Ridge. Illustrative centered inputs $-1,1$ and temperatures $-2,2$ relative to a baseline give slope $4/(2+1)=1.333$ with $\alpha=1$. The shrunk slope makes a simple comparison model.

## XGBoost

A regression tree asks questions such as “is NDVI above 0.3?” and returns one numeric leaf value. An ensemble combines trees. Gradient boosting adds new trees to reduce errors left by earlier trees. Under squared error, residual $y_i-\hat y_i$ is proportional to the negative gradient.

A supporting XGBoost objective is $\sum_i\ell(y_i,\hat y_i)+\sum_t\Omega(f_t)$, with tree penalty $\Omega=\gamma L+\frac12\lambda\sum_l w_l^2$ for standard L2 exposition. $f_t$ is a tree, $L$ its leaf count, $w_l$ a leaf score, and $\gamma,\lambda$ are regularization coefficients. At a boosting step $\hat y^{(t)}=\hat y^{(t-1)}+\eta f_t(x)$, where $\eta$ is the learning rate. Hypothetical current prediction 42°C, tree increment 3 and learning rate 0.1 give 42.3°C. This explains the library algorithm. TAPAS calls XGBoost and does not reimplement the tree objective.

Actual latest reports use 40 estimators, depth 4, learning rate 0.1, histogram split search, seed 42 and one training job. Tree models accommodate nonlinearities and interactions. Reported accuracy varies by location and validation split. Use chapter 17 rather than expecting either tree variant to win universally.

Trace: `models/tapas_train.py:make_model,evaluate,train`, `pipeline/ml_features.py`.

# Physics-informed constraints {#chapter-08}
A flexible model can follow correlations that contradict a useful physical prior. In TAPAS, the prior takes the form of a monotonic constraint on selected inputs. Holding the remaining inputs fixed, a nonincreasing constraint requires $f(x_1,\dots,a,\dots)\ge f(x_1,\dots,b,\dots)$ when $a\le b$. A nondecreasing constraint reverses the comparison. Flat predictions are allowed.

| Feature | Direction in active constrained model | Rationale and limitation |
|---|---|---|
| NDVI | −1 | More vegetation signal is consistent with shade and ET in many contexts. |
| Vegetation fraction | −1 | A larger classified vegetated fraction may lower modelled LST with other features fixed. |
| Estimated albedo | −1 | Higher shortwave reflectance generally reduces absorbed solar energy under equal illumination. Optical proxy uncertainty remains. |
| NDBI, NDWI, water fraction | 0 | No monotonic direction prescribed in the active vector. |
| Impervious fraction | +1 in configuration when present | History or other compatible models only. It is absent from the active real input table. |

Feature order is NDVI, NDBI, NDWI, estimated albedo, vegetation fraction and water fraction, with vector $(-1,0,0,-1,-1,0)$. The unconstrained variant passes zeros. The trained ordering limitation does not establish the effect of changing land cover on a real site. Correlated features, seasonal shifts and missing inputs can make the prior less predictive. Chapter 17 compares the actual error by validation method.

Physics-informed ML is the broad use of physical knowledge in modelling. Physics-constrained ML imposes an explicit restriction. A Physics-Informed Neural Network (PINN) typically includes governing-equation residuals in neural-network training. TAPAS uses constrained trees and a separate reduced cooling calculator. No PINN, SOLWEIG or coupled urban climate solver is part of the documented active implementation.

Trace: `pipeline/ml_features.py:MONOTONIC_DEFAULTS`, `models/tapas_train.py:monotonic_vector,make_model`.

# How SHAP explains one prediction {#chapter-09}
Explainable artificial intelligence (XAI) helps people inspect a model. A black-box model can produce accurate predictions while making its reasoning hard to read. A local explanation concerns one row, while a global summary combines contributions across reference rows.

SHAP means SHapley Additive exPlanations. Its supporting game-theory formula is

$$\phi_j=\sum_{S\subseteq F\setminus\{j\}}\frac{|S|!(M-|S|-1)!}{M!}\Big[v(S\cup\{j\})-v(S)\Big].$$

$F$ is the feature set of size $M$, $j$ is the feature being explained, $S$ is a subset without $j$, $|S|$ is its size, and $v(S)$ describes model output under the explainer's convention for the given subset. The factorial weighting averages marginal contributions across feature orderings. Exact TreeSHAP exploits decision-tree structure. In TAPAS, the XGBoost booster computes contributions via `pred_contribs=True` and returns the bias term as the final column.

$$\hat T=\phi_0+\sum_j\phi_j.$$

$\phi_0$ is the model baseline, $\phi_j$ is a signed contribution and $\hat T$ is the model output. In this regression all three are in °C or equivalent temperature differences. **Hypothetical:** baseline 43, NDVI −1.4, built-up index +0.8, other features +0.1 gives 42.5°C. If observed LST is 44°C, the signed observed-minus-predicted residual is +1.5°C.

A bar chart of mean $|\phi_j|$ ranks magnitude. A beeswarm shows per-row signed values and feature levels. A waterfall adds contributions for one case from the baseline. Inspect the available dashboard charts before claiming a particular plot type. Reference-row scope, city, model variant and date affect interpretation. Correlation and shared information can redistribute contributions. A scenario's physical effect requires separate evidence.

Trace: `models/tapas_train.py:tree_shap,train`, `models/tapas_reliability.py:explain_cell`, `api/routers/ml.py:drivers,explain`, `frontend/src/pages/DriversView.jsx`. Chapter 17 reads ranked actual results from the model artifacts.

# Validation and what model scores mean {#chapter-10}
A test is useful when it resembles a future challenge. Adjacent squares can be similar and the same square appears on multiple dates. Random row splits can put near duplicates on both sides, so a spatial result must specify its holdout strategy.

| Protocol | Implementation and interpretation |
|---|---|
| Spatial block cross-validation | Group by city and 2,500 m block based on projected coordinates. All registered observations from one cell use its first block. GroupKFold uses up to four folds. |
| Temporal holdout | Shared boundary is the earliest latest date among included cities. Train earlier, test on or after boundary. Purge optical scenes shared with the holdout. Spatial overlap is possible. |
| Joint holdout | Intersect spatial train/test groups with the temporal masks. Empty folds are excluded. |
| Leave-one-city-out | Each eligible city in turn is held out entirely. Available in pooled report. Two directions measure transfer only between Pune and Delhi. |

Let $e_i=y_i-\hat y_i$ and $n$ be test rows. MAE is $\sum|e_i|/n$ in °C. Mean squared error (MSE) is $\sum e_i^2/n$ in °C². Root mean squared error (RMSE) is $\sqrt{\mathrm{MSE}}$ in °C and penalizes larger errors more strongly. Coefficient of determination is $R^2=1-\sum e_i^2/\sum(y_i-\bar y)^2$. It is dimensionless and can be negative. Hypothetical observed [40,44] and predicted [41,42] yield MAE 1.5°C, MSE 2.5°C², RMSE 1.581°C and $R^2=0.375$.

Published metrics are held-out evaluation outputs. SHAP artifacts typically describe the final fitted model, and one case's fit-versus-observation difference is not an independent test error. No calibrated operational interval is advertised for real data. Read chapter 17 for metrics per variant and split.

Trace: `models/tapas_train.py:spatial_groups,temporal_partition,validation_splits,scores,evaluate`, `models/tapas_reliability.py:calibrate_spatial`.

# Cooling scenarios and conditional physics {#chapter-11}
The calculator asks what would happen to a simplified surface-energy budget if a specified area were treated. The measured baseline, model prediction, conditional scenario and field-measured intervention response each answer a different question. **Status: ASSUMPTION-BASED SIMULATION.**

## Shared equations

Let $A$ be the analysis footprint in m², $A_a$ available surface area, $t$ treated fraction, $A_t=A_a t$ treated area and $f=A_t/A$ footprint fraction. The available area must fit within the footprint. Let $S$ be incoming shortwave W/m², $a_0,a_1$ albedo fractions, $q$ shade fraction, $m$ canopy maturity (default 1 in non-tree calculations), $e$ additional evaporation depth in mm per period, $h$ period in hours, $\eta_w$ water efficiency and $L_v=2.45\times10^6$ J/kg.

$$\Delta Q_{SW}=\begin{cases}-S(a_1-a_0)f & \text{reflective roof or pavement}\\-S(1-a_0)qmf & \text{trees}\\0 & \text{other cases}\end{cases}$$

$$ Q_{LE}=\frac{L_v e m f}{3600h},\qquad
\Delta Q=\Delta Q_{SW}-Q_{LE},\qquad \Delta T=\Delta Q/H_e.$$

One mm of water per square metre equals one kg or approximately one litre. $H_e$ is the effective heat-transfer coefficient in W/(m²·K). Negative $\Delta T$ means conditional cooling. Positive benefit is $-\Delta T$. Without a coefficient the temperature result is unavailable. The active `record_effect` initializes its estimated post-intervention absolute LST field to null. Energy is a flux, so W/m² should be spoken as watts per square metre.

$$W=emA_t/\eta_w+W_s,\qquad C_{install}=A_t c_i,\qquad C_{maint}=A_t c_m.$$

$W$ and service water $W_s$ are litres per period, $c_i$ is ₹/m² and $c_m$ is ₹/(m²·year). Excess water demand makes a scenario infeasible. Reflective interventions reject decreased albedo. Cost totals require corresponding rates.

## Inputs and hypothetical examples

Use $A=1000$ m², $A_a=200$ m², $t=0.5$, $A_t=100$ m², $h=6$ hours and $H_e=20$ W/(m²·K). For rows using water, assume $e=1$ mm, efficiency 0.8 and water supply 1,000 L. For reflective surfaces assume $S=600$, $a_0=0.2$, $a_1=0.6$. All rows use ₹500/m² installation and ₹50/m²/year maintenance, yielding ₹50,000 and ₹5,000/year individually.

| Intervention | Equation inputs and hypothetical calculation | Site checks |
|---|---|---|
| Urban trees | Shade 0.5 and maturity 0.75. Shortwave −18.00 plus latent removal 8.51 W/m² gives net −26.51 and ΔT −1.33°C. Water 93.75 L. | Plantable space, roots, utilities, canopy survival, access and water. Park envelope is a search area. |
| Cool roof | Albedo increase 0.4 gives net −24.00 W/m² and ΔT −1.20°C. | Roof material, condition, ownership and access. |
| Green roof | Latent removal 11.34 W/m² gives ΔT −0.57°C. Water 125 L. | Structural loads, drainage, irrigation and maintenance. |
| Reflective pavement | Same assumed albedo and irradiation as roof example give ΔT −1.20°C. | Explicit paved area, traffic, glare, safety and maintenance. |
| Water-based cooling | Latent removal 11.34 W/m² gives ΔT −0.57°C. With 20 L service demand, total is 145 L. | Water supply, hygiene, drainage and suitable footprint. |

Catalogue UI examples include 50% treatment, 200 m² surface, cost rates 500 and 50, incoming solar 600, albedo 0.2 to 0.6, 1 mm evaporation, and tree shade/maturity 0.5 and 0.75. The schema requires supplied treatment inputs. Bounds are fractions/albedo in [0,1], irradiation [0,1500] W/m², evaporation [0,50] mm, efficiency [0.01,1], period [0.25,24] hours, effective coefficient [1,200], area up to $10^{12}$ m², water up to $10^{13}$ L and each cost rate up to $10^7$ in its respective unit.

Mapped limits apply candidate caps to an assumption-based request for a grid. Data-supported mode requires specific verified inputs, often unavailable. For a supplied ordered coefficient range the calculator reports cooling sensitivity as $-\Delta Q/H_{high}$ through $-\Delta Q/H_{low}$. The scenario engine withholds combined temperature change if multiple measures are active. It also screens shared pools, combined declared areas and water. Roof/park/road map entries require independent site checks. No field-measured efficacy or calibrated confidence interval is asserted.

Trace: `models/tapas_cooling.py:CATALOGUE,CoolingRequest,verified_inputs,record_effect,portfolio,simulate`; `models/tapas_inventory.py:measures,evidence`. Historical C1 feature-edit scenario path lives separately in `models/simulate.py`.

# Multi-objective optimization and NSGA-II {#chapter-12}
A decision variable is something a planner can choose. A constraint limits allowable choices, and an objective measures something the planner wants to improve. A set of choices satisfying all limits is feasible. Several goals often conflict, such as pursuing greater cooling while spending less.

In the active model decision $x_j$ is treated area in m² assigned to intervention $j$. Fixed physical inputs set per-m² response rates for the selected footprint and time period. The code computes rates via `record_effect` at one m², or the reference footprint when smaller, then normalizes by treated area.

$$\min_x\left(\sum_j r_{Qj}x_j,\quad\sum_j r_{Ij}x_j,\quad\sum_j r_{Mj}x_j,\quad\sum_j r_{Wj}x_j\right).$$

$r_Q$ is signed surface-energy change in W/m² of footprint per m² treated, $r_I$ installation rate, $r_M$ annual maintenance rate and $r_W$ water rate. Minimizing typically negative $\Delta Q$ maximizes energy removal. Conditional temperature equivalents use the same chosen transfer coefficient when supplied. A request may also require $-\sum_jr_{Qj}x_j\ge Q_{min}$. Other constraints include $l_j\le x_j\le u_j$, minimum and maximum total area, installation/maintenance/water budgets, shared roof and ground limits, and individual planting, pavement and water-site caps. Mapped caps restrict allowable areas in applicable mode. Surface supply and costs are scenario inputs. There is no objective for calibrated confidence. Fixed extra service-water demand is excluded from optimizer rate input.

A genetic algorithm evolves a population of candidate vectors, or chromosomes, through selection, crossover and mutation. The Non-dominated Sorting Genetic Algorithm II (NSGA-II) uses Pareto ranks and crowding distance to favor strong but diverse solutions. TAPAS implements sorting, crowding and evolution in Python/NumPy. SciPy linear programming using HiGHS seeds feasible solutions. Feasibility and normalized constraint excess participate in ranking and repair. The default request uses population 36, 24 generations and seed 42. The independence flag controls whether multiple interventions can coexist in a portfolio. Without it the search restricts portfolios to one intervention at a time. Mixed portfolios assume disjoint areas and independent effects.

**Hypothetical:** at equal maintenance and water, A costs ₹40k with cooling benefit 1.2°C, B costs ₹60k with 1.6°C, and C costs ₹50k with 1.0°C. A dominates C because it is better on both varying objectives. A and B are nondominated relative to each other. An evaluated Pareto frontier is the set of nondominated portfolios from the search, and the reviewer chooses a trade-off. The UI shows available strategy cards and current reference constraints. Site-aware area screening adds evidence without establishing final suitability.

Trace: `models/tapas_optimizer.py:OptimizationRequest,coefficients,constraint_matrix,dominance,non_dominated_sort,crowding_distance,evolve,recommended,optimize`; `api/routers/optimization.py`; `frontend/src/pages/OptimizationLab.jsx`. No PyMOO in this path.

# System architecture {#chapter-13}
A box is a component or stage. An arrow shows what the downstream stage receives. All diagrams describe repository paths. Validation beyond shipped evidence is future work.

## 1. High-level system

```mermaid
flowchart TD
  N0["Satellite releases"] --> N1["Analysis artifacts"] --> N2["FastAPI"] --> N3["React dashboard"]
```

Artifacts carry observed and derived values into API views. Trace: `pipeline/tapas_real.py; api/main.py; frontend/src/App.jsx`.

## 2. End-to-end data flow

```mermaid
flowchart TD
  N0["Satellite scenes"] --> N1["QA and grid summary"] --> N2["Validated GeoParquet"] --> N3["Hotspots and models"] --> N4["Planning workflow"]
```

The release is a reproducible boundary between acquisition and downstream analytics. Trace: `pipeline/tapas_real.py; models/tapas_hotspots.py; models/tapas_train.py`.

## 3. Satellite acquisition

```mermaid
flowchart TD
  N0["City extent and dates"] --> N1["Planetary Computer STAC"] --> N2["Signed raster windows"] --> N3["Dated checkpoints"]
```

Catalog metadata selects candidate scenes. Windows and manifests preserve data context. Trace: `pipeline/tapas_real.py:open_catalog,live_observations; pipeline/tapas_batch.py`.

## 4. Geospatial preprocessing

```mermaid
flowchart TD
  N0["Raw grids and raster"] --> N1["Projected sample lattice"] --> N2["Masked pixel features"] --> N3["Grid-date rows"]
```

Pixels are assigned to projected cell labels and summarized within each cell. Trace: `pipeline/tapas_real.py:raster_layout,read_band,aggregate`.

## 5. Hotspot detection

```mermaid
flowchart TD
  N0["Daily LST records"] --> N1["Centroid neighborhoods"] --> N2["Gi* and FDR"] --> N3["Connected clusters"]
```

A separate permutation branch calculates recurrence across days. Trace: `models/tapas_hotspots.py; models/tapas_persistence.py`.

## 6. Model training

```mermaid
flowchart TD
  N0["Eligible observations"] --> N1["Feature contract"] --> N2["Spatial and temporal splits"] --> N3["Fit and evaluate variants"] --> N4["Reports and models"]
```

Evaluation splits determine metrics. Full eligible rows supply serving artifacts. Trace: `models/tapas_train.py:training_data,validation_splits,evaluate,train`.

## 7. Physics-informed modelling

```mermaid
flowchart TD
  N0["Ordered predictors"] --> N1["Constraint vector"] --> N2["Constrained XGBoost"] --> N3["Validation comparison"]
```

Directions apply in model input order. Ridge and unconstrained trees supply comparisons. Trace: `pipeline/ml_features.py; models/tapas_train.py:monotonic_vector,make_model`.

## 8. SHAP explainability

```mermaid
flowchart TD
  N0["Grid and date selection"] --> N1["Check source provenance"] --> N2["XGBoost contributions"] --> N3["Local explanation and baseline"]
```

The stored model produces additive contributions. Global importance summarizes reference rows. Trace: `models/tapas_reliability.py:explain_cell; models/tapas_train.py:tree_shap`.

## 9. Cooling simulation

```mermaid
flowchart TD
  N0["Site evidence and assumptions"] --> N1["Validate treatment and water"] --> N2["Energy change and cost"] --> N3["Conditional scenario results"]
```

Mapped footprint evidence can cap eligible area. Coefficients convert flux to a conditional temperature change. Trace: `models/tapas_inventory.py; models/tapas_cooling.py:record_effect,simulate`.

## 10. NSGA-II optimization

```mermaid
flowchart TD
  N0["Resources and interventions"] --> N1["Compute objective rates"] --> N2["Feasible seeding and evolution"] --> N3["Nondominated portfolios"]
```

Constraint matrices cap allocation. Selection weighs Pareto rank and diversity. Trace: `models/tapas_optimizer.py:constraint_matrix,evolve,optimize`.

## 11. Frontend and backend

```mermaid
flowchart TD
  N0["React page state"] --> N1["HTTP request"] --> N2["FastAPI validation"] --> N3["JSON or GeoJSON response"]
```

The browser builds a city/date-specific request and renders the response or error state. Trace: `frontend/src/api.js; frontend/vite.config.js; api/deps.py; api/routers/`.

## 12. User workflow

```mermaid
flowchart TD
  N0["Select city and date"] --> N1["Inspect hotspot and drivers"] --> N2["Run a scenario"] --> N3["Compare portfolios"] --> N4["Generate report"]
```

Shared planning state carries grid and date and invalidates stale selections. Trace: `frontend/src/planningContext.js; frontend/src/App.jsx; api/routers/planning.py`.

## 13. Deployment

```mermaid
flowchart TD
  N0["Browser"] --> N1["Vite or hosted frontend"] --> N2["Uvicorn FastAPI"] --> N3["Local release files"]
```

Local dev proxy forwards API traffic. Nixpacks defines a separate backend start command. Live hosted status is unverified. Trace: `frontend/vite.config.js; frontend/src/api.js; nixpacks.toml`.

## 14. Reliability

```mermaid
flowchart TD
  N0["Active registry and manifests"] --> N1["Check data and model provenance"] --> N2["Report availability and limits"] --> N3["Reliability dashboard"]
```

Mode, observations, QA, training and uncertainty are surfaced at city scope. Trace: `models/tapas_reliability.py; api/routers/planning.py:city_reliability; frontend/src/pages/ProductPages.jsx`.

# Technology stack {#chapter-14}
A data product holds observations, an algorithm defines a procedure, a library implements tools, and a framework structures an application. Their roles differ.

| Layer | Confirmed technologies and use | Evidence |
|---|---|---|
| Languages | Python for acquisition, analytics and API. JavaScript/JSX and CSS for interactive UI. | `pipeline/`, `models/`, `api/`, `frontend/src/` |
| Physical observations | Landsat Level-2 surface temperature and Sentinel-2 L2A reflectance. | `pipeline/tapas_real.py`, active quality JSON |
| Catalog | pystac-client queries STAC. planetary-computer signs asset URLs. | `requirements-satellite.txt`, `open_catalog`, `read_band` |
| GIS | GeoPandas handles geometries and tables, Shapely intersects and joins shapes, PyProj transforms coordinates, Rasterio/GDAL reads and warps rasters. Rasterstats exists in historical acquisition dependencies. | `pipeline/tapas_real.py`, `pipeline/fetch_real_lst.py`, `models/tapas_inventory.py` |
| Numerical computation | NumPy arrays and random draws, pandas tabular joins, SciPy statistics, sparse graphs and linear programming. xarray appears in historical weather processing. | `models/tapas_hotspots.py`, `models/tapas_optimizer.py`, `pipeline/04_extract_weather.py` |
| Prediction | scikit-learn Ridge, median imputation and grouped evaluation. XGBoost fits trees. | `models/tapas_train.py` |
| Explainability | Active exact TreeSHAP via XGBoost. The separately declared SHAP library also supports historical tooling. | `models/tapas_train.py:tree_shap`, `models/train_hotspot.py` |
| Optimization | In-repo NSGA-II-style evolution plus SciPy HiGHS feasibility seeding. | `models/tapas_optimizer.py` |
| Backend | FastAPI routes, Pydantic validators and Uvicorn process. | `api/main.py`, `api/schemas.py`, `nixpacks.toml` |
| Frontend | React components and hooks, Vite toolchain, React Router, Lucide icons, Recharts. | `frontend/package.json`, `frontend/src/App.jsx` |
| Web maps | MapLibre GL with react-map-gl, deck.gl overlays, resilient basemap fallback. | `frontend/src/pages/MapView.jsx`, `frontend/src/components/ResilientBasemap.jsx` |
| Files | GeoParquet via PyArrow, JSON reports and model state, GeoJSON maps, CSV export, GeoTIFF source imagery. | `pipeline/tapas_real.py`, `api/routers/planning.py` |
| Deployment | Nixpacks Python/GDAL/GEOS/PROJ and Uvicorn startup, Vite development proxy and configurable frontend API origin. Hosted service availability is unverified. | `nixpacks.toml`, `frontend/vite.config.js`, `frontend/src/api.js` |
| Tests | Python unittest, FastAPI TestClient, Node test runner and ESLint. Optional dev metadata lists pytest and httpx. | `tests/`, `frontend/tests/`, `pyproject.toml` |

OSM means OpenStreetMap. Selected infrastructure caches use OSM features and are distinct from satellite data. Dependencies are a declaration of availability. Imported packages and active artifacts establish actual use.

# Backend API and frontend implementation {#chapter-15}
A REST API exposes data and operations through HTTP. A GET reads information such as a map. A POST submits a JSON request body such as a scenario. JSON is a text representation of structured data. Uvicorn accepts the HTTP request, FastAPI matches the route, Pydantic checks typed inputs, and city dependencies resolve the city. Loaders read the selected release or model artifact. A handler returns JSON, GeoJSON or CSV, or raises a typed HTTP error for invalid or unavailable inputs. Frontend handlers render loading, errors and availability separately.

Vite proxies `/api` and `/health` locally. Separate hosting uses `VITE_API_BASE_URL`. `App.jsx` sets a finite city-list timeout with `AbortSignal.timeout`. Acquisition has separate STAC and raster request timeouts. No universal API request deadline is asserted. FastAPI's generated OpenAPI schema provides exact defaults and enum constraints. The table inventories declared application routes. City dependencies appear under their Python argument names.

| Endpoint | Method | Handler and purpose | Inputs | Response family | Source |
| --- | --- | --- | --- | --- | --- |
| `/api/v1/cities` | GET | get_cities | None | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:49` |
| `/api/v1/overview` | GET | get_overview | mode (Literal['synthetic_demo', 'observed_data']), city_id (str) | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:62` |
| `/api/v1/validation` | GET | get_validation | city_id (str) | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:105` |
| `/health` | GET | health_check | None | City metadata, dashboard overview, validation metadata or service health. | `api/main.py:124` |
| `/api/v1/drivers` | GET | get_drivers | city_id (str), grid_id (Optional[str]) | Historical model contribution information. | `api/routers/drivers.py:20` |
| `/api/v1/drivers/hotspot-drivers` | GET | get_hotspot_drivers | city_id (str) | Historical model contribution information. | `api/routers/drivers.py:52` |
| `/api/v1/grid` | GET | get_grid | city_id (str), tier (Optional[str]), bbox (Optional[str]) | Grid GeoJSON or grid statistics. | `api/routers/grid.py:16` |
| `/api/v1/grid/stats` | GET | get_grid_stats | city_id (str) | Grid GeoJSON or grid statistics. | `api/routers/grid.py:56` |
| `/api/v1/hotspots` | GET | get_hotspots | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:23` |
| `/api/v1/hotspots/gi-star/stats` | GET | get_gi_star_stats | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:115` |
| `/api/v1/hotspots/gi-star` | GET | get_gi_star_map | observation_date (date \| None), city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:131` |
| `/api/v1/hotspots/observed` | GET | get_observed_map | observation_date (date \| None), city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:153` |
| `/api/v1/hotspots/persistence` | GET | get_persistence | city_id (str) | Observed or statistical GeoJSON, persistence or dated analysis statistics. | `api/routers/hotspots.py:177` |
| `/api/v1/ml/status` | GET | status | mode (ml.Mode), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:14` |
| `/api/v1/ml/metrics` | GET | metrics | mode (ml.Mode), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:19` |
| `/api/v1/ml/drivers` | GET | drivers | mode (ml.Mode), variant (ml.Variant), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:32` |
| `/api/v1/ml/explain` | GET | explain | mode (ml.Mode), variant (ml.Variant), grid_id (str), observation_date (date \| None), city (str) | Availability, validation metrics, feature importance or local explanation. | `api/routers/ml.py:49` |
| `/api/v1/optimization/config` | GET | configuration | None | Configuration or feasible/nondominated portfolios. | `api/routers/optimization.py:13` |
| `/api/v1/optimization/run` | POST | run | request (optimizer.OptimizationRequest), city (str) | Configuration or feasible/nondominated portfolios. | `api/routers/optimization.py:22` |
| `/api/v1/reliability/cities` | GET | city_reliability | None | Reliability data or planning report JSON/CSV. | `api/routers/planning.py:102` |
| `/api/v1/reports/generate` | POST | generate_report | request (ReportRequest), format (Literal['json', 'csv']) | Reliability data or planning report JSON/CSV. | `api/routers/planning.py:308` |
| `/api/v1/scenarios/simulate` | POST | simulate_scenario | request (ScenarioRequest), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:19` |
| `/api/v1/scenarios/presets` | GET | get_presets | city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:43` |
| `/api/v1/scenarios/interventions` | GET | get_tapas_interventions | None | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:56` |
| `/api/v1/scenarios/feasibility` | GET | get_tapas_feasibility | grid_id (str \| None), cluster_id (str \| None), observation_date (date \| None), period_hours (float), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:66` |
| `/api/v1/scenarios/tapas/simulate` | POST | run_tapas_simulation | request (tapas_cooling.CoolingRequest), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:84` |
| `/api/v1/scenarios/priority` | GET | get_priority | grid_id (str), observation_date (date \| None), weights (str \| None), city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:96` |
| `/api/v1/scenarios/mapped-grids` | GET | get_mapped_grids | city_id (str) | Catalogue, presets, scenarios, screening, priority or mapped grid IDs. | `api/routers/scenarios.py:113` |

## Dashboard pages

| Page | Inputs and state | Primary dependencies |
|---|---|---|
| Overview `/` | City, summary, preview, acquisition trend | Overview, observed map, Gi* stats and persistence |
| Hotspot Explorer `/hotspots` | City, layer, date, grid or cluster | Hotspot observed, Gi*, persistence, feasibility and priority |
| AI Heat Drivers `/drivers` | City, mode, validation split, model variant, selected row | ML status, metrics, drivers and explain |
| Cooling Simulator `/scenarios` | Surface inputs, treatments, physical coefficients and mode | Interventions, feasibility and TAPAS simulate |
| Optimisation Lab `/optimization` | Budget, area, water, assumptions and portfolio selection | Optimization config and run |
| Planning Reports `/reports` | Grid or cluster, scenario and portfolio records | Reports generate, browser print and downloads |
| Data & Model Reliability `/reliability` | City coverage, QA and model status | Reliability cities, mapped grids |

React Router maps URLs to page components. App-level state owns city selection and planning records. `frontend/src/planningContext.js` carries the selected grid or cluster and acquisition date, rejects stale response contexts and clears dependent records on selection changes. Theme state is managed in `ThemeContext.jsx` and related modules. Recharts handles analytic graphs and MapLibre/deck.gl render geography. The browser fallback basemap is separate from analytic overlay data.

# Feature guide and user benefits {#chapter-16}
Choose a row based on the task you need to teach. Frontend files below are under `frontend/src/pages/` or `frontend/src/components/`. Backend evidence lives in `api/routers/` or `models/`. Map reset, full-screen toggle, expandable information, light and dark themes, searchable cities and navigation collapse help users manage screen space without altering the analysis.

| Feature | Input | Processing | Output and user benefit | Trace | Limitation |
| --- | --- | --- | --- | --- | --- |
| Overview | City and release | Overview aggregates latest supported date and platform counts | Temperature, coverage, heat preview and trend | ProductPages.jsx; api/main.py | Daily and platform denominators differ |
| Observed heat map | City/date | Render observed polygons and legend | Local temperature screening | MapView.jsx; hotspots.py | Cloud gaps may remain |
| Statistical layers | City/date and choice of layer | Use Gi* and FDR artifacts | Hot/cold cells and clusters | MapView.jsx; tapas_hotspots.py | Legacy layers have limited QA |
| Persistence | City with eligible dates | Join per-date permutation tests by grid | Frequency and recurrence class | MapView.jsx; tapas_persistence.py | Date-dependent, sensitive to radius |
| Heat drivers | Mode, variant, grid, date | Load model metrics and SHAP | Global importance and individual explanations | DriversView.jsx; tapas_reliability.py | Model associations |
| Infrastructure screening | One observed grid | Clip and union OSM, exclude overlaps | Mapped area and verification checklist | SurfaceEvidence.jsx; tapas_inventory.py | OSM coverage is incomplete |
| Priority score | Grid and editable weights | Weighted observed components | Screening rank and component values | MapView.jsx; tapas_inventory.py | Heuristic instead of probability |
| Cooling | Inputs and treatment | Energy and water accounting | Conditional change and assumed costs | CoolingScenario.jsx; tapas_cooling.py | Field efficacy unverified |
| Optimization | Constraints and interventions | Feasible seeds and NSGA-II | Portfolio trade-offs and Pareto chart | OptimizationLab.jsx; tapas_optimizer.py | Conditional and search dependent |
| Reports | Selected location and records | Generate from matched context | Site evidence and planning assumptions | ProductPages.jsx; planning.py | Availability controls sections |
| PDF printing | Generated report | Browser print action | Print or save as PDF | ProductPages.jsx | Browser pagination and saved output vary |
| CSV and JSON | Generated report or allocation | Serialize records and portfolio data | Spreadsheet-readable CSV or structured JSON | ProductPages.jsx; planning.py | Fields depend on records available |
| GeoJSON | Observed hotspot geometry | Download compatible geospatial export | Import into external GIS | ProductPages.jsx | Availability depends on layer |
| Reliability | City | Display QA, coverage and eligibility | Review evidence before decisions | ProductPages.jsx; planning.py | No calibrated uncertainty advertised |
| Synthetic demonstration | Explicit mode | Use isolated historical generated features | Demonstrate workflows | DriversView.jsx; tapas_train.py | No real-world performance claim |

The inventory clips input geometries to the grid in projected units, unions each surface type and separates overlapping candidate pools. Roads mapped as lines supply lengths. Explicit pavement polygons can supply a candidate area. Trees use a mapped park search envelope, and both roof interventions share the building footprint envelope. Water cooling has no automatic mapped candidate pool. No mapped feature should be read as authorization to intervene.

Priority is a weighted mean over available components, with defaults 0.30 positive anomaly, 0.30 recurrence, 0.20 significant hot flag, 0.15 candidate area and 0.05 infrastructure. Anomaly is clamped after dividing by 10°C. Candidate area is divided by 250,000 m² and capped at 1. Source presence is binary. Missing components are excluded from the denominator. Trace: `models/tapas_inventory.py:WEIGHTS,measures,evidence,priority`.

# Verified data coverage, results and achievements {#chapter-17}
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

# A real Pune grid from imagery to report {#chapter-18}
The observed grid is **pune-32643-500-774-4117** on **2026-04-30**. All its measurements, statistics and SHAP values below come from the active artifacts or inference. Intervention calculations are hypothetical.

1. **Scene selection.** Landsat scene `LC09_L2SP_147047_20260430_02_T1` supplies LST. Sentinel scene `S2B_MSIL2A_20260428T052639_R105_T43QCA_20260428T091040` supplies optical features from two days earlier.
2. **Pixel QA and grid.** The active 500 m UTM release records 289 aligned valid thermal samples, 100% thermal sample coverage and 100% optical sample coverage. Pixel time series and raw DN arithmetic for this grid were not reconstructed.
3. **Observation.** The valid thermal samples aggregate to **53.913°C**. Actual predictors were computed before model inference using chapter 4.
4. **Hotspot.** Daily Gi* is 6.465 and adjusted p is 1.06e-08. It belongs to `pune-2026-04-30-H008`. Recurrence is 5/5 valid dates.
5. **Prediction and explanation.** The unconstrained Pune model predicts **47.937°C**. Baseline is 43.556°C. Observed-minus-predicted residual is **+5.976°C**. This serving explanation is an illustration of model behavior.

| Predictor | Actual value | SHAP contribution °C |
| --- | --- | --- |
| ndbi_mean | 0.16521 | +4.25603 |
| frac_vegetation | 0.00000 | -0.44235 |
| estimated_albedo | 0.16047 | +0.21114 |
| ndwi_mean | -0.31333 | +0.20228 |
| ndvi_mean | 0.17304 | +0.15308 |
| frac_water | 0.00000 | +0.00044 |

6. **Screen.** Open mapped evidence. A building footprint can indicate a roof search envelope. Field staff still need roof condition, ownership, geometry and coating compatibility.
7. **Hypothetical scenario.** On the full 250,000 m² grid footprint, suppose 100 m² of roof is treated and solar irradiance is 600 W/m². Albedo increases from 0.2 to 0.6. Treated fraction of the grid is 0.0004. The average shortwave change is −0.096 W/m². With effective coefficient 20, conditional grid-average ΔT is −0.0048°C. A neighborhood or roof-only reference area would change the denominator and the meaning of the result.
8. **Hypothetical cost.** At ₹500/m² and ₹50/m²/year, 100 m² costs ₹50,000 installation and ₹5,000/year. The modelled reflective mechanism itself has zero water demand.
9. **Portfolio selection.** Hand the scenario inputs to the optimiser, retain budget and candidate cap, and compare its returned feasible options. At these rates, 80 m² of the same roof intervention costs ₹40,000 and gives −0.0768 W/m²; 100 m² costs more and removes more energy. These arithmetic comparison points illustrate the trade-off. They were not taken from an optimisation run for this handbook.
10. **Report.** Generate a report with this grid/date and selected actual scenario/portfolio records. Include the observed value, the model explanation, scenario assumptions and verification requirements. The earlier Chrome demo generated a planning report for this grid. This chapter's arithmetic is an additional teaching scenario.

Evidence: active Pune Parquet, Pune hotspot and persistence Parquet, `models/tapas_reliability.py:explain_cell`, and the run ID in chapter 17.

# Mathematical formula reference {#chapter-19}
Start by reading the units. A fraction is dimensionless, a surface flux is W/m² and a temperature change is in K or °C with the same numerical magnitude. The full derivations, variable definitions and implementation context are in chapters 3–12. Below, sample inputs are hypothetical.

| Equation | Formula and valid scope | Worked check and trace |
|---|---|---|
| Landsat conversion | $0.00341802D+149-273.15$ for QA-accepted DN in [293,61440] | DN 50000 → 46.751°C. `tapas_real.py:landsat_celsius` |
| Sentinel reflectance | $(D+o)/Q$ for positive DN, with metadata offset $o$ and quantifier $Q$ | $(3500-1000)/10000=0.25$. `sentinel_reflectance` |
| Normalized difference | $(a-b)/(a+b)$, valid positive denominator | NDVI NIR/red gives $(0.5-0.1)/0.6=0.667$. NDBI SWIR/NIR and NDWI green/NIR use the same operator. `ratio,optical_features` |
| Albedo estimate | $0.356B02+0.130B04+0.373B08+0.085B11+0.072B12-0.0018$ with bands as reflectance | All bands 0.2 gives 0.2014. Retain [0,1]. `optical_features` |
| Mean and coverage | Mean $\sum x_j/n_v$, sample coverage $n_v/n_s$, where $n_v$ is valid count and $n_s$ total labeled samples | 40 and 44 valid out of 4 → 42°C and 0.5. `aggregate` |
| City coverage | 100 times usable grid count divided by total possible grid count | 70/100 → 70%. `quality_report` |
| Vegetation and water | SCL class-4 or class-6 count divided by acceptable SCL count | 3 vegetation and 1 water among 5 → 0.6 and 0.2. `optical_features,aggregate` |
| LST anomaly | $x_i-\bar x$ relative to date mean | 45 − 41 = +4°C. `tapas_hotspots.py:analyze_date` |
| Gi* | $\sum w_{ij}(x_j-\bar x)/(s\sqrt{k_i(n-k_i)/(n-1)})$ | Four-cell example gives 1.643. Undefined in degenerate cases. `gi_star` |
| Two-sided normal inference | $2\Phi(-|z|)$, finite z | $z=1.96$ gives about 0.05 before correction. `analyze_date` |
| BH adjustment | Sorted $q_{(r)}=\min(1,\min_{j\ge r}mp_{(j)}/j)$ | [0.01,0.04,0.2] → [0.03,0.06,0.2]. `adjust_bh` |
| Permutation p | $(1+b)/(1+B)$, exceedances $b$, permutations $B$ | $b=0,B=999$ → 0.001. `tapas_persistence.py:permutation_significance` |
| Recurrence and Jaccard | Hot dates / valid dates. Jaccard $\lvert A\cap B\rvert/\lvert A\cup B\rvert$ | 2 of 3 → 0.667. Sets with 2 common among 5 combined → 0.4. `recurrence,publish_persistence` |
| Ridge | Squared residual sum plus $\alpha\sum\beta_j^2$ | Centered example slope 1.333. Library implementation called by `tapas_train.py:make_model`. |
| Boosting update | $\hat y_t=\hat y_{t-1}+\eta f_t(x)$ with learning rate $\eta$ | 42 + 0.1 × 3 = 42.3°C. Supporting library theory in chapter 7. |
| Monotonicity | When $a\le b$, a constrained nonincreasing feature must satisfy $f(a)\ge f(b)$ with others held fixed | A rise in NDVI from 0.2 to 0.4 can keep or lower the constrained prediction. `monotonic_vector` |
| SHAP | Weighted marginal contributions, then $\hat y=\phi_0+\sum\phi_j$ | 43 − 1.4 + 0.8 + 0.1 = 42.5°C. `tree_shap,explain_cell` |
| MAE, MSE, RMSE and R² | With errors $e_i=y_i-\hat y_i$, mean absolute error, mean squared error, its square root, and $1-\sum e_i^2/\sum(y_i-\bar y)^2$ | Errors [−1,2] give 1.5, 2.5 and 1.581. With actuals [40,44], R² is 0.375. `scores` reports MAE, RMSE and R². |
| Treated area | $A_t=A_a t$, relative footprint $f=A_t/A$ | 200 × 0.5 = 100 m², 100/1000 = 0.1. `tapas_cooling.py:record_effect` |
| Shortwave | Reflective $-S(a_1-a_0)f$, tree $-S(1-a_0)qmf$ | Examples give −24 and −18 W/m². `record_effect` |
| Latent term | $L_v e m f/(3600h)$ | 1 mm over six hours and 0.1 area fraction gives 11.34 W/m². `record_effect` |
| Net and temperature | $\Delta Q=\Delta Q_{SW}-Q_{LE}$, $\Delta T=\Delta Q/H_e$ | −24/20 = −1.2°C. `record_effect` |
| Water and cost | $W=emA_t/\eta_w+W_s$ and area × unit rate | 1 × 100 / 0.8 + 20 = 145 L. Rate ₹500 gives ₹50k. `record_effect` |
| Site priority | $\sum_{k\in O}w_kv_k/\sum_{k\in O}w_k$ over observed components $O$ | If only anomaly 0.6 and significant hot flag 1 exist in a simplified example, weights 0.3 and 0.2 give 0.76. `tapas_inventory.py:priority` |
| Portfolio | Minimize $x^TR$ over lower/upper bounds and linear constraints $Mx\le b$ | ₹500/m² and ₹50k cap imply $x\le100$ m². Four objective columns and constraints are in chapter 12. `tapas_optimizer.py:coefficients,constraint_matrix,optimize` |

## Historical C1 feature transforms

The active real model uses the six optical features. Historical code additionally derives vegetation/impervious ratio $v/(i+0.01)$, green deficit $\max(0,1-v-p)$, thermal-mass proxy $d h_b$, cooling-potential proxy $(1-v)S$, and sky-view proxy $1-0.5h_b/h_{max}$ after the source's height preparation, defaulting to 1 for zero maximum. $v,i,p$ are vegetation, impervious and park fractions, $d$ is generator building density and $h_b$ is building height. These are engineered proxies. For $v=0.25,i=0.50,p=0.10,S=600$, the ratio is 0.490, deficit 0.65 and cooling-potential proxy 450. See `pipeline/feature_transforms.py:compute_derived_features` and callers in `models/simulate.py`. The handbook enumerates active scientific equations and principal historical feature transforms. Internal library update equations and every historical generator constant are outside this formula reference.

# Research gap and contribution {#chapter-20}
A heat map shows a temperature distribution. A field team also needs to know whether heat recurs, which inputs influence a model estimate, which surfaces warrant inspection and which actions fit limited resources. A standalone model may give a prediction without supplying this planning context.

TAPAS integrates daily and recurring hotspot evidence, explicit source quality, interpretable real-data and demonstration modes, mapped intervention envelopes, conditional simulation and constrained portfolio search. Its practical contribution is a continuous analyst workflow. Its scientific contribution in the current prototype is the explicit evaluation and evidence separation, including spatial and temporal splits, sensitized recurrence and physically motivated tree constraints. Its software contribution is the shared city/date/grid context across independent modules and report generation.

The comparison is against a generic baseline heat-map workflow. No exhaustive literature review or claim of global novelty was performed for this repository handbook. Satellite processing, Gi*, tree boosting, SHAP and NSGA-II have established origins. The team should present the particular integration and validation evidence.

Trace: `frontend/src/planningContext.js`, `api/routers/planning.py:planning_report`, `docs/PHASE_6_PRODUCT_INTEGRATION.md`, `docs/PHASE_11_INTERVENTION_FEASIBILITY.md`.

# Limitations and follow-up studies {#chapter-21}
A strong demo names what the system can establish and what requires additional data.

| Current limitation | Effect | Future work |
|---|---|---|
| Clouds and missing samples | Varying coverage across study extents and dates. | Acquire additional eligible dates and document factors contributing to masked samples. |
| Pixel and grid scales | Within-square variation is averaged. Thermal pixel spacing differs from native sensor detail. | Quantify sensitivity across scales and validate against higher-resolution reference data. |
| Optical and thermal mismatch | Nonidentical dates can miss recent land or weather changes. | Set and validate tighter time matching or add date sensitivity analysis. |
| Limited seasons and two ML cities | Models have limited evidence for transfer and annual variation. | Expand powered tests across seasons and geographies. |
| Missing meteorology and morphology | Optical variables capture incomplete causes of heat. | Independently validate weather, material, height, shade and terrain features. |
| LST and human exposure | Surface temperature alone cannot determine comfort or health risk. | Pair air temperature, humidity, wind and radiation with exposure data. |
| Proxy and correlated features | SHAP decomposes model output. | Use field designs and controlled interventions for causal estimates. |
| Assumption-based physics | Effective coefficient and parameter choices change outputs. | Calibrate against instrumented pilots across sites and conditions. |
| Predictive uncertainty unavailable | No calibrated interval is served for active models. | Reserve independent calibration units and verify empirical coverage. |
| Sparse mapped evidence | Candidate envelopes may omit or overstate usable infrastructure. | Conduct surveys with owners and engineering staff. |
| Costs are assumptions | Estimates vary by scope and local market. | Collect contractor quotes and lifecycle costs. |
| Synthetic mode | Demonstrates workflow under generated assumptions. | Keep visible labels and report empirical data separately. |
| Local development uptime | Launch sessions can stop while browser tabs stay open. | Run frontend and backend from persistent terminals during the demo. |

# Glossary {#chapter-22}
Use this glossary when a term appears before it feels familiar. The technical definition explains the simple analogy.

| Term | Full form or plain name | Technical definition | Analogy | TAPAS relevance |
| --- | --- | --- | --- | --- |
| AI | Artificial intelligence | Computer methods for tasks such as pattern recognition | Assistant recognizing a pattern | Field containing TAPAS machine learning |
| Albedo | Albedo | Reflected fraction of incoming solar energy | White shirt in sunlight | Optical estimate and scenario input |
| API | Application programming interface | Contract for structured software requests | Restaurant menu | Connects dashboard and backend |
| Atmospheric UHI | Atmospheric urban heat island | Urban versus reference air temperature contrast | Warmer evening downtown | Context for heat analysis |
| BH | Benjamini–Hochberg | Ordered adjustment controlling false discovery rate under applicable conditions | Ranking alarm thresholds | Daily and permutation inference |
| Bias term | Model baseline | Intercept or reference output for an additive explanation | Starting bank balance | Last TreeSHAP column |
| Boosting | Gradient boosting | Sequentially fitting learners to improve an objective | Successive revisions | XGBoost training |
| Cloud masking | Cloud masking | Exclusion using flags or classifications | Ignoring a dirty camera patch | Prevents many invalid samples |
| COG | Cloud Optimized GeoTIFF | Tiled raster with efficient partial HTTP access | Read one chapter instead of downloading a book | Satellite asset access |
| Cross-validation | Cross-validation | Repeated fit and evaluation on held-out folds | Several practice exams | Spatial blocked evaluation |
| CRS | Coordinate reference system | Coordinate convention and geodetic reference | Map's ruler and origin | Distances and area in projected units |
| CSV | Comma-separated values | Delimited tabular text | Spreadsheet without formatting | Report allocations export |
| Decision tree | Decision tree | Recursive rule partitions and leaf predictions | Questionnaire branching | XGBoost base model |
| DN | Digital number | Encoded raster sample value | Reading before unit conversion | Calibrate reflectance and temperature |
| Emissivity | Surface emissivity | Thermal emission relative to a blackbody | Materials glow differently at equal temperature | Upstream temperature retrieval context |
| ET | Evapotranspiration | Evaporation plus plant transpiration | A drying wet cloth cools | Latent term in planning scenario |
| FastAPI | FastAPI | Python HTTP application framework | Reception desk routing requests | Backend endpoints |
| FDR | False discovery rate | Expected false discovery proportion in a rejection set | False alarms among alarms raised | Multiple-comparison adjustment |
| GDAL | Geospatial Data Abstraction Library | GIS raster and vector I/O and transformation stack | Adapter for many map formats | Rasterio backing and deployment |
| Generalization | Generalization | Performance beyond training samples | Homework knowledge applied on an exam | Holdout evaluation |
| GeoJSON | Geographic JSON | JSON geometry and feature format | Map points and polygons in text | Interactive maps and export |
| GeoPandas | Geospatial pandas | Table library with coordinate-aware geometries | Spreadsheet with shapes | GeoParquet and GIS processing |
| GeoParquet | Geospatial Parquet | Columnar storage with geometry metadata | Compact indexed reference binder | Active city release |
| GeoTIFF | Geographic Tagged Image File Format | Raster image file with georeferencing | Image with a map ruler | Satellite asset format |
| Gi* | Getis–Ord Gi star | Standardized local concentration statistic including the focal observation | Warm houses in a block | Daily significant hotspots |
| GIS | Geographic information system | Tools for spatial data and analysis | Stack of map overlays | Core workflows |
| Grid-date record | Grid-date record | One spatial cell on one acquisition day | One attendance entry per student per day | Dataset counting unit |
| Heat stress | Heat stress | Physiological burden from environmental and personal factors | Humid windless afternoon | Background, distinct from LST |
| Hotspot | Statistical hotspot | Spatial concentration of high values passing an inferential threshold | Several nearby hot blocks | Gi* and persistence |
| HTTP | Hypertext Transfer Protocol | Web request/response protocol | Order form and reply | Browser–API traffic |
| Hyperparameter | Hyperparameter | Setting selected before fitting | Oven setting before baking | Tree depth, learning rate and number of trees |
| Imperviousness | Impervious surface fraction | Share of surface resistant to infiltration | Concrete compared with soil | Historical and declared model feature |
| JSON | JavaScript Object Notation | Text encoding of structured objects and arrays | Labelled form | API data and metadata |
| L2A | Level-2A | Sentinel bottom-of-atmosphere reflectance product | Image corrected for atmospheric effects | Active optical predictors |
| Latent heat | Latent heat of vaporization | Energy per mass for phase change | Evaporation cooling | 2.45 MJ/kg assumption |
| Leakage | Data leakage | Test information reaching training or prefit transforms | Seeing exam questions beforehand | Prevented by split design with stated limitations |
| LST | Land surface temperature | Radiometric surface skin temperature | Infrared reading of a roof | Observed target and map |
| LULC | Land use and land cover | Human purpose and physical material categories | Park use and grass cover | SCL proxies and historical workflow |
| MAE | Mean absolute error | Average absolute residual | Mean distance from the target | Accuracy in °C |
| MapLibre GL | MapLibre graphics library | Interactive browser map renderer | Zoomable paper map | Basemap |
| ML | Machine learning | Models learned from data | Learning from examples | LST regression |
| MNDWI | Modified Normalized Difference Water Index | Green–SWIR normalized difference | Spectral water contrast | Supporting theory |
| MSE | Mean squared error | Average squared residual | Penalty amplifying big misses | Underlying RMSE theory |
| NDBI | Normalized Difference Built-up Index | SWIR–NIR normalized difference | Dry bright materials signal | Active predictor |
| NDMI | Normalized Difference Moisture Index | NIR–SWIR normalized difference | Moisture-related optical contrast | Supporting theory |
| NDVI | Normalized Difference Vegetation Index | NIR–red normalized difference | Green-leaf signal beyond visible color | Active predictor |
| NDWI | Normalized Difference Water Index | Green–NIR normalized difference in TAPAS | Optical contrast for water | Active predictor |
| NIR | Near infrared | Band region beyond visible red | Invisible light strongly reflected by foliage | Sentinel B08 |
| NSGA-II | Non-dominated Sorting Genetic Algorithm II | Evolutionary multiobjective search with rank and diversity | Compare many budget plans over several rounds | Portfolio engine |
| OSM | OpenStreetMap | Community mapping database | Volunteer city map | Selected infrastructure evidence |
| Pareto dominance | Pareto dominance | One solution is no worse on all objectives and better on at least one | Cheaper and equally effective option | Portfolio ranking |
| Pixel | Picture element | One raster sample | Square in a mosaic | Satellite imagery |
| Pydantic | Pydantic | Typed Python data validation | Form rules | Checks API inputs |
| QA | Quality assurance | Flags and gates for data acceptability | Inspection checklist | Landsat pixels and release metadata |
| Raster | Raster | Regular grid of sample values | Pixel mosaic | Satellite bands |
| React | React | JavaScript UI component library | Reusable display blocks | Frontend |
| Reflectance | Surface reflectance | Reflected to incident radiation fraction for a band | Brightness under defined illumination | Spectral input |
| Regression | Regression | Predict a continuous response | Forecast a numeric price | Predict LST |
| Ridge | Ridge regression | Least squares with squared coefficient penalty | Straight line with restrained slope | Baseline |
| RMSE | Root mean squared error | Square root of average squared residual | Typical error with larger misses emphasized | Report in °C |
| SCL | Scene Classification Layer | Sentinel scene category raster | Labels over a photograph | Validity mask and fractions |
| SHAP | SHapley Additive exPlanations | Additive model-output attributions | Split credit for a team outcome | Explains predictions |
| STAC | SpatioTemporal Asset Catalog | Metadata and search specification for geospatial assets | Catalog with location and date filters | Scene discovery |
| SUHI | Surface urban heat island | Urban–reference contrast in surface temperature | Pavement compared with rural grass | Scientific background |
| SWIR | Shortwave infrared | Infrared region responsive to moisture and material | Invisible contrast across surfaces | Sentinel B11 and B12 |
| TIR | Thermal infrared | Wavelength region carrying emitted thermal radiation | Thermal camera signal | Landsat temperature product |
| TreeSHAP | Tree SHAP | Efficient exact contribution calculation for trees under an explainer convention | Audit a branching prediction | Active booster API |
| UHI | Urban heat island | Urban warmth relative to a reference | A warmer urban core | Motivating phenomenon |
| UTM | Universal Transverse Mercator | Projected zone system in metres | Local metric map grid | Grid construction and neighborhoods |
| Uvicorn | Uvicorn | Python application server for FastAPI | Receives incoming web traffic | Runs backend |
| Vector | Vector geometry | Points, lines and polygons representing features | A route line on a map | Grid boundaries and roads |
| Vite | Vite | Frontend development server and build tool | Workbench and packaging station | Runs frontend and proxies development API |
| XAI | Explainable artificial intelligence | Methods exposing model behavior | Showing the work behind a result | SHAP chapters |
| XGBoost | Extreme Gradient Boosting | Regularized gradient-boosted tree implementation | Team of error-correcting trees | Real and synthetic models |
| Z-score | Standard score | Signed standardized statistic | Distance in standardized units | Gi* magnitude and sign |
| Zonal statistics | Zonal statistics | Raster reductions inside zones | Average readings within each ward | Grid aggregation |

# Viva and judge preparation with 105 questions {#chapter-23}
Use the short answers for rehearsal. For technical review, follow the corresponding formulas and evidence chapters.

## Beginner

**1. What is TAPAS?**

A decision-support dashboard linking satellite heat, model explanations and conditional planning options.

**2. What does TAPAS stand for?**

Thermal Analysis & Planning for Adaptive Sustainability.

**3. Who uses TAPAS?**

Urban planners, GIS analysts, students, researchers and evaluation teams.

**4. What is LST?**

Land surface temperature, the radiometric temperature of the viewed surface.

**5. What is an urban heat island?**

Urban warmth relative to a specified reference, measurement and time.

**6. What is surface UHI?**

A contrast in urban and reference surface temperatures.

**7. What is atmospheric UHI?**

Urban–reference contrast in air temperature.

**8. What is an urban heat hotspot?**

A location of elevated heat or, statistically, an unusually warm neighborhood under a test.

**9. What is remote sensing?**

Measuring an object or surface from a distance using a sensor.

**10. What is a satellite band?**

A range of wavelengths sampled by the sensor.

**11. What is NDVI?**

Normalized Difference Vegetation Index, based on near infrared and red reflectance.

**12. What is NDBI?**

Normalized Difference Built-up Index, based on shortwave infrared and near infrared.

**13. What is NDWI in TAPAS?**

The green-minus-NIR normalized difference for water-related contrast.

**14. What is albedo?**

The fraction of incoming shortwave energy reflected by a surface.

**15. What is evapotranspiration?**

Evaporation plus plant transpiration.

**16. What is a pixel?**

One sample on a regular image lattice.

**17. What is a grid cell?**

A mapped analysis square containing or summarizing satellite samples.

**18. What is a grid-date observation?**

One observed grid cell and one acquisition date.

**19. What is QA?**

Quality assurance, including flags and checks that determine which observations qualify.

**20. What is a candidate surface?**

A mapped or assumed envelope that can be investigated for treatment.

## Intermediate

**21. Why use Landsat?**

Its calibrated Level-2 surface-temperature product provides the observed target.

**22. Why use Sentinel-2?**

Its optical bands provide vegetation, water, built-up and reflectance predictors.

**23. What is the actual grid resolution?**

500 m for the active Pune and New Delhi releases.

**24. What does 30 m Landsat spacing mean?**

The product's delivery lattice. Native thermal sampling is coarser.

**25. What is a CRS?**

A convention that locates and measures coordinates on Earth.

**26. Why use a metric projection?**

It supports area in square metres and neighborhood distances in metres.

**27. What is temporal alignment?**

Matching optical imagery near a Landsat observation date.

**28. What happens if several Sentinel tiles intersect one city?**

The acquisition evaluates same-day mosaics and compares coverage.

**29. Why use median imputation in Ridge?**

It provides a robust fill learned within the fit partition.

**30. Why is XGBoost useful?**

Boosted trees model nonlinearities and interactions among predictors.

**31. Why train Ridge?**

It is a simple regularized comparison.

**32. Why use SHAP?**

It partitions model output into baseline and feature contributions.

**33. Why split by spatial blocks?**

Nearby and repeated grid cells can look alike and otherwise inflate validation scores.

**34. Why do both hot and cold statistics appear?**

Gi* is signed and tests unusually high or low neighborhoods.

**35. What is a recurring hotspot?**

A cell with adequate dates and enough significant hot occurrences under the frequency rule.

**36. Which interventions are available?**

Trees, cool roofs, green roofs, reflective pavement and water-based cooling.

**37. What is a planning report?**

A record tying selected site evidence to scenarios, portfolios and assumptions.

**38. How does road length differ from pavement area?**

A mapped centerline measures length. Area screening uses explicitly mapped polygons.

**39. Why include cost and water separately?**

A budget-feasible option can still exceed water or maintenance capacity.

**40. How do you compare dates on the UI?**

Select the city and switch acquisition dates in Hotspot Explorer.

## Advanced

**41. What is Gi*?**

A standardized weighted local sum relative to the global sample distribution.

**42. Does Gi* include the focal cell?**

Yes, the active binary weight matrix includes self.

**43. What does the default 750 m radius govern?**

Projected centroid distance for daily Gi* neighborhoods.

**44. Does 750 m also define the connected cluster boundary?**

Clusters instead use touching or almost-touching cell polygons.

**45. What is nominal significance?**

A statistical threshold before adjustment for the full set of tests.

**46. Why use BH FDR?**

Many cell tests are performed on a date, so adjustment reduces false discoveries under its applicable assumptions.

**47. What is the recurrence null?**

Exchangeability of observed temperatures over fixed valid positions for the permutation procedure.

**48. What is spatial leakage?**

Train/test sharing of correlated locations or the same registered grid across dates.

**49. How does temporal validation handle optical reuse?**

It purges earlier rows sharing Sentinel scenes with evaluation rows.

**50. What is joint holdout?**

Train on earlier dates and separate blocks, and evaluate later dates in held-out blocks.

**51. How is city transfer tested?**

Fit on one eligible city while testing on the other.

**52. What are actual constraints in the real feature vector?**

NDVI, albedo and vegetation fraction are nonincreasing. Three remaining features are unrestricted.

**53. What is XGBoost's contribution backend?**

The booster returns exact TreeSHAP values via pred_contribs.

**54. Are SHAP values the same as permutation importance?**

SHAP attributes prediction output. Permutation importance measures score change under feature shuffling.

**55. What is a feasible optimizer solution?**

An area allocation satisfying bounds, resource limits and the requested treatment and energy minima.

**56. Why seed with linear programming?**

It supplies plausible feasible starts using linearized per-area rates and constraints.

**57. What is crowding distance?**

A ranking aid that preserves diversity in objective space.

**58. Is NSGA-II a guarantee of the global Pareto frontier?**

The result is nondominated among evaluated feasible allocations under the request.

**59. How are competing roof allocations controlled?**

Both consume the shared roof pool capacity.

**60. What does the independence flag do?**

It permits mixed portfolios under explicit disjoint-area and independent-effect assumptions.

## Mathematics

**61. Calculate LST for DN 50,000.**

About 46.751°C after scaling and Kelvin conversion.

**62. What is NDVI for NIR 0.5 and red 0.1?**

0.667.

**63. What is NDBI for SWIR 0.3 and NIR 0.2?**

0.2.

**64. What is NDWI for green 0.25 and NIR 0.05?**

0.667.

**65. What is estimated albedo when all input reflectances are 0.2?**

0.2014.

**66. What if the ratio denominator is zero?**

The code returns missing for that sample.

**67. What coverage results from 2 valid samples of 4?**

50% sample coverage.

**68. How is temperature anomaly computed?**

Subtract the valid acquisition mean from one cell's temperature.

**69. What does a positive Gi* z-score imply?**

The weighted neighborhood is on the warm side of the global expectation.

**70. What is the smallest p-value with 999 permutations?**

0.001 with the add-one rule.

**71. What frequency is 3 hot dates out of 5 valid dates?**

0.6.

**72. What does alpha do in Ridge?**

It weights the squared coefficient penalty.

**73. How are SHAP contributions added?**

Baseline plus the sum equals the model prediction up to floating-point rounding.

**74. What is MAE for residuals [−1,2]?**

1.5°C.

**75. What is RMSE for residuals [−1,2]?**

Square root of 2.5, approximately 1.581°C.

**76. Can R² be negative?**

Yes, squared error can exceed the dataset-mean benchmark.

**77. What energy change follows for albedo increase 0.4 at 600 W/m² and 10% treatment?**

−24 W/m² across the reference footprint.

**78. What ΔT follows from −24 W/m² and a coefficient of 20?**

−1.2°C conditional surface-temperature change.

**79. What is irrigation demand for 1 mm across 100 m² at 80% efficiency?**

125 L before extra service water.

**80. What installation cost follows at ₹500/m² for 100 m²?**

₹50,000.

## Scientific validation

**81. What is confirmed about the active real row counts?**

Pune 9,890 and Delhi 32,552, for 42,442 QA-masked rows.

**82. Why is the pooled training count smaller?**

72 Delhi rows fail the optical predictor eligibility gate.

**83. How many verified acquisition dates are used per real-data city?**

Pune five and Delhi four.

**84. How many active real predictors enter training?**

Six optical predictors.

**85. Does 100% grid coverage mean all pixels are valid?**

Grid coverage measures qualifying cells, while sample coverage describes pixels within cells.

**86. Can the real model use temperature-derived predictors?**

Its feature contract avoids target-derived variables and uses optical inputs.

**87. Does a good spatial score imply a good temporal score?**

Each score addresses generalization under a different split.

**88. Are local SHAP explanations out-of-sample metrics?**

Local explanations describe fitted output for one record. Use held-out reports for performance.

**89. Can the constrained model lose to the unconstrained model?**

Yes. Physical priors change the learnable response and bias–variance trade-off.

**90. Why are there separate data modes?**

To preserve provenance and prevent synthetic demonstration results from being mistaken for observed performance.

**91. What is validation scope for cross-city results?**

Two city-to-city transfers between Pune and Delhi.

**92. What is a calibrated interval?**

An interval evaluated against independent residuals to establish empirical coverage.

**93. Are prediction intervals available?**

The shipped real release does not advertise calibrated uncertainty.

**94. Is sensitivity to the heat-transfer coefficient a confidence interval?**

It is scenario variation across supplied coefficient values.

**95. What remains unverified after the tests were run?**

An active Python test-client dependency blocked six module imports. Historical test counts are separate.

## Challenging judge questions

**96. Why not plant trees everywhere?**

**Spoken answer.** A mapped park is a search envelope. Planting depends on roots, space, ownership and water.

**Technical answer.** Tree cooling combines shade and evaporation under stated inputs. Field staff must assess utilities, survival, mature canopy, irrigation and maintenance.

**97. Does SHAP prove causation?**

**Spoken answer.** SHAP explains the model prediction.

**Technical answer.** The estimated contributions depend on chosen predictors, their dependencies, the trained trees and reference conventions. A causal claim needs an appropriate design and field evidence.

**98. Can TAPAS guarantee temperature reduction?**

**Spoken answer.** It reports conditional surface changes.

**Technical answer.** The energy calculation varies with irradiance, area, albedo, ET and effective transfer. Verified change requires instrumented before/after or controlled observations.

**99. Why does the constrained model perform differently?**

**Spoken answer.** A physical prior restricts how the model fits.

**Technical answer.** The prior can suppress noise or remove patterns useful in a particular split. Compare variants within the same held-out rows and report chapter 17 metrics.

**100. Why is LST different from air temperature?**

**Spoken answer.** LST measures a surface. A weather station measures surrounding air.

**Technical answer.** The radiometric mixture includes roofs, soil or canopy. Human comfort also depends on radiation, humidity, wind, clothing and activity.

**101. Are all 20 cities scientifically validated?**

**Spoken answer.** Two cities have active QA-masked real ML releases.

**Technical answer.** Other registry entries have distinct legacy or unavailable states. Some legacy cities support exploratory statistics. None should inherit Pune or Delhi model scores.

**102. Why should a planner trust TAPAS?**

**Spoken answer.** The planner can inspect provenance and assumptions.

**Technical answer.** A report carries source dates, QA, validation scope and site evidence. Candidate envelopes and conditional outputs support pilot screening and independent verification.

**103. How is it different from an ordinary GIS dashboard?**

**Spoken answer.** The selected hotspot carries through explanation, scenarios, portfolio search and reporting.

**Technical answer.** The application connects independent analyses in shared city/date/grid context and exposes trade-offs and availability.

**104. How do you know a recommendation is feasible?**

**Spoken answer.** We check the request against mapped or assumed area and resource bounds.

**Technical answer.** Structural, legal, material and operating conditions still require field verification. Optimizer feasibility pertains to its mathematical constraints.

**105. What if satellite data is missing?**

**Spoken answer.** The interface shows unavailability or partial coverage, and hypothetical planning can remain available.

**Technical answer.** Invalid pixels and unavailable optical data have separate paths. The system carries masked observations and training gates and keeps synthetic mode explicitly labelled.

# Presentation and live demonstration guide {#chapter-24}
## 30-second explanation

“When a city sees a hot area on a map, that is only the start of a planning decision. TAPAS uses real satellite observations to find recurring surface heat, explains a model prediction for the selected grid, and lets planners compare conditional interventions under area, cost and water constraints. The output is a report with evidence, assumptions and field checks. Our active real-data models cover Pune and New Delhi.”

## One-minute pitch

“Imagine Pune can fund only one cooling pilot. Which hotspot should the team survey first, and which interventions are worth investigating? TAPAS starts with dated, quality-masked Landsat surface temperatures and adds Sentinel-2 features such as vegetation and water indices. It identifies significant clusters and tracks recurrence. For a chosen grid, the model explanation shows which inputs contributed to the prediction. The planner can examine mapped evidence, compare cool roofs or other options, set a budget and water limit, then export a report. Our current verified releases contain 42,442 observations across two cities. The simulator estimates conditional surface change and the report shows what still needs field verification.”

## Three-minute explanation

- **0:00–0:35.** Pose the one-pilot question and explain surface temperature with the example of warm pavement and shaded grass. State why decisions require both repeated evidence and feasible surfaces.
- **0:35–1:20.** Explain the two satellite sources and 500 m grid. Open Pune and switch dates. Show a statistical cluster and the persistence layer. Explain that a hotspot is a warm neighborhood against the date's reference distribution.
- **1:20–2:05.** Select one grid. Open AI Heat Drivers. Say how NDVI represents vegetation and how SHAP features add to a baseline prediction. Point out the validation split and the real-versus-synthetic label.
- **2:05–3:00.** Show one intervention and its conditional change, two objective trade-offs, and the report. Close by explaining what a site survey would verify.

## Five-minute technical presentation

- **0:00–0:40. Problem and contribution.** Heat mapping plus screening, conditional scenarios and portfolio choices.
- **0:40–1:30. Data and statistics.** Landsat QA to 500 m grid means, Sentinel reflectance predictors, Gi* with FDR, and recurrence.
- **1:30–2:20. ML and evidence.** Compare Ridge, XGBoost and constrained XGBoost using spatial and temporal validation. Show the actual split and one metric. Present SHAP as model explanation.
- **2:20–3:35. Scenario and optimisation.** Demonstrate albedo, area and coefficient inputs. State the units and signed change. Compare feasible portfolios and requirements for mixed effects.
- **3:35–5:00. Reporting and limitations.** Generate the report, show real coverage and missing evidence. State two-city scope, local model residual and verification needs.

## Ten-minute detailed presentation

- **Minutes 0–1.** User story, motivation and goals.
- **Minutes 1–2.** Architecture and separation of offline data from request-time services.
- **Minutes 2–3.** Landsat/Sentinel products, QA, optical matching, coverage and grid resolution.
- **Minutes 3–4.** Date switching, Gi*, corrected significance and recurrence.
- **Minutes 4–5.** Independent evaluation splits and model comparison.
- **Minutes 5–6.** Monotonicity with one signed SHAP example.
- **Minutes 6–7.** Actual site evidence and physical scenario inputs.
- **Minutes 7–8.** Conditional flux and temperature change and NSGA-II trade-offs.
- **Minutes 8–9.** Report and reliability dashboard.
- **Minutes 9–10.** Limitations, pilot verification and final message.

## Live demo

Open two persistent Mac Terminal windows. In the first run:

```sh
cd /Users/rudra/Downloads/urban-heat-mitigation-main
/opt/anaconda3/envs/tapas/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8022
```

In the second run:

```sh
cd /Users/rudra/Downloads/urban-heat-mitigation-main/frontend
TAPAS_API_TARGET=http://127.0.0.1:8022 npm run dev -- --host 127.0.0.1 --port 5189 --strictPort
```

1. Open [TAPAS Overview](http://127.0.0.1:5189/). Verify Pune, observed temperature, date and status. Demonstrate that platform totals differ from selected-city metrics.
2. Select Hotspot Explorer. Switch two dates, then show observed, significant and persistent layers. Reset view if needed.
3. Select a grid. Prefer the case-study grid if it can be identified easily. Follow Explain Heat Drivers and confirm the location and real-data mode.
4. Open the cooling simulator with the same context. Choose a cool roof or tree scenario, show the availability label, enter rehearsed inputs and run. Say the reference area out loud.
5. Transfer the scenario or keep the same site in Optimisation Lab. Set budget/area and compare two returned portfolios. Point to cost, water, maintenance and energy axes or details.
6. Select a portfolio and generate a planning report. Show field checks and evidence limitations.
7. Switch to Delhi to show partial dated coverage and to an unavailable city to show honest status handling. If a live step stalls, show the previously generated report and keep the outage separate from the scientific validation.

Suggested responsibilities are problem and user story, remote sensing and hotspot detection, model and validation, and demonstrator for intervention and reporting. Combine roles for smaller teams.

Memorize **20 selectable cities, two real ML cities, 42,442 QA-masked rows, 500 m, six optical features, five Pune dates, four Delhi dates**. Remember NDVI, $T_C=0.00341802D+149-273.15$, SHAP addition, and $\Delta T=\Delta Q/H_e$. Avoid calling LST air temperature, SHAP an intervention effect, platform coverage full validation, or coefficient sensitivity a confidence interval.

## Slide-by-slide content

| Slide | Title | Core content |
| --- | --- | --- |
| 1 | Introduction | TAPAS full form and single-sentence purpose |
| 2 | Motivation | One funded cooling pilot and many candidate areas |
| 3 | Research gap | Connect heat evidence to planning inputs and trade-offs |
| 4 | Objectives | Locate, explain, screen, compare and report |
| 5 | Proposed solution | Walk through the grid-level workflow |
| 6 | Architecture | Offline releases and artifacts flow into FastAPI and React |
| 7 | Technology stack | Group libraries by GIS, modelling, API, web and storage |
| 8 | Satellite data | Landsat measures surface temperature, Sentinel contributes optical features |
| 9 | Data processing | QA, projection, date matching and 500 m aggregation |
| 10 | Feature engineering | Show NDVI with simple values and list the six features |
| 11 | Hotspot detection | Gi*, FDR, clusters and recurrence |
| 12 | Machine learning | Ridge baseline and two XGBoost variants |
| 13 | Physics-informed ML | Show the real monotonic vector and holding-other-features-fixed interpretation |
| 14 | Explainable AI | Add signed contributions to a baseline on the Pune case |
| 15 | Cooling simulation | Area, albedo or evaporation and assumptions drive conditional change |
| 16 | Optimization | Pareto trade-offs under budgets and shared surfaces |
| 17 | Results | Coverage and held-out metrics with scopes |
| 18 | Application demonstration | One hotspot through report generation |
| 19 | Innovation | Evidence-to-report integration and traceability |
| 20 | Limitations and future scope | Field checks, air exposure data and expanded validation |
| 21 | Conclusion | Prioritize a site to investigate and compare testable options |

# Implementation evidence and audit scope {#chapter-25}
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
