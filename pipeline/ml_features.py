"""Explicit predictor contracts for TAPAS and the historical synthetic model."""

DEMO_FEATURES = (
    "frac_impervious", "frac_vegetation", "frac_bare_soil", "frac_water",
    "ndvi_mean", "ndvi_std", "ndbi_mean", "building_density", "building_height_mean",
    "road_density", "park_area_frac", "tree_canopy_frac", "dist_to_water", "water_area_frac",
    "air_temp_max", "wind_speed_mean", "solar_radiation", "veg_imperv_ratio",
    "green_deficit", "thermal_mass_proxy", "cooling_potential", "sky_view_factor",
)

MONOTONIC_DEFAULTS = {
    "ndvi_mean": -1, "frac_vegetation": -1, "estimated_albedo": -1, "frac_impervious": 1,
}

FEATURE_DEFINITIONS = {
    "frac_impervious": "Impervious surface fraction",
    "frac_vegetation": "Vegetated surface fraction",
    "frac_bare_soil": "Bare-soil surface fraction",
    "frac_water": "Water surface fraction",
    "ndvi_mean": "Mean normalised difference vegetation index",
    "ndvi_std": "Within-cell standard deviation of vegetation index",
    "ndbi_mean": "Mean normalised difference built-up index",
    "ndwi_mean": "Mean normalised difference water index",
    "estimated_albedo": "Estimated broadband surface reflectance fraction",
    "building_density": "Building density feature as defined by dataset provenance",
    "building_height_mean": "Mean building height (m)",
    "road_density": "Road length density (m/km² in the C1 demo)",
    "park_area_frac": "Park area fraction",
    "tree_canopy_frac": "Tree canopy fraction",
    "dist_to_water": "Distance to water (m)",
    "water_area_frac": "Water coverage proxy",
    "air_temp_max": "Maximum air temperature (°C)",
    "wind_speed_mean": "Mean wind speed (m/s)",
    "solar_radiation": "Incoming shortwave radiation (W/m²)",
    "elevation_m": "Elevation (m)",
    "veg_imperv_ratio": "Vegetation fraction divided by impervious fraction plus 0.01",
    "green_deficit": "Nonnegative deficit proxy based on vegetation and park fractions",
    "thermal_mass_proxy": "Building density times mean building height",
    "cooling_potential": "Shortwave radiation times nonvegetated fraction",
    "sky_view_factor": "C1 proxy derived from relative building height",
}
