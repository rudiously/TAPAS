# How SHAP explains one prediction

Explainable artificial intelligence (XAI) helps people inspect a model. A black-box model can produce accurate predictions while making its reasoning hard to read. A local explanation concerns one row, while a global summary combines contributions across reference rows.

SHAP means SHapley Additive exPlanations. Its supporting game-theory formula is

$$\phi_j=\sum_{S\subseteq F\setminus\{j\}}\frac{|S|!(M-|S|-1)!}{M!}\Big[v(S\cup\{j\})-v(S)\Big].$$

$F$ is the feature set of size $M$, $j$ is the feature being explained, $S$ is a subset without $j$, $|S|$ is its size, and $v(S)$ describes model output under the explainer's convention for the given subset. The factorial weighting averages marginal contributions across feature orderings. Exact TreeSHAP exploits decision-tree structure. In TAPAS, the XGBoost booster computes contributions via `pred_contribs=True` and returns the bias term as the final column.

$$\hat T=\phi_0+\sum_j\phi_j.$$

$\phi_0$ is the model baseline, $\phi_j$ is a signed contribution and $\hat T$ is the model output. In this regression all three are in °C or equivalent temperature differences. **Hypothetical:** baseline 43, NDVI −1.4, built-up index +0.8, other features +0.1 gives 42.5°C. If observed LST is 44°C, the signed observed-minus-predicted residual is +1.5°C.

A bar chart of mean $|\phi_j|$ ranks magnitude. A beeswarm shows per-row signed values and feature levels. A waterfall adds contributions for one case from the baseline. Inspect the available dashboard charts before claiming a particular plot type. Reference-row scope, city, model variant and date affect interpretation. Correlation and shared information can redistribute contributions. A scenario's physical effect requires separate evidence.

Trace: `models/tapas_train.py:tree_shap,train`, `models/tapas_reliability.py:explain_cell`, `api/routers/ml.py:drivers,explain`, `frontend/src/pages/DriversView.jsx`. Chapter 17 reads ranked actual results from the model artifacts.
