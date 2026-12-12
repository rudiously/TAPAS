# Urban climate fundamentals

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
