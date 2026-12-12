"""Execute the Pune demo and write measured API evidence without satellite downloads."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import sys
from time import perf_counter
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def workflow(exchange):
    from models.tapas_optimizer import example_request

    durations = {}

    def request(name, path, body=None, **params):
        query = f"?{urlencode(params)}" if params else ""
        start = perf_counter()
        payload = exchange(path + query, body)
        durations[name] = round((perf_counter() - start) * 1000, 2)
        return payload if name == "report_csv" else json.loads(payload)

    assert request("health", "/health")["status"] == "ok"
    schema = request("openapi", "/openapi.json")
    assert schema["info"]["title"] == "TAPAS API"
    assert len(request("cities", "/api/v1/cities")["cities"]) == 20
    city = "pune"
    overview = request("overview", "/api/v1/overview", city=city, mode="observed_data")
    observed = request("observed_lst", "/api/v1/hotspots/observed", city=city)
    stats = request("gi_star_stats", "/api/v1/hotspots/gi-star/stats", city=city)
    cluster = stats["clusters"][0]
    area = {"cluster_id": cluster["cluster_id"], "observation_date": cluster["observation_date"]}
    geojson = request("gi_star", "/api/v1/hotspots/gi-star", city=city, observation_date=area["observation_date"])
    features = geojson["features"]
    assert observed["features"] and features
    assert any(f["properties"]["fdr_significant"] for f in features)
    assert any(f["properties"]["cluster_id"] == area["cluster_id"] for f in features)
    assert not request("real_model_status", "/api/v1/ml/status", city=city, mode="real_data")["real_model_available"]
    explained = request("demo_shap", "/api/v1/ml/explain", city=city, mode="synthetic_demo", grid_id="cell_0000")
    assert explained["available"] and explained["mode"] == "synthetic_demo"
    scenario = {**area, "mode": "assumption_based", "analysis_area_m2": 1000, "period_hours": 6,
                "heat_transfer_w_m2_k": 20, "interventions": [{"type": "cool_roofs", "parameters": {
                    "available_area_m2": 200, "treated_fraction": 0.5, "solar_w_m2": 600,
                    "existing_albedo": 0.2, "proposed_albedo": 0.6}}]}
    effect = request("cooling", "/api/v1/scenarios/tapas/simulate", scenario, city=city)["effects"][0]
    optimization = {**example_request(), **area, "assume_disjoint_independent": False,
                    "min_treated_area_m2": 0}
    for key, item in optimization["interventions"].items():
        item["min_area_m2"] = 0
        item["max_area_m2"] = 200 if key == "cool_roofs" else 0
    optimization["limits"]["roof_area_m2"] = 200
    frontier = request("optimization", "/api/v1/optimization/run", optimization, city=city)
    selected = frontier["solutions"][0]
    body = {"city": city, "area": area, "scenario": {"city": city, "inputs": scenario},
            "optimization": {"city": city, "inputs": optimization, "solution_id": selected["solution_id"]}}
    report = request("report", "/api/v1/reports/generate", body)
    allocation = request("report_csv", "/api/v1/reports/generate", body, format="csv")
    assert report["area"]["cluster_id"] == area["cluster_id"]
    assert report["optimization"]["solution"] == selected and report["scenario"]["effects"][0] == effect
    rows = list(csv.DictReader(StringIO(allocation)))
    assert {row["intervention"]: float(row["allocated_area_m2"]) for row in rows} == selected["allocations_m2"]
    geojson.update(provenance=report["observations"]["sources"], limitations=report["limitations"],
                   units={"observed_lst_celsius": "°C"})
    data = {"timings_ms": durations, "platform": overview["platform"], "cluster": cluster,
            "observed_features": len(observed["features"]), "gi_star_features": len(features),
            "conditional_cooling": effect, "pareto_count": frontier["pareto_solution_count"], "selected": selected}
    return data, report, allocation, geojson


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", default="http://127.0.0.1:8000")
    parser.add_argument("--in-process", action="store_true", help="Use FastAPI ASGI TestClient without opening a socket")
    parser.add_argument("--output", type=Path, help="Optional directory for measured demo exports")
    args = parser.parse_args()
    if args.in_process:
        from fastapi.testclient import TestClient

        start = perf_counter()
        from api.main import app

        with TestClient(app) as client:
            startup_ms = round((perf_counter() - start) * 1000, 2)

            def exchange(path, body):
                response = client.get(path) if body is None else client.post(path, json=body)
                response.raise_for_status()
                return response.text

            data, report, allocation, geojson = workflow(exchange)
        data["asgi_import_and_startup_ms"] = startup_ms
        data["transport"] = "ASGI TestClient"
    else:
        def exchange(path, body):
            headers = {"Content-Type": "application/json"} if body is not None else {}
            payload = json.dumps(body).encode() if body is not None else None
            with urlopen(Request(args.backend.rstrip("/") + path, payload, headers), timeout=20) as response:
                return response.read().decode()

        data, report, allocation, geojson = workflow(exchange)
        data["transport"] = "HTTP"
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, payload in (("performance.json", data), ("pune-report.json", report), ("pune-hotspots.geojson", geojson)):
            (args.output / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        (args.output / "pune-allocation.csv").write_text(allocation)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
