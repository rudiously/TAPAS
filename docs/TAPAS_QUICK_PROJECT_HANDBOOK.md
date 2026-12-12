# TAPAS Quick Project Handbook {#chapter-1}

**Thermal Analysis & Planning for Adaptive Sustainability**  
Five-page study guide for the presentation and viva

## 1 · What problem does TAPAS solve?

A city with funding for one cooling pilot needs to decide **which places to inspect and which interventions to compare**. A heat map shows where surfaces were warm on one date. TAPAS adds neighborhood-level hotspot tests, checks whether hotspots recur, explains model predictions, compares cooling scenarios under practical limits, and generates a planning report. This supports municipal pilot screening, site surveys, and budget discussions.

| Term | What it means and why it matters |
|---|---|
| **Urban heat island (UHI)** | An urban area can be warmer than a specified reference area. TAPAS examines heat patterns within cities. Measuring a city–rural contrast would require a defined rural reference. |
| **Land surface temperature (LST)** | The temperature of the surface the satellite sees, such as roofs, ground or canopy. TAPAS maps and predicts LST in °C. A weather station measures **air temperature**. Heat stress also depends on factors such as humidity, wind and radiant exposure. |
| **Heat hotspot** | A statistical hotspot is a cell whose neighborhood is unusually warm for that acquisition. A single high reading alone does not establish this. |
| **Remote sensing** | Measuring an area from a distance. Satellites record reflected light or emitted thermal radiation in wavelength ranges called bands. |
| **Landsat 8/9** | Supplies the calibrated surface-temperature product used as the observed target. The 30 m product spacing differs from the coarser native thermal sampling. |
| **Sentinel-2** | Supplies reflected-light measurements for vegetation, built-up, water and reflectivity features. TAPAS obtains thermal surface temperature from Landsat. |
| **Raster, vector and grid cell** | A raster is a picture-like array of values. A vector stores shapes such as polygons. TAPAS summarizes raster samples within **500 m square cells**. One observed square on one date is a grid-date record. |
| **Cloud and QA masking** | Quality assurance (QA) flags help exclude unusable samples such as cloud, shadow and fill. TAPAS summarizes pixels that pass the checks. |
| **NDVI** | Normalized Difference Vegetation Index compares near-infrared and red reflectance. Higher values often indicate greener vegetation. |
| **NDBI** | Normalized Difference Built-up Index compares shortwave infrared and near infrared. Dry soil can give a built-up-like signal. |
| **NDWI** | Normalized Difference Water Index here compares green and near infrared. It helps describe water-related surface differences. NDMI, a moisture index, is absent from the active six predictors. |
| **Albedo** | Fraction of incoming sunlight reflected. TAPAS estimates a reflectance-based proxy and separately lets users specify material albedo for a scenario. |
| **Evapotranspiration** | Water evaporates from surfaces and leaves through plants. This consumes energy, which TAPAS represents with a latent cooling term. |
| **Urban morphology** | The shape, height and arrangement of buildings and streets affect shade and airflow. It is context for interpretation. Verified height and street geometry are absent from the active predictor set. |

# System workflow and tools {#chapter-2}

## 2 · How data gets from satellites to a report

Satellite processing and analysis run before serving. Hotspot statistics and machine learning branch from prepared records. Users can run planning scenarios without an AI prediction.

```mermaid
flowchart TD
  L["Landsat temperature and QA"] --> Q["Mask and align"]
  S["Sentinel optical bands"] --> F["Mask and compute features"]
  Q --> G["500 m grid-date records"]
  F --> G
  G --> H["Gi* hotspots and recurrence"]
  G --> M["Train and validate LST models"]
  M --> X["SHAP explanations"]
  H --> A["FastAPI and React dashboard"]
  X --> A
  A --> C["Cooling scenario with user assumptions"]
  C --> O["NSGA-II portfolio comparison"]
  O --> R["Planning report"]
  C --> R
```

| Stage | Input → processing → output |
|---|---|
| Prepare observations | Dated raster scenes → mask, project, align and average valid samples → observed temperature per grid-date. |
| Engineer features | Sentinel reflectance and scene classes → indices, estimated albedo and class fractions → six model inputs. |
| Detect and explain heat | Observed temperatures → daily statistics and recurrence. Paired observations and features → trained regression and SHAP contributions. |
| Test interventions | Chosen site or hypothetical footprint, treatment and physical assumptions → estimated energy, temperature, cost and water changes. |
| Compare and report | Scenario rates and resource limits → feasible portfolios. Users select a portfolio or a standalone scenario for a report. |

**Dashboard tour.** **Overview** summarizes city data and maps. **Hotspot Explorer** switches dates and layers and selects a grid or cluster. **AI Heat Drivers** shows validation and SHAP. **Cooling Simulator** tests one or more measures. **Optimization Lab** compares budget and surface-use trade-offs. **Planning Report** brings the chosen site, evidence and assumptions into a printable document. **Data and Model Reliability** shows coverage, QA and model availability.

| Technology | Purpose in TAPAS |
|---|---|
| Python, pystac-client, planetary-computer | Discover and access Landsat and Sentinel assets. |
| Rasterio, GeoPandas, Shapely, PyProj, PyArrow | Read imagery, handle geometry and coordinates, and store GeoParquet releases. |
| NumPy, pandas, SciPy | Process arrays and tables, run spatial statistics, and seed feasible portfolios. |
| scikit-learn, XGBoost | Fit Ridge and tree models. XGBoost also computes TreeSHAP contributions. |
| FastAPI, Pydantic, Uvicorn | Validate requests and serve observed layers, metrics, scenarios and reports. |
| React, Vite, React Router | Build and navigate the web interface. |
| MapLibre GL, deck.gl, Recharts | Render basemaps, geospatial overlays and charts. |

# Algorithms and equations {#chapter-3}

## 3 · What TAPAS calculates

**Satellite and features.** After QA, $T=0.00341802D+149-273.15$ converts Landsat encoded value $D$ to °C. Let $B,G,R,N,S_1,S_2$ be unitless Sentinel blue, green, red, near-infrared and two shortwave-infrared reflectances. Divide differences by sums:

$$NDVI=(N-R)/(N+R),\quad NDBI=(S_1-N)/(S_1+N),\quad NDWI=(G-N)/(G+N)$$

Albedo proxy $=0.356B+0.130R+0.373N+0.085S_1+0.072S_2-0.0018$. Vegetation and water fractions are accepted pixels of that class divided by all accepted class pixels. **Example:** $N=0.5$, $R=0.1$ gives NDVI $0.67$.

**Gi* and FDR.** Test whether a neighborhood is warmer or cooler than the date’s overall pattern. Binary weights $w_{ij}$ include the focal cell $i$ and valid cells $j$ within 750 m. With $n$ valid cells, $k_i=\sum_jw_{ij}$, LST $x_j$, its mean $\bar{x}$ and population standard deviation $s$ (all °C):

$$z_i=\frac{\sum_j w_{ij}(x_j-\bar{x})}{s\sqrt{k_i(n-k_i)/(n-1)}}$$

Two-sided normal p-values receive Benjamini–Hochberg adjustment. For sorted rank $r$ of $m$ tests, $q_r=\min(1,\min_{j\geq r}mp_j/j)$. At $q\leq0.05$, the sign of $z_i$ separates hot from cold. False discovery rate (FDR) addresses false positives among discoveries. Clusters join touching significant hot cells. A recurring cell has at least three valid dates, at least two permutation-significant hot dates and a hot-date fraction of at least 0.5.

**Prediction and explanation.** Ridge provides a regularized linear baseline. XGBoost adds trees sequentially to model nonlinear patterns. These are supporting library equations:

$$\min_{b,\beta}\sum_i(y_i-b-\beta^Tx_i)^2+\alpha\sum_j\beta_j^2,\qquad \hat y_t=\hat y_{t-1}+\eta f_t(x)$$

Here $x$ is the feature vector, $y$ and $\hat y$ are observed and predicted °C, $b$ is the intercept, $\beta$ the feature slopes, $\alpha$ the penalty strength, $f_t$ tree $t$’s temperature-scale output and $\eta$ the learning rate. The constrained model holds other features fixed and enforces $f(a)\geq f(b)$ for $a\leq b$ along NDVI, vegetation fraction or albedo. **SHAP** means SHapley Additive exPlanations. TreeSHAP returns signed contributions $\phi_j$ around baseline $\phi_0$: $\hat y=\phi_0+\sum_j\phi_j$. Example: 43 − 1.4 + 0.8 + 0.1 = **42.5°C**. Contributions explain the model.

**Scores.** For $n$ test rows and errors $e_i=y_i-\hat y_i$, MAE $=\sum_i|e_i|/n$, RMSE $=\sqrt{\sum_i e_i^2/n}$, and $R^2=1-\sum_i e_i^2/\sum_i(y_i-\bar y)^2$. The first two are in °C. RMSE penalizes larger misses more. $R^2$ compares against the test mean and can be negative.

**Cooling.** Treated area $A_t$ and footprint $A$ are in m², with treated share $f=A_t/A$. For solar input $I$ (W/m²), albedos $a_0,a_1$, shade share $s_h$, and canopy maturity $m_c$, shortwave change is $-I(a_1-a_0)f$ for reflective surfaces, $-I(1-a_0)s_hm_cf$ for trees, and zero otherwise. Subtract $2.45\times10^6 e m_cf/t$ for evaporation depth $e$ in mm and period $t$ in seconds ($m_c=1$ for non-trees). Divide net flux by heat-transfer coefficient $H$ in W/(m²·K) to get conditional $\Delta T$. **Example:** $f=0.1$, $I=600$, albedo gain 0.4 and $H=20$ give **−1.2°C** without evaporation. Cost $=A_t c$ for unit rate $c$ in INR/m² or INR/(m²·year).

**NSGA-II.** The Non-dominated Sorting Genetic Algorithm II searches treated areas $u_j$ (m²), minimizing $\sum_j u_j(r_{Qj},r_{Ij},r_{Mj},r_{Wj})$. Per-treated-m² rates represent signed footprint flux, installation, annual maintenance and water. Area and resource caps and requested minimum treatment/energy reduction constrain the search. The **Pareto frontier** retains evaluated feasible portfolios that no other evaluated option improves on one objective without worsening another.

# Results and scientific validation {#chapter-4}

## 4 · What the current artifacts show

| Item | Verified scope and result |
|---|---|
| City and observation coverage | **20 selectable cities**. **19 with bundled Landsat-derived observations**, totaling **75,242 grid-date rows**. Legacy summaries lack independent pixel-level QA. |
| Active QA-masked models | **42,442 observed rows** across Pune and New Delhi. Pune **9,890** across **5** dates. New Delhi **32,552** across **4** dates. The pooled model used 42,370 eligible rows. |
| Resolution and inputs | **500 m** analysis grid. Six real-model predictors: NDVI, NDBI, NDWI, estimated albedo, vegetation fraction and water fraction. |
| Hot and cold cells and clusters | **Pune, 30 Apr 2026:** 346 hot, 347 cold and 14 connected hot clusters. **Delhi, 23 Apr 2026:** 1,752 hot, 1,616 cold and 35 connected hot clusters. Counts use corrected significance. |
| Persistent hotspots | **359 Pune** and **1,342 Delhi** recurring cells under the 750 m setting, using the available dates. |
| Cooling measures | Trees, cool roofs, green roofs, reflective pavements and water-based cooling. Each depends on assumptions and feasible surfaces. |

**RMSE in °C.** Each triple is **spatial / temporal / joint**. Compare rows within the same city.

| Model | Pune | New Delhi |
|---|---:|---:|
| Ridge | 2.711 / 2.788 / 2.912 | 1.611 / 1.583 / 1.590 |
| XGBoost | **2.373 / 2.439 / 2.511** | **1.520 / 1.462 / 1.490** |
| Physics-constrained XGBoost | 3.566 / 4.018 / 4.111 | 1.607 / 1.539 / 1.563 |

Unconstrained XGBoost has the lowest RMSE on these six city-specific comparisons. Its Pune spatial **MAE is 1.724°C and R² is 0.638**. Spatial validation holds out location blocks to reduce the advantage of nearby similar training records. Temporal validation holds out later observations and screens reused optical scenes. Joint validation tests both together. Two-city transfer results do not establish broader generalization.

**One Pune grid.** On 30 Apr 2026, grid `pune-32643-500-774-4117` measured **53.913°C** and passed the corrected hotspot test. The model predicted **47.937°C**, about **5.98°C below** the observation. NDBI contributed **+4.256°C** relative to the fitted baseline. A team could next examine roof condition and run the **hypothetical** cool-roof example on page 3. NSGA-II can then compare allocations under the declared budget, water and surface limits. SHAP ranks model contributions and cannot establish roof suitability or intervention effects.

**Know the evidence level.** QA-masked satellite LST is observed evidence. Predicted LST is a model estimate. The synthetic demonstration uses generated data. Scenario cooling is a conditional calculation. **Experimentally verified cooling is unavailable.**

**Next steps.** Increase cloud-free and seasonal coverage, add verified weather and building data, calibrate model uncertainty, and test interventions with field measurements and controls. Satellite LST alone does not establish air temperature or heat stress.

Evidence: `data/real/city_data_status.json`, each city’s hotspot and persistence reports, manifest-selected model reports under `models/tapas_artifacts/real_data/`, and saved-model inference for the Pune case.

# Team ownership and viva {#chapter-5}

## 5 · Who explains what

**Proposed presentation roles** and their code entry points.

| Member | Actual code file | Main function | What it does |
|---|---|---|---|
| **1 · Satellite and GIS** | `pipeline/tapas_real.py` | `live_observations`, `landsat_celsius`, `optical_features` | Finds scenes, filters and scales temperature samples, and builds optical predictors. |
| **2 · AI and hotspots** | `models/tapas_hotspots.py` and `models/tapas_train.py` | `gi_star`, `adjust_bh`, `train`, `tree_shap` | Tests warm neighborhoods, trains models, evaluates splits and computes contributions. |
| **3 · Cooling and optimization** | `models/tapas_cooling.py` and `models/tapas_optimizer.py` | `record_effect`, `optimize` | Computes conditional energy and cost changes and searches feasible portfolios. |
| **4 · Full-stack integration** | `frontend/src/App.jsx` and `api/routers/planning.py` | `App`, `planning_report` | Connects navigation and planning context to the API. Builds reports from compatible evidence and scenario records. |

### 30-second contribution scripts

**Member 1.** “I’ll explain how we turn imagery into data. Landsat gives the observed surface temperature and Sentinel gives optical features. We mask unusable pixels and summarize the rest into 500 m grids. I’ll explain why coverage differs across dates and what that means for comparisons.”

**Member 2.** “I’ll show how we find neighborhoods that are consistently hot and estimate temperature from six optical features. I’ll compare Ridge and both XGBoost variants, then show how SHAP contributions add up to one Pune prediction.”

**Member 3.** “I’ll show how reflecting more sunlight or increasing evaporation can change a scenario’s energy budget. I’ll compare portfolios under area, cost and water limits and explain which assumptions a field survey would need to verify.”

**Member 4.** “I’ll take the judges through selecting a city, date and grid in React, then show how FastAPI serves the data and the scenario results. The selected location carries into the report. I’ll have a backup report ready for the demo.”

### 13 quick viva answers

| Data and statistics | ML and planning |
|---|---|
| **1. Why TAPAS?** It links hotspot evidence to intervention screening and reporting. | **8. Why block validation?** Nearby cells can make random tests optimistic. |
| **2. Why two satellites?** Landsat gives LST. Sentinel provides optical features. | **9. What is physics-informed here?** Selected inputs have fixed monotonic directions. |
| **3. Is LST air temperature?** LST measures the surface. | **10. Is SHAP causal?** It explains a fitted prediction. |
| **4. What does high NDVI suggest?** A stronger vegetation signal. | **11. Is cooling guaranteed?** The estimate needs field validation. |
| **5. What does QA do?** Removes flagged invalid samples. | **12. What is Pareto?** No evaluated feasible option dominates a frontier choice. |
| **6. What is one grid-date row?** One cell on one acquisition date. | **13. Are all cities equally validated?** Only Pune and Delhi have active QA-masked model releases. |
| **7. Why Gi* and FDR?** Find warm neighborhoods and adjust for many tests. | |
