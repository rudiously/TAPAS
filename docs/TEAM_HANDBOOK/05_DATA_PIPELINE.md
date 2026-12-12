# From satellite scenes to a model-ready table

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
