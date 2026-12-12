"""Derived features shared by feature engineering and the C1 demo."""

import pandas as pd


def compute_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Keep C1 definitions and calculate only features with their source columns."""
    if {"frac_vegetation", "frac_impervious"} <= set(df):
        df["veg_imperv_ratio"] = df["frac_vegetation"] / (df["frac_impervious"] + 0.01)
    if {"frac_vegetation", "park_area_frac"} <= set(df):
        df["green_deficit"] = (1.0 - df["frac_vegetation"] - df["park_area_frac"]).clip(lower=0)
    if {"building_density", "building_height_mean"} <= set(df):
        df["thermal_mass_proxy"] = df["building_density"] * df["building_height_mean"]
    if {"frac_vegetation", "solar_radiation"} <= set(df):
        df["cooling_potential"] = (1 - df["frac_vegetation"]) * df["solar_radiation"]
    if "building_height_mean" in df:
        height = df["building_height_mean"]
        max_height = height.max()
        df["sky_view_factor"] = 1.0 - (height / max_height) * 0.5 if max_height > 0 else 1.0
    return df
