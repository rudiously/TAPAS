# Satellites and remote sensing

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
