# TAPAS Phase 4 · Multi-objective optimisation

The Optimisation Lab evaluates hypothetical cooling portfolios for all 20
Indian cities. A city, hotspot cluster or observed grid supplies optional
baseline context. It supplies neither intervention capacity nor evidence of
suitability. Site-specific optimisation returns an unavailable status
because verified predictors and spatial resource allocations are missing.

## Decision variables, physical model and constraints

A decision variable $a_i$ is treated area in m². Five variables correspond to
trees, cool roofs, green roofs, reflective pavements and water-based cooling.
Each supplied option has minimum and maximum treated areas. The engine calls
the Phase 3 surface-energy evaluator to compute an area-proportional rate for
each option, using one treated m² (or the reference area for smaller
footprints). Additional evaporation, shading, maturity, proposed albedo,
costs, and mean incoming shortwave assumptions use the Phase 3 definitions.

Let $e_i$ be the positive energy reduction per treated m², expressed relative
to the full reference area. The objectives are to maximise $\sum_i a_i e_i$
(W/m² of reference area) and minimise $\sum_i a_i c_i$ (INR),
$\sum_i a_i m_i$ (INR/year), and $\sum_i a_i w_i$ (L per specified period).
Dominance comparisons minimise the negative of the energy reduction.

| Constraint | Rule |
|---|---|
| Intervention bounds | $l_i \le a_i \le u_i$ |
| Total treated area | $A_{min} \le \sum_i a_i \le A_{available} \le A_{ref}$ |
| Installation, maintenance, water | Each objective total must be within its requested cap |
| Shared roof pool | Cool roof area + green roof area ≤ roof budget |
| Shared ground pool | Tree area + water-site area ≤ ground budget |
| Individual surface capacity | Tree, pavement and water-based allocations stay within their respective limits |
| Minimum cooling | $\sum_i a_i e_i \ge E_{min}$ |

With the disjoint-and-independent assumption enabled, multiple interventions
can occupy separate portions of the hypothetical reference area, including
separate allocations inside a shared pool. The model adds comparable
period-average energy changes only under that assumption. Without it, the
search admits only zero or one active intervention. Fixed servicing water
and nonlinear or coupled effects are outside the optimisation model. A
conditional surface-temperature estimate is returned only for a single active
intervention with a supplied coefficient, following Phase 3. The model
does not add temperature estimates.

## NSGA-II

The repository uses bounded NumPy NSGA-II because pymoo is unavailable. The
existing SciPy dependency provides linear feasibility checks and objective
endpoint seeds. Infeasible requests return their status directly, with all
request thresholds intact. Candidate allocation vectors are initialized with
seeded uniform sampling in the decision bounds and feasible endpoints.

Each generation applies constraint dominance, non-dominated sorting and
crowding distance. Rank-and-crowding tournaments select parents. Arithmetic
crossover and Gaussian per-variable mutation produce offspring. Bound clipping
and proportional contraction toward minimum allocations repair upper
resource excesses. Unmet lower constraints remain part of dominance. Elitist
survivor selection ranks parents and offspring together. A final archive
removes numerically duplicate allocations and extracts the non-dominated
set among all evaluated feasible allocations. This approximates a continuous
frontier. A fixed random seed reproduces portfolios for the same inputs
and runtime libraries.

Population and generation defaults are **36 and 24**, with seed **42**.
The API bounds them to **8–96** and **1–80**. The four representatives
come from the feasible front and require positive cooling. Maximum cooling
maximises energy reduction. Lowest cost minimises installation cost among
solutions meeting the request thresholds. Water efficient minimises water,
then prefers higher energy reduction and lower installation cost. The balanced
strategy minimises a weighted min–max-normalised score using **40% energy,
30% installation, 15% maintenance and 15% water**. Constant objectives
contribute zero. The zero-treatment allocation can appear on a frontier
when permitted, with no cooling recommendation assigned to it.

## Actual runs

Both API runs used a 1,000 m² reference area, six-hour period, 36 candidates,
24 generations, seed 42, a 50 m² minimum and explicit disjoint treatment.
The full inputs, solutions, resource slacks and baseline metadata were saved
in [phase4_examples.json](../data/optimization/phase4_examples.json).

| Run | Binding constraint at maximum cooling | Unique evaluated | Feasible | Non-dominated | Measured engine time |
|---|---|---:|---:|---:|---:|
| Pune budget case | ₹18,000 installation budget | 876 | 538 | 198 | 0.02668 s |
| Guwahati water case | 30 L per six hours | 888 | 804 | 134 | 0.03012 s |

In the Guwahati water case the roof and pavement budgets were also limited to
40 m² each. These are hypothetical input settings. Guwahati has no observed
baseline cells, and the standalone calculation requires no baseline.

| Case and strategy | Treated areas (m², rounded) | Energy reduction (W/m²) | Installation | Annual upkeep | Water (L/period) |
|---|---|---:|---:|---:|---:|
| Budget · maximum cooling / water efficient | 60 reflective pavement | 14.400 | ₹18,000 | ₹1,800 | 0 |
| Budget · lowest cost / balanced | 50 reflective pavement | 12.000 | ₹15,000 | ₹1,500 | 0 |
| Water · maximum cooling | 32 trees, 40 cool roofs, 40 reflective pavement | 27.682 | ₹48,800 | ₹4,720 | 30 |
| Water · lowest cost | 10 cool roofs, 40 reflective pavement | 12.000 | ₹16,000 | ₹1,600 | 0 |
| Water · balanced | 37.002 cool roofs, 0.005 green roofs, 39.994 reflective pavement, trace water-site area | 18.480 | ₹26,803.84 | ₹2,680.62 | 0.006 |
| Water · water efficient | 37.274 cool roofs, 39.796 reflective pavement | 18.497 | ₹26,848.58 | ₹2,684.86 | 0 |

Continuous allocations can contain small components. The API accepts nonzero
per-intervention minimums for planners who need binding minimum areas.
These examples do not assume constructability, municipal cost, actual
evapotranspiration, or measured cooling.

## API, dashboard and reproduction

| Route | Use |
|---|---|
| GET `/api/v1/optimization/config` | Catalogue, parameter metadata, optimiser bounds and editable example |
| POST `/api/v1/optimization/run?city=pune` | Validate request, optionally resolve baseline context, and return Pareto and strategy metadata |

The React lab is available at `/optimization` and uses the existing city
selector. It supports optional grid or cluster context, adjustable inputs,
a Recharts Pareto scatter plot with selectable axes, four strategy cards,
and per-solution inspection. Exports include portfolio JSON, frontier CSV
and strategy summary JSON with assumptions, units, constraints and data
quality. The lab requires the user to opt in to the disjoint-and-independent
assumption before requesting multi-intervention portfolios.

```bash
python -m unittest discover -s tests -p 'test_tapas*.py' -v
python -m uvicorn api.main:app --reload
npm --prefix frontend run dev
```

Submit either exact saved example to the running API:

```bash
python -c 'import json; print(json.dumps(json.load(open("data/optimization/phase4_examples.json"))["budget_constrained"]["assumptions"]))' |
  curl -sS -H 'Content-Type: application/json' --data-binary @- 'http://localhost:8000/api/v1/optimization/run?city=pune'
```

For the water case use `water_constrained` and `city=guwahati`.
The default example is also available as `example` from GET config.

## Verification

The complete suite passed **50 tests**, including 10 optimiser tests. The
tests covered sorting, crowding, constraint and water compliance, duplicate
removal, frontier correctness, reproducibility, infeasibility, representative
selection, zero treatment, API and the site-specific guard. The run endpoint
was also exercised for every city. Both modified JSX entry points transpiled
successfully. An isolated export check verified CSV data and assumption
metadata using the actual water-constrained frontier. Vite remains
unavailable locally due to missing frontend dependencies, so a full
production build and in-browser chart verification remain pending.

[Deb et al., 2002, NSGA-II](https://doi.org/10.1109/4235.996017)
