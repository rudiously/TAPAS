# Validation and what model scores mean

A test is useful when it resembles a future challenge. Adjacent squares can be similar and the same square appears on multiple dates. Random row splits can put near duplicates on both sides, so a spatial result must specify its holdout strategy.

| Protocol | Implementation and interpretation |
|---|---|
| Spatial block cross-validation | Group by city and 2,500 m block based on projected coordinates. All registered observations from one cell use its first block. GroupKFold uses up to four folds. |
| Temporal holdout | Shared boundary is the earliest latest date among included cities. Train earlier, test on or after boundary. Purge optical scenes shared with the holdout. Spatial overlap is possible. |
| Joint holdout | Intersect spatial train/test groups with the temporal masks. Empty folds are excluded. |
| Leave-one-city-out | Each eligible city in turn is held out entirely. Available in pooled report. Two directions measure transfer only between Pune and Delhi. |

Let $e_i=y_i-\hat y_i$ and $n$ be test rows. MAE is $\sum|e_i|/n$ in °C. Mean squared error (MSE) is $\sum e_i^2/n$ in °C². Root mean squared error (RMSE) is $\sqrt{\mathrm{MSE}}$ in °C and penalizes larger errors more strongly. Coefficient of determination is $R^2=1-\sum e_i^2/\sum(y_i-\bar y)^2$. It is dimensionless and can be negative. Hypothetical observed [40,44] and predicted [41,42] yield MAE 1.5°C, MSE 2.5°C², RMSE 1.581°C and $R^2=0.375$.

Published metrics are held-out evaluation outputs. SHAP artifacts typically describe the final fitted model, and one case's fit-versus-observation difference is not an independent test error. No calibrated operational interval is advertised for real data. Read chapter 17 for metrics per variant and split.

Trace: `models/tapas_train.py:spatial_groups,temporal_partition,validation_splits,scores,evaluate`, `models/tapas_reliability.py:calibrate_spatial`.
