# Research gap and contribution

A heat map shows a temperature distribution. A field team also needs to know whether heat recurs, which inputs influence a model estimate, which surfaces warrant inspection and which actions fit limited resources. A standalone model may give a prediction without supplying this planning context.

TAPAS integrates daily and recurring hotspot evidence, explicit source quality, interpretable real-data and demonstration modes, mapped intervention envelopes, conditional simulation and constrained portfolio search. Its practical contribution is a continuous analyst workflow. Its scientific contribution in the current prototype is the explicit evaluation and evidence separation, including spatial and temporal splits, sensitized recurrence and physically motivated tree constraints. Its software contribution is the shared city/date/grid context across independent modules and report generation.

The comparison is against a generic baseline heat-map workflow. No exhaustive literature review or claim of global novelty was performed for this repository handbook. Satellite processing, Gi*, tree boosting, SHAP and NSGA-II have established origins. The team should present the particular integration and validation evidence.

Trace: `frontend/src/planningContext.js`, `api/routers/planning.py:planning_report`, `docs/PHASE_6_PRODUCT_INTEGRATION.md`, `docs/PHASE_11_INTERVENTION_FEASIBILITY.md`.
