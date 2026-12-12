# What TAPAS does

A planner with money for one pilot needs to know which consistently hot neighborhood to investigate and which options deserve a field survey. A temperature map alone cannot answer these follow-up questions. TAPAS links a heat map, model explanations, conditional intervention scenarios and report generation into a single decision-support workflow.

| Planning question | TAPAS output |
|---|---|
| Where is it hot? | Date-specific Landsat-derived surface temperature and statistical hotspot map. |
| Is it repeatedly hot? | Recurrence across eligible acquisitions. |
| Why might the model predict a high temperature? | Signed feature contributions from a fitted tree model. |
| Where can we investigate an intervention? | A selected grid and mapped candidate surface envelopes where present. |
| How much difference could it make? | Surface-energy and conditional surface-temperature changes under stated parameters. |
| What could it cost? | Treated area multiplied by user-supplied unit costs, with portfolio constraints. |

Imagine a hypothetical Pune neighborhood with paved streets, sun-exposed roofs and a small park. Pick a warm grid and check whether its surrounding grids are also unusually warm. Read the model explanation to understand what vegetation or built-up signals contributed to its prediction. Inspect the mapped building envelope, test a reflective roof scenario, then ask the planner to verify roof ownership, condition, material and accessibility.

Users include planners, GIS analysts, sustainability teams, students and researchers. Primary applications include hotspot screening, study-area comparison and preparation of pilot proposals. Experimental cooling requires field observations and a credible comparison design. Current evidence is concentrated in Pune and New Delhi.

Repository entry points are `frontend/src/App.jsx`, `api/main.py` and `api/routers/planning.py:planning_report`.
