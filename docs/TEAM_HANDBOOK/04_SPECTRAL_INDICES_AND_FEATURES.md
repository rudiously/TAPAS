# Spectral indices and features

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
