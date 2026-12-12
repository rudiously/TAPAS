# Mathematical formula reference

Start by reading the units. A fraction is dimensionless, a surface flux is W/m² and a temperature change is in K or °C with the same numerical magnitude. The full derivations, variable definitions and implementation context are in chapters 3–12. Below, sample inputs are hypothetical.

| Equation | Formula and valid scope | Worked check and trace |
|---|---|---|
| Landsat conversion | $0.00341802D+149-273.15$ for QA-accepted DN in [293,61440] | DN 50000 → 46.751°C. `tapas_real.py:landsat_celsius` |
| Sentinel reflectance | $(D+o)/Q$ for positive DN, with metadata offset $o$ and quantifier $Q$ | $(3500-1000)/10000=0.25$. `sentinel_reflectance` |
| Normalized difference | $(a-b)/(a+b)$, valid positive denominator | NDVI NIR/red gives $(0.5-0.1)/0.6=0.667$. NDBI SWIR/NIR and NDWI green/NIR use the same operator. `ratio,optical_features` |
| Albedo estimate | $0.356B02+0.130B04+0.373B08+0.085B11+0.072B12-0.0018$ with bands as reflectance | All bands 0.2 gives 0.2014. Retain [0,1]. `optical_features` |
| Mean and coverage | Mean $\sum x_j/n_v$, sample coverage $n_v/n_s$, where $n_v$ is valid count and $n_s$ total labeled samples | 40 and 44 valid out of 4 → 42°C and 0.5. `aggregate` |
| City coverage | 100 times usable grid count divided by total possible grid count | 70/100 → 70%. `quality_report` |
| Vegetation and water | SCL class-4 or class-6 count divided by acceptable SCL count | 3 vegetation and 1 water among 5 → 0.6 and 0.2. `optical_features,aggregate` |
| LST anomaly | $x_i-\bar x$ relative to date mean | 45 − 41 = +4°C. `tapas_hotspots.py:analyze_date` |
| Gi* | $\sum w_{ij}(x_j-\bar x)/(s\sqrt{k_i(n-k_i)/(n-1)})$ | Four-cell example gives 1.643. Undefined in degenerate cases. `gi_star` |
| Two-sided normal inference | $2\Phi(-|z|)$, finite z | $z=1.96$ gives about 0.05 before correction. `analyze_date` |
| BH adjustment | Sorted $q_{(r)}=\min(1,\min_{j\ge r}mp_{(j)}/j)$ | [0.01,0.04,0.2] → [0.03,0.06,0.2]. `adjust_bh` |
| Permutation p | $(1+b)/(1+B)$, exceedances $b$, permutations $B$ | $b=0,B=999$ → 0.001. `tapas_persistence.py:permutation_significance` |
| Recurrence and Jaccard | Hot dates / valid dates. Jaccard $\lvert A\cap B\rvert/\lvert A\cup B\rvert$ | 2 of 3 → 0.667. Sets with 2 common among 5 combined → 0.4. `recurrence,publish_persistence` |
| Ridge | Squared residual sum plus $\alpha\sum\beta_j^2$ | Centered example slope 1.333. Library implementation called by `tapas_train.py:make_model`. |
| Boosting update | $\hat y_t=\hat y_{t-1}+\eta f_t(x)$ with learning rate $\eta$ | 42 + 0.1 × 3 = 42.3°C. Supporting library theory in chapter 7. |
| Monotonicity | When $a\le b$, a constrained nonincreasing feature must satisfy $f(a)\ge f(b)$ with others held fixed | A rise in NDVI from 0.2 to 0.4 can keep or lower the constrained prediction. `monotonic_vector` |
| SHAP | Weighted marginal contributions, then $\hat y=\phi_0+\sum\phi_j$ | 43 − 1.4 + 0.8 + 0.1 = 42.5°C. `tree_shap,explain_cell` |
| MAE, MSE, RMSE and R² | With errors $e_i=y_i-\hat y_i$, mean absolute error, mean squared error, its square root, and $1-\sum e_i^2/\sum(y_i-\bar y)^2$ | Errors [−1,2] give 1.5, 2.5 and 1.581. With actuals [40,44], R² is 0.375. `scores` reports MAE, RMSE and R². |
| Treated area | $A_t=A_a t$, relative footprint $f=A_t/A$ | 200 × 0.5 = 100 m², 100/1000 = 0.1. `tapas_cooling.py:record_effect` |
| Shortwave | Reflective $-S(a_1-a_0)f$, tree $-S(1-a_0)qmf$ | Examples give −24 and −18 W/m². `record_effect` |
| Latent term | $L_v e m f/(3600h)$ | 1 mm over six hours and 0.1 area fraction gives 11.34 W/m². `record_effect` |
| Net and temperature | $\Delta Q=\Delta Q_{SW}-Q_{LE}$, $\Delta T=\Delta Q/H_e$ | −24/20 = −1.2°C. `record_effect` |
| Water and cost | $W=emA_t/\eta_w+W_s$ and area × unit rate | 1 × 100 / 0.8 + 20 = 145 L. Rate ₹500 gives ₹50k. `record_effect` |
| Site priority | $\sum_{k\in O}w_kv_k/\sum_{k\in O}w_k$ over observed components $O$ | If only anomaly 0.6 and significant hot flag 1 exist in a simplified example, weights 0.3 and 0.2 give 0.76. `tapas_inventory.py:priority` |
| Portfolio | Minimize $x^TR$ over lower/upper bounds and linear constraints $Mx\le b$ | ₹500/m² and ₹50k cap imply $x\le100$ m². Four objective columns and constraints are in chapter 12. `tapas_optimizer.py:coefficients,constraint_matrix,optimize` |

## Historical C1 feature transforms

The active real model uses the six optical features. Historical code additionally derives vegetation/impervious ratio $v/(i+0.01)$, green deficit $\max(0,1-v-p)$, thermal-mass proxy $d h_b$, cooling-potential proxy $(1-v)S$, and sky-view proxy $1-0.5h_b/h_{max}$ after the source's height preparation, defaulting to 1 for zero maximum. $v,i,p$ are vegetation, impervious and park fractions, $d$ is generator building density and $h_b$ is building height. These are engineered proxies. For $v=0.25,i=0.50,p=0.10,S=600$, the ratio is 0.490, deficit 0.65 and cooling-potential proxy 450. See `pipeline/feature_transforms.py:compute_derived_features` and callers in `models/simulate.py`. The handbook enumerates active scientific equations and principal historical feature transforms. Internal library update equations and every historical generator constant are outside this formula reference.
