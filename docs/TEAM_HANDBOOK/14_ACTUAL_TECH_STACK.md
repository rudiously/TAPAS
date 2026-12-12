# Technology stack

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
