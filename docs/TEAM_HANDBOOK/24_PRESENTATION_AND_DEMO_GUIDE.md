# Presentation and live demonstration guide

## 30-second explanation

“When a city sees a hot area on a map, that is only the start of a planning decision. TAPAS uses real satellite observations to find recurring surface heat, explains a model prediction for the selected grid, and lets planners compare conditional interventions under area, cost and water constraints. The output is a report with evidence, assumptions and field checks. Our active real-data models cover Pune and New Delhi.”

## One-minute pitch

“Imagine Pune can fund only one cooling pilot. Which hotspot should the team survey first, and which interventions are worth investigating? TAPAS starts with dated, quality-masked Landsat surface temperatures and adds Sentinel-2 features such as vegetation and water indices. It identifies significant clusters and tracks recurrence. For a chosen grid, the model explanation shows which inputs contributed to the prediction. The planner can examine mapped evidence, compare cool roofs or other options, set a budget and water limit, then export a report. Our current verified releases contain 42,442 observations across two cities. The simulator estimates conditional surface change and the report shows what still needs field verification.”

## Three-minute explanation

- **0:00–0:35.** Pose the one-pilot question and explain surface temperature with the example of warm pavement and shaded grass. State why decisions require both repeated evidence and feasible surfaces.
- **0:35–1:20.** Explain the two satellite sources and 500 m grid. Open Pune and switch dates. Show a statistical cluster and the persistence layer. Explain that a hotspot is a warm neighborhood against the date's reference distribution.
- **1:20–2:05.** Select one grid. Open AI Heat Drivers. Say how NDVI represents vegetation and how SHAP features add to a baseline prediction. Point out the validation split and the real-versus-synthetic label.
- **2:05–3:00.** Show one intervention and its conditional change, two objective trade-offs, and the report. Close by explaining what a site survey would verify.

## Five-minute technical presentation

- **0:00–0:40. Problem and contribution.** Heat mapping plus screening, conditional scenarios and portfolio choices.
- **0:40–1:30. Data and statistics.** Landsat QA to 500 m grid means, Sentinel reflectance predictors, Gi* with FDR, and recurrence.
- **1:30–2:20. ML and evidence.** Compare Ridge, XGBoost and constrained XGBoost using spatial and temporal validation. Show the actual split and one metric. Present SHAP as model explanation.
- **2:20–3:35. Scenario and optimisation.** Demonstrate albedo, area and coefficient inputs. State the units and signed change. Compare feasible portfolios and requirements for mixed effects.
- **3:35–5:00. Reporting and limitations.** Generate the report, show real coverage and missing evidence. State two-city scope, local model residual and verification needs.

## Ten-minute detailed presentation

- **Minutes 0–1.** User story, motivation and goals.
- **Minutes 1–2.** Architecture and separation of offline data from request-time services.
- **Minutes 2–3.** Landsat/Sentinel products, QA, optical matching, coverage and grid resolution.
- **Minutes 3–4.** Date switching, Gi*, corrected significance and recurrence.
- **Minutes 4–5.** Independent evaluation splits and model comparison.
- **Minutes 5–6.** Monotonicity with one signed SHAP example.
- **Minutes 6–7.** Actual site evidence and physical scenario inputs.
- **Minutes 7–8.** Conditional flux and temperature change and NSGA-II trade-offs.
- **Minutes 8–9.** Report and reliability dashboard.
- **Minutes 9–10.** Limitations, pilot verification and final message.

## Live demo

Open two persistent Mac Terminal windows. In the first run:

```sh
cd /Users/rudra/Downloads/urban-heat-mitigation-main
/opt/anaconda3/envs/tapas/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8022
```

In the second run:

```sh
cd /Users/rudra/Downloads/urban-heat-mitigation-main/frontend
TAPAS_API_TARGET=http://127.0.0.1:8022 npm run dev -- --host 127.0.0.1 --port 5189 --strictPort
```

1. Open [TAPAS Overview](http://127.0.0.1:5189/). Verify Pune, observed temperature, date and status. Demonstrate that platform totals differ from selected-city metrics.
2. Select Hotspot Explorer. Switch two dates, then show observed, significant and persistent layers. Reset view if needed.
3. Select a grid. Prefer the case-study grid if it can be identified easily. Follow Explain Heat Drivers and confirm the location and real-data mode.
4. Open the cooling simulator with the same context. Choose a cool roof or tree scenario, show the availability label, enter rehearsed inputs and run. Say the reference area out loud.
5. Transfer the scenario or keep the same site in Optimisation Lab. Set budget/area and compare two returned portfolios. Point to cost, water, maintenance and energy axes or details.
6. Select a portfolio and generate a planning report. Show field checks and evidence limitations.
7. Switch to Delhi to show partial dated coverage and to an unavailable city to show honest status handling. If a live step stalls, show the previously generated report and keep the outage separate from the scientific validation.

Suggested responsibilities are problem and user story, remote sensing and hotspot detection, model and validation, and demonstrator for intervention and reporting. Combine roles for smaller teams.

Memorize **20 selectable cities, two real ML cities, 42,442 QA-masked rows, 500 m, six optical features, five Pune dates, four Delhi dates**. Remember NDVI, $T_C=0.00341802D+149-273.15$, SHAP addition, and $\Delta T=\Delta Q/H_e$. Avoid calling LST air temperature, SHAP an intervention effect, platform coverage full validation, or coefficient sensitivity a confidence interval.

## Slide-by-slide content

| Slide | Title | Core content |
| --- | --- | --- |
| 1 | Introduction | TAPAS full form and single-sentence purpose |
| 2 | Motivation | One funded cooling pilot and many candidate areas |
| 3 | Research gap | Connect heat evidence to planning inputs and trade-offs |
| 4 | Objectives | Locate, explain, screen, compare and report |
| 5 | Proposed solution | Walk through the grid-level workflow |
| 6 | Architecture | Offline releases and artifacts flow into FastAPI and React |
| 7 | Technology stack | Group libraries by GIS, modelling, API, web and storage |
| 8 | Satellite data | Landsat measures surface temperature, Sentinel contributes optical features |
| 9 | Data processing | QA, projection, date matching and 500 m aggregation |
| 10 | Feature engineering | Show NDVI with simple values and list the six features |
| 11 | Hotspot detection | Gi*, FDR, clusters and recurrence |
| 12 | Machine learning | Ridge baseline and two XGBoost variants |
| 13 | Physics-informed ML | Show the real monotonic vector and holding-other-features-fixed interpretation |
| 14 | Explainable AI | Add signed contributions to a baseline on the Pune case |
| 15 | Cooling simulation | Area, albedo or evaporation and assumptions drive conditional change |
| 16 | Optimization | Pareto trade-offs under budgets and shared surfaces |
| 17 | Results | Coverage and held-out metrics with scopes |
| 18 | Application demonstration | One hotspot through report generation |
| 19 | Innovation | Evidence-to-report integration and traceability |
| 20 | Limitations and future scope | Field checks, air exposure data and expanded validation |
| 21 | Conclusion | Prioritize a site to investigate and compare testable options |
