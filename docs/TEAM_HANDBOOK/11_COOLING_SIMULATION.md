# Cooling scenarios and conditional physics

The calculator asks what would happen to a simplified surface-energy budget if a specified area were treated. The measured baseline, model prediction, conditional scenario and field-measured intervention response each answer a different question. **Status: ASSUMPTION-BASED SIMULATION.**

## Shared equations

Let $A$ be the analysis footprint in m², $A_a$ available surface area, $t$ treated fraction, $A_t=A_a t$ treated area and $f=A_t/A$ footprint fraction. The available area must fit within the footprint. Let $S$ be incoming shortwave W/m², $a_0,a_1$ albedo fractions, $q$ shade fraction, $m$ canopy maturity (default 1 in non-tree calculations), $e$ additional evaporation depth in mm per period, $h$ period in hours, $\eta_w$ water efficiency and $L_v=2.45\times10^6$ J/kg.

$$\Delta Q_{SW}=\begin{cases}-S(a_1-a_0)f & \text{reflective roof or pavement}\\-S(1-a_0)qmf & \text{trees}\\0 & \text{other cases}\end{cases}$$

$$ Q_{LE}=\frac{L_v e m f}{3600h},\qquad
\Delta Q=\Delta Q_{SW}-Q_{LE},\qquad \Delta T=\Delta Q/H_e.$$

One mm of water per square metre equals one kg or approximately one litre. $H_e$ is the effective heat-transfer coefficient in W/(m²·K). Negative $\Delta T$ means conditional cooling. Positive benefit is $-\Delta T$. Without a coefficient the temperature result is unavailable. The active `record_effect` initializes its estimated post-intervention absolute LST field to null. Energy is a flux, so W/m² should be spoken as watts per square metre.

$$W=emA_t/\eta_w+W_s,\qquad C_{install}=A_t c_i,\qquad C_{maint}=A_t c_m.$$

$W$ and service water $W_s$ are litres per period, $c_i$ is ₹/m² and $c_m$ is ₹/(m²·year). Excess water demand makes a scenario infeasible. Reflective interventions reject decreased albedo. Cost totals require corresponding rates.

## Inputs and hypothetical examples

Use $A=1000$ m², $A_a=200$ m², $t=0.5$, $A_t=100$ m², $h=6$ hours and $H_e=20$ W/(m²·K). For rows using water, assume $e=1$ mm, efficiency 0.8 and water supply 1,000 L. For reflective surfaces assume $S=600$, $a_0=0.2$, $a_1=0.6$. All rows use ₹500/m² installation and ₹50/m²/year maintenance, yielding ₹50,000 and ₹5,000/year individually.

| Intervention | Equation inputs and hypothetical calculation | Site checks |
|---|---|---|
| Urban trees | Shade 0.5 and maturity 0.75. Shortwave −18.00 plus latent removal 8.51 W/m² gives net −26.51 and ΔT −1.33°C. Water 93.75 L. | Plantable space, roots, utilities, canopy survival, access and water. Park envelope is a search area. |
| Cool roof | Albedo increase 0.4 gives net −24.00 W/m² and ΔT −1.20°C. | Roof material, condition, ownership and access. |
| Green roof | Latent removal 11.34 W/m² gives ΔT −0.57°C. Water 125 L. | Structural loads, drainage, irrigation and maintenance. |
| Reflective pavement | Same assumed albedo and irradiation as roof example give ΔT −1.20°C. | Explicit paved area, traffic, glare, safety and maintenance. |
| Water-based cooling | Latent removal 11.34 W/m² gives ΔT −0.57°C. With 20 L service demand, total is 145 L. | Water supply, hygiene, drainage and suitable footprint. |

Catalogue UI examples include 50% treatment, 200 m² surface, cost rates 500 and 50, incoming solar 600, albedo 0.2 to 0.6, 1 mm evaporation, and tree shade/maturity 0.5 and 0.75. The schema requires supplied treatment inputs. Bounds are fractions/albedo in [0,1], irradiation [0,1500] W/m², evaporation [0,50] mm, efficiency [0.01,1], period [0.25,24] hours, effective coefficient [1,200], area up to $10^{12}$ m², water up to $10^{13}$ L and each cost rate up to $10^7$ in its respective unit.

Mapped limits apply candidate caps to an assumption-based request for a grid. Data-supported mode requires specific verified inputs, often unavailable. For a supplied ordered coefficient range the calculator reports cooling sensitivity as $-\Delta Q/H_{high}$ through $-\Delta Q/H_{low}$. The scenario engine withholds combined temperature change if multiple measures are active. It also screens shared pools, combined declared areas and water. Roof/park/road map entries require independent site checks. No field-measured efficacy or calibrated confidence interval is asserted.

Trace: `models/tapas_cooling.py:CATALOGUE,CoolingRequest,verified_inputs,record_effect,portfolio,simulate`; `models/tapas_inventory.py:measures,evidence`. Historical C1 feature-edit scenario path lives separately in `models/simulate.py`.
