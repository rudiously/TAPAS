# Physics-informed constraints

A flexible model can follow correlations that contradict a useful physical prior. In TAPAS, the prior takes the form of a monotonic constraint on selected inputs. Holding the remaining inputs fixed, a nonincreasing constraint requires $f(x_1,\dots,a,\dots)\ge f(x_1,\dots,b,\dots)$ when $a\le b$. A nondecreasing constraint reverses the comparison. Flat predictions are allowed.

| Feature | Direction in active constrained model | Rationale and limitation |
|---|---|---|
| NDVI | −1 | More vegetation signal is consistent with shade and ET in many contexts. |
| Vegetation fraction | −1 | A larger classified vegetated fraction may lower modelled LST with other features fixed. |
| Estimated albedo | −1 | Higher shortwave reflectance generally reduces absorbed solar energy under equal illumination. Optical proxy uncertainty remains. |
| NDBI, NDWI, water fraction | 0 | No monotonic direction prescribed in the active vector. |
| Impervious fraction | +1 in configuration when present | History or other compatible models only. It is absent from the active real input table. |

Feature order is NDVI, NDBI, NDWI, estimated albedo, vegetation fraction and water fraction, with vector $(-1,0,0,-1,-1,0)$. The unconstrained variant passes zeros. The trained ordering limitation does not establish the effect of changing land cover on a real site. Correlated features, seasonal shifts and missing inputs can make the prior less predictive. Chapter 17 compares the actual error by validation method.

Physics-informed ML is the broad use of physical knowledge in modelling. Physics-constrained ML imposes an explicit restriction. A Physics-Informed Neural Network (PINN) typically includes governing-equation residuals in neural-network training. TAPAS uses constrained trees and a separate reduced cooling calculator. No PINN, SOLWEIG or coupled urban climate solver is part of the documented active implementation.

Trace: `pipeline/ml_features.py:MONOTONIC_DEFAULTS`, `models/tapas_train.py:monotonic_vector,make_model`.
