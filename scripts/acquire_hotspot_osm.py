"""Cache bounded OpenStreetMap observations for one recurring grid per city."""
import argparse
from datetime import datetime, timezone
import json
from shutil import disk_usage
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import geopandas as gpd
from shapely.geometry import LineString, Polygon, mapping

from models.tapas_hotspots import city_analysis_root
from models.tapas_inventory import cache_folder
from pipeline.tapas_real import write_json

ENDPOINT = "https://overpass-api.de/api/interpreter"
MAX_BYTES = 2 * 1024**2


def convert(elements):
    features = []
    for row in elements:
        points = [(item["lon"], item["lat"]) for item in row.get("geometry", [])]
        if len(points) < 2:
            continue
        tags = row.get("tags", {})
        closed = len(points) > 3 and points[0] == points[-1]
        kinds = []
        if closed and tags.get("building") not in (None, "no"):
            kinds.append("building")
        if tags.get("highway"):
            kinds.append("pavement" if closed and tags.get("area") == "yes"
                         and tags.get("surface") in {"asphalt", "concrete", "paving_stones", "paved"} else "road")
        if closed and tags.get("leisure") in {"park", "garden"}:
            kinds.append("park")
        if closed and (tags.get("natural") == "water" or tags.get("landuse") == "reservoir"):
            kinds.append("water")
        for kind in kinds:
            geometry = LineString(points) if kind == "road" else Polygon(points)
            if geometry.is_valid:
                features.append({"type": "Feature", "geometry": mapping(geometry),
                                 "properties": {"surface": kind, "osm_way_id": row["id"]}})
    return features


def osm_ways(raw):
    document = ElementTree.fromstring(raw)
    if document.tag != "osm":
        raise ValueError("Expected an OpenStreetMap XML map response")
    nodes = {node.attrib["id"]: node.attrib for node in document.findall("node")}
    elements = []
    for way in document.findall("way"):
        refs = [node.attrib["ref"] for node in way.findall("nd")]
        if any(ref not in nodes for ref in refs):
            continue
        elements.append({"id": int(way.attrib["id"]), "tags": {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")},
                         "geometry": [{key: float(nodes[ref][key]) for key in ("lon", "lat")} for ref in refs]})
    return {"elements": elements}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city", choices=("pune", "new_delhi"))
    parser.add_argument("--grid-id")
    parser.add_argument("--provider", choices=("overpass", "osm"), default="overpass")
    args = parser.parse_args()
    frame = gpd.read_parquet(city_analysis_root(args.city) / "persistence" / "persistence.parquet")
    frame = frame.loc[frame.recurrence_class.eq("recurring_hotspot")]
    if args.grid_id:
        frame = frame.loc[frame.grid_id.eq(args.grid_id)]
    if frame.empty:
        parser.error("No matching recurring grid")
    selected = frame.sort_values(["hotspot_frequency", "mean_lst_celsius"], ascending=False).head(1).to_crs(4326)
    grid = selected.iloc[0].grid_id
    folder = cache_folder(args.city)
    path = folder / f"{grid}.json"
    if path.exists():
        print(f"Cached {args.city} {grid}")
        return
    if disk_usage(folder.parent).free < 256 * 1024**2:
        parser.error("At least 256 MiB free is required")
    west, south, east, north = selected.total_bounds
    bbox = f"({south-.001:.6f},{west-.001:.6f},{north+.001:.6f},{east+.001:.6f})"
    query = '[out:json][timeout:20];(' + ''.join(
        f'way{tag}{bbox};' for tag in ('["building"]', '["highway"]', '["leisure"~"^(park|garden)$"]',
                                     '["natural"="water"]', '["landuse"="reservoir"]')) + ');out geom;'
    endpoint = ENDPOINT if args.provider == "overpass" else "https://api.openstreetmap.org/api/0.6/map"
    params = {"data": query} if args.provider == "overpass" else {
        "bbox": f"{west-.001:.6f},{south-.001:.6f},{east+.001:.6f},{north+.001:.6f}"
    }
    url = endpoint + "?" + urlencode(params)
    print(f"Requesting {args.city} {grid}", flush=True)
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers={"User-Agent": "TAPAS/11 (single-grid research inventory)"}), timeout=25) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("Overpass response exceeded 2 MiB")
            dataset = json.loads(raw) if args.provider == "overpass" else osm_ways(raw)
            if dataset.get("remark") or "elements" not in dataset:
                raise ValueError("Incomplete Overpass response")
            features = convert(dataset["elements"])
            record = {"source": {"provider": "OpenStreetMap contributors", "license": "ODbL",
                                  "endpoint": endpoint, "bounds": bbox,
                                  "osm_base": dataset.get("osm3s", {}).get("timestamp_osm_base"),
                                  "retrieved_at": datetime.now(timezone.utc).isoformat()},
                      "features": features}
            folder.mkdir(exist_ok=True)
            write_json(path, record)
            print(f"Cached {grid}: {len(features)} features; {path.stat().st_size} bytes")
            return
        except (OSError, ValueError, ElementTree.ParseError) as error:
            print(f"{type(error).__name__}: {error}", flush=True)
            if attempt == 0:
                time.sleep(2)
    raise SystemExit(1)


if __name__ == "__main__":
    main()
