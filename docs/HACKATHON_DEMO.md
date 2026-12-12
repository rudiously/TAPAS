# TAPAS hackathon demonstration

**Thermal Analysis & Planning for Adaptive Sustainability**

Cities need to decide where heat warrants attention and which interventions
fit practical constraints. TAPAS lets a planner inspect observed surface
temperatures, identify spatial clusters, compare explicit hypothetical
cooling assumptions and take a traceable portfolio into a planning report.

## Architecture and contribution

The local FastAPI service supplies bundled Landsat observations, precomputed
Getis-Ord Gi* layers and model metadata. React, Deck.gl and MapLibre provide the
map and planning interface. A surface-energy simulator estimates conditional
effects of five interventions. NSGA-II compares portfolios by conditional
energy reduction, installation cost, annual maintenance and water demand.
A report replays the selected inputs to preserve their provenance.

The main contribution is the connection between exploratory observations and
constrained planning. The analysis keeps observed data, synthetic-demo
explanations and hypothetical intervention results identifiable at each step.

## Before presenting

Run the [local startup commands](PHASE_7_FINAL_READINESS.md#startup), then
check that the city selector becomes active. Choose **Pune**. Open Hotspot
Explorer and verify the cluster selector under **Hotspot clusters**. If
online tiles fail, turn on **Hide online basemap**. The local thermal
polygons still represent the stored data.

## Three-minute demonstration

| Time | Show |
|---|---|
| 0:00–0:30 | Overview and Pune. Show the Landsat acquisition, coverage, and exploratory QA labels. |
| 0:30–1:05 | Hotspot Explorer. Switch from Observed LST to Gi* hotspots, FDR-significant hotspots, then Hotspot clusters. Choose `pune-2026-04-14-H001` from the selector. Its nine stored cells cover 2.25 km² with mean observed LST 50.45°C. |
| 1:05–1:30 | AI Heat Drivers. Show why real-data ML is unavailable. If time permits, select Synthetic demo and explain `cell_0000` as a separate C1 model example. |
| 1:30–2:15 | Cooling Simulator. Use assumption-based cool roofs. Set a 1,000 m² reference area, six-hour period, 200 m² available roof, 50% treatment, 600 W/m² sunlight, albedo 0.20 → 0.60, and 20 W/m²/K effective heat transfer. The recorded example reduces net surface energy by 24 W/m² and gives a conditional −1.2°C surface change. |
| 2:15–2:40 | Optimisation Lab. Review transferred assumptions and the constraint values. Use ₹80,000 installation, ₹10,000 annual maintenance, 140 L water per period, 350 m² total available and 200 m² roof. Enable just the cool-roof option by keeping the other maximum areas at zero. Run and inspect the frontier. |
| 2:40–3:00 | Choose a portfolio and generate the report. Show provenance and limitations beside the result. Export JSON/CSV or open Print / Save as PDF. |

The measured probe produced **846 non-dominated portfolios**. Its top
conditional energy choice treated 200 m² of roof at ₹80,000 installation,
₹8,000 annual maintenance and zero process water per period. Those budget
outcomes depend on the assumed unit costs. The probe's exact optimisation
inputs are in the exported report.

## Five-minute presentation

1. **0:00–0:40 · Problem.** Urban heat varies at neighbourhood scale, while
   budgets, water and deployable space are limited.
2. **0:40–1:25 · Evidence.** Show 20 supported cities, 41,431 bundled
   Landsat-derived observations, 40,489 cells analysed across 15 eligible
   cities, 6,131 FDR-significant hot cells, 6,578 cold cells and 160 clusters.
3. **1:25–2:05 · Method.** Explain exploratory Gi*, separation of observed
   and modelled evidence, and the surface-energy assumptions.
4. **2:05–3:45 · Workflow.** Walk through Pune and compare a conditional
   cooling scenario with a constrained Pareto portfolio.
5. **3:45–5:00 · Decision and next data.** Open the report. Explain the
   field measurements and site-area checks needed before implementation.

## Judge questions

| Question | Answer |
|---|---|
| Is the temperature the air temperature someone feels? | Landsat measures land-surface temperature. Air temperature and thermal comfort need separate observations or models. |
| Why call Gi* hotspots exploratory? | The bundle lacks independently verified pixel-level QA. The Gi* results apply spatial testing and a Benjamini–Hochberg false discovery rate adjustment. |
| Did you train a model on real satellite predictors? | No city has the verified predictor set required for real-data training. The comparison and SHAP values describe the labelled synthetic demonstration. |
| Does SHAP prove which feature caused a hotspot? | SHAP apportions the demo model's prediction. It supplies no causal evidence. |
| Are the costs or savings verified for this site? | Costs and physical parameters are planner inputs. Feasibility requires checking roof area, albedo, water availability, unit costs and local conditions. |
| Why return a frontier? | A frontier exposes trade-offs so planners can choose among conditional cooling, budget, annual upkeep and water. |
| What does a missing city's result mean? | Look at coverage. Mumbai has sparse observations and no Gi* analysis. Guwahati has no valid bundled observations. Both still support standalone hypothetical planning. |

## Backup when disconnected

Run the local backend and installed frontend without satellite downloads.
Use **Hide online basemap** if the external tiles cannot load. When the browser
cannot reach a local API, use [the measured JSON report](demo_outputs/pune-report.json),
[allocation CSV](demo_outputs/pune-allocation.csv) and
[observed Gi* GeoJSON](demo_outputs/pune-hotspots.geojson). Explain that these
are actual saved API outputs and that browser print preview requires a
working local frontend/API connection.
