# TAPAS Phase 3 · Cooling intervention simulator

Phase 3 adds a conditional surface-energy simulator for all 20 Indian cities.
The baseline can show observed LST for a selected Landsat grid cell or one
of the 160 Phase 2 hotspot clusters. The equations run with hypothetical
inputs independently of the baseline. The city registry, hotspot outputs,
demo API contracts and trained model artifacts were preserved.

## Modes

| Mode | Inputs and output |
|---|---|
| Assumption-based | User supplies a hypothetical reference area, treatment parameters and forcing assumptions. Selecting a city, grid cell or cluster shows separate observed context. The calculation has no spatial binding, post-intervention observed LST estimate or scenario map. |
| Data-supported | Requires a grid cell or cluster with QA-verified observed LST and verified source fields for each intervention and period. Geometry defines the area. Missing fields produce an explicit unavailable response. A conditional post-intervention map is supplied only when there is a justified per-cell surface response for the selection. |
| C1 synthetic-model demo | Original presets, XGBoost workflow and before/after demo maps, accessible through a separately labelled engine option. |

The Phase 1 bundles currently provide selectable observed cells in 19 cities and
the Phase 2 outputs provide clusters in 15. Mumbai, Jaipur, Lucknow and
Vijayawada have sparse observations and no eligible hotspot clusters.
Guwahati has no observed grid cells or clusters. All cities allow standalone
hypothetical scenarios. **Zero cities have verified inputs for site-specific
cooling estimates in the current bundle.**

The site-supported interface expects the following columns in the Phase 1
observation GeoParquet, each listed in the Phase 1 city report under
`verified_predictor_sources` with `verified: true` and a nonempty `source`.
Every selected cell must have valid predictor values and class
`real_satellite_qa`. The city report must also confirm pixel QA.

| Intervention | Required verified site columns |
|---|---|
| Urban tree cover | `plantable_area_m2`, `planting_ground_albedo`, `incoming_solar_w_m2`, and `available_water_l_per_period` |
| Cool roofs | `available_roof_area_m2`, `roof_albedo`, and `incoming_solar_w_m2` |
| Green roofs | `suitable_green_roof_area_m2` and `available_water_l_per_period` |
| Reflective pavements | `available_pavement_area_m2`, `pavement_albedo`, and `incoming_solar_w_m2` |
| Water-based cooling | `available_water_site_area_m2` and `available_water_l_per_period` |

Forcing inputs must have `predictor_period_hours` matching the requested
window. Roof or planting capacity has to come from a suitable source. General
building-density and optical albedo proxies cannot establish these capacities.
Design choices such as proposed coating albedo, maturity, extra evaporation,
cost and the effective heat-transfer coefficient remain explicit assumptions
even in data-supported mode.

## Equations and units

Treated area is (A_t = A_{available} f_t) in m², where (f_t) is the
requested fraction of the eligible surface. Let (F = A_t/A_{ref}).
The available area must fit inside (A_{ref}).

For cool roofs and reflective pavements, (G) is the period mean incoming
shortwave radiation in W/m² and (alpha) is dimensionless albedo:

$$
\Delta Q_{SW} = -G(\alpha_{new}-\alpha_{old}) F.
$$

For trees, (m) is the maturity fraction and (s) is the fractional
interception over mature canopy. The effective canopy area is (m A_t).
The model uses the reduction in shortwave absorbed by the shaded ground:

$$
\Delta Q_{SW,shade} = -G(1-\alpha_{ground}) s m F.
$$

Tree evapotranspiration, green-roof evapotranspiration and water-surface
evaporation use supplied *additional* depths (E) in mm over the chosen
period. For trees the depth is scaled by (m). One mm of water is approximately
1 kg/m². Using (lambda=2.45,\mathrm{MJ/kg}) and period (t) in seconds:

$$
\Delta LE = \lambda E F / t,
\qquad
V_{supply} = E A_t / \eta + V_{service}.
$$

(eta) is the fraction of supplied water that evaporates. (V_{service})
is optional extra servicing water for water-based systems and contributes to
demand only. Demand is reported in litres per period and compared against an
explicitly available supply. Green roofs and water-based cooling report the
latent term only. Roof and pavement coatings report the shortwave term only.

The reduced balance uses (Delta Q_{surface}=Delta Q_{SW}-Delta LE).
When a user supplies an effective heat-transfer coefficient (h) in W/m²/K,
the engine reports (Delta T_s=Delta Q_{surface}/h) as a **conditional
area-averaged surface-temperature change**. Optional low, central and high
coefficients give a sensitivity range. Larger coefficients give smaller
cooling magnitudes. These are scenario bounds, without a statistical
confidence interpretation.

The model uses a common averaging window for supplied solar and latent
inputs. It omits storage, advection, longwave adjustments and feedbacks
between tree shading and evapotranspiration. Large energy perturbations can
exceed the regime in which a linear response is informative. Surface response
cannot establish changes in air temperature, thermal comfort, municipal cost
or measured intervention performance.

## Combined interventions and optimisation handoff

The engine screens roof, pavement and ground pools. Two active measures
sharing a pool are flagged as unresolved. It also rejects declared pools
larger than the reference area and checks total water use against the smallest
declared shared supply. It withholds potentially double-counted area, water
and costs when allocation cannot be resolved. Individual effects remain visible
as standalone estimates. The engine withholds combined cooling for multiple
active measures because their coupled energy response is unknown.

For every measure the response provides treated area, conditional cooling
benefit, installation assumptions in ₹/m², annual maintenance assumptions in
₹/m²/year, total costs, water demand and explicit feasibility constraints.
The schema is ready for **illustrative Phase 4 optimisation** with user-entered
costs and assumptions. Location-specific optimisation still requires verified
capacity, radiation, initial albedo, and water availability, plus a defensible
response model and compatible intervention allocations.

## Actual API examples

All examples used a hypothetical 1,000 m² footprint, 200 m² of available
surface, 50% treatment, a six-hour period and a coefficient of 20 W/m²/K.
Each used ₹500/m² installation and ₹50/m²/year maintenance, yielding
₹50,000 installation and ₹5,000/year maintenance for 100 m² treated.

| API example | Change in absorbed shortwave (W/m²) | Additional latent flux (W/m²) | Net flux change (W/m²) | Conditional surface change (°C) | Water (L/6 h) |
|---|---:|---:|---:|---:|---:|
| Cool roofs | −24.00 | 0 | −24.00 | −1.200 | 0 |
| Tree cover | −18.00 | 8.51 | −26.51 | −1.325 | 93.75 |
| Green roofs | 0 | 11.34 | −11.34 | −0.567 | 125 |
| Reflective pavements | −24.00 | 0 | −24.00 | −1.200 | 0 |
| Water-based cooling | 0 | 11.34 | −11.34 | −0.567 | 125 |

Reflective cases used 600 W/m² and albedo 0.20 → 0.60. The tree case used
600 W/m², ground albedo 0.20, 50% shading and 75% maturity. All evaporative
cases used 1 mm of additional depth before maturity scaling, 80% water
efficiency and 1,000 L of assumed available supply. The water-based example
used zero servicing water. For the cool-roof case, coefficients of 30, 20
and 15 W/m²/K yielded 0.8, 1.2 and 1.6°C of conditional cooling respectively.

## API and reproduction

| Method and route | Output |
|---|---|
| GET `/api/v1/scenarios/interventions` | Catalogue, input bounds, optional cost fields and editable example assumptions |
| GET `/api/v1/scenarios/feasibility?city=pune` | Grid and cluster choices, observation date, baseline provenance and verified-input availability. Optional `grid_id` or `cluster_id`, `observation_date` and `period_hours`. |
| POST `/api/v1/scenarios/tapas/simulate?city=pune` | Validated conditional results, individual and portfolio feasibility, and observed context |
| GET `/api/v1/scenarios/presets` and POST `/api/v1/scenarios/simulate` | Existing C1 demo contracts |

```bash
python -m unittest discover -s tests -p 'test_tapas*.py' -v
python -m uvicorn api.main:app --reload
npm --prefix frontend run dev
```

With the API listening on port 8000:

```bash
curl --json '{
  "mode": "assumption_based",
  "analysis_area_m2": 1000,
  "period_hours": 6,
  "heat_transfer_w_m2_k": 20,
  "interventions": [{
    "type": "cool_roofs",
    "parameters": {
      "treated_fraction": 0.5,
      "available_area_m2": 200,
      "solar_w_m2": 600,
      "existing_albedo": 0.2,
      "proposed_albedo": 0.6,
      "installation_cost_inr_m2": 500,
      "maintenance_cost_inr_m2_year": 50
    }
  }]
}' 'http://localhost:8000/api/v1/scenarios/tapas/simulate?city=pune'
```

## Implementation and verification

- Added the physics engine, shared feature transforms, React scenario panel
  and deterministic tests. The demo now recomputes derived features after
  primary changes, conserves cover during conversion, bounds spectral
  indices to ([-1,1]), and respects empty and unavailable selections.
  C1 roofs and pavements use demo-only building and road proxies.
- The React dashboard uses the existing city switcher, supports a cluster or
  observed grid selection, shows the observed map separately, and provides
  sliders, numeric parameters, cost assumptions, water use, flux results and
  data-quality notices.
- **40 automated tests passed**, including 14 Phase 3 tests. The API was
  exercised for all 20 cities and all five intervention examples. The
  verified-predictor execution path was tested using deterministic test data.
- Both changed JSX modules transpiled. An isolated frontend check verified mode
  request construction and that a hypothetical result did not create a
  conditional map. Full Vite build and browser validation remain blocked by
  absent frontend dependencies in this workspace. No package downloads
  were retried.
- No XGBoost training, model changes, satellite downloads or NSGA-II runs
  were performed.

[FAO reference for latent heat of vaporization](https://www.fao.org/4/x0490e/x0490e0k.htm)
