# Viva and judge preparation with 105 questions

Use the short answers for rehearsal. For technical review, follow the corresponding formulas and evidence chapters.

## Beginner

**1. What is TAPAS?**

A decision-support dashboard linking satellite heat, model explanations and conditional planning options.

**2. What does TAPAS stand for?**

Thermal Analysis & Planning for Adaptive Sustainability.

**3. Who uses TAPAS?**

Urban planners, GIS analysts, students, researchers and evaluation teams.

**4. What is LST?**

Land surface temperature, the radiometric temperature of the viewed surface.

**5. What is an urban heat island?**

Urban warmth relative to a specified reference, measurement and time.

**6. What is surface UHI?**

A contrast in urban and reference surface temperatures.

**7. What is atmospheric UHI?**

Urban–reference contrast in air temperature.

**8. What is an urban heat hotspot?**

A location of elevated heat or, statistically, an unusually warm neighborhood under a test.

**9. What is remote sensing?**

Measuring an object or surface from a distance using a sensor.

**10. What is a satellite band?**

A range of wavelengths sampled by the sensor.

**11. What is NDVI?**

Normalized Difference Vegetation Index, based on near infrared and red reflectance.

**12. What is NDBI?**

Normalized Difference Built-up Index, based on shortwave infrared and near infrared.

**13. What is NDWI in TAPAS?**

The green-minus-NIR normalized difference for water-related contrast.

**14. What is albedo?**

The fraction of incoming shortwave energy reflected by a surface.

**15. What is evapotranspiration?**

Evaporation plus plant transpiration.

**16. What is a pixel?**

One sample on a regular image lattice.

**17. What is a grid cell?**

A mapped analysis square containing or summarizing satellite samples.

**18. What is a grid-date observation?**

One observed grid cell and one acquisition date.

**19. What is QA?**

Quality assurance, including flags and checks that determine which observations qualify.

**20. What is a candidate surface?**

A mapped or assumed envelope that can be investigated for treatment.

## Intermediate

**21. Why use Landsat?**

Its calibrated Level-2 surface-temperature product provides the observed target.

**22. Why use Sentinel-2?**

Its optical bands provide vegetation, water, built-up and reflectance predictors.

**23. What is the actual grid resolution?**

500 m for the active Pune and New Delhi releases.

**24. What does 30 m Landsat spacing mean?**

The product's delivery lattice. Native thermal sampling is coarser.

**25. What is a CRS?**

A convention that locates and measures coordinates on Earth.

**26. Why use a metric projection?**

It supports area in square metres and neighborhood distances in metres.

**27. What is temporal alignment?**

Matching optical imagery near a Landsat observation date.

**28. What happens if several Sentinel tiles intersect one city?**

The acquisition evaluates same-day mosaics and compares coverage.

**29. Why use median imputation in Ridge?**

It provides a robust fill learned within the fit partition.

**30. Why is XGBoost useful?**

Boosted trees model nonlinearities and interactions among predictors.

**31. Why train Ridge?**

It is a simple regularized comparison.

**32. Why use SHAP?**

It partitions model output into baseline and feature contributions.

**33. Why split by spatial blocks?**

Nearby and repeated grid cells can look alike and otherwise inflate validation scores.

**34. Why do both hot and cold statistics appear?**

Gi* is signed and tests unusually high or low neighborhoods.

**35. What is a recurring hotspot?**

A cell with adequate dates and enough significant hot occurrences under the frequency rule.

**36. Which interventions are available?**

Trees, cool roofs, green roofs, reflective pavement and water-based cooling.

**37. What is a planning report?**

A record tying selected site evidence to scenarios, portfolios and assumptions.

**38. How does road length differ from pavement area?**

A mapped centerline measures length. Area screening uses explicitly mapped polygons.

**39. Why include cost and water separately?**

A budget-feasible option can still exceed water or maintenance capacity.

**40. How do you compare dates on the UI?**

Select the city and switch acquisition dates in Hotspot Explorer.

## Advanced

**41. What is Gi*?**

A standardized weighted local sum relative to the global sample distribution.

**42. Does Gi* include the focal cell?**

Yes, the active binary weight matrix includes self.

**43. What does the default 750 m radius govern?**

Projected centroid distance for daily Gi* neighborhoods.

**44. Does 750 m also define the connected cluster boundary?**

Clusters instead use touching or almost-touching cell polygons.

**45. What is nominal significance?**

A statistical threshold before adjustment for the full set of tests.

**46. Why use BH FDR?**

Many cell tests are performed on a date, so adjustment reduces false discoveries under its applicable assumptions.

**47. What is the recurrence null?**

Exchangeability of observed temperatures over fixed valid positions for the permutation procedure.

**48. What is spatial leakage?**

Train/test sharing of correlated locations or the same registered grid across dates.

**49. How does temporal validation handle optical reuse?**

It purges earlier rows sharing Sentinel scenes with evaluation rows.

**50. What is joint holdout?**

Train on earlier dates and separate blocks, and evaluate later dates in held-out blocks.

**51. How is city transfer tested?**

Fit on one eligible city while testing on the other.

**52. What are actual constraints in the real feature vector?**

NDVI, albedo and vegetation fraction are nonincreasing. Three remaining features are unrestricted.

**53. What is XGBoost's contribution backend?**

The booster returns exact TreeSHAP values via pred_contribs.

**54. Are SHAP values the same as permutation importance?**

SHAP attributes prediction output. Permutation importance measures score change under feature shuffling.

**55. What is a feasible optimizer solution?**

An area allocation satisfying bounds, resource limits and the requested treatment and energy minima.

**56. Why seed with linear programming?**

It supplies plausible feasible starts using linearized per-area rates and constraints.

**57. What is crowding distance?**

A ranking aid that preserves diversity in objective space.

**58. Is NSGA-II a guarantee of the global Pareto frontier?**

The result is nondominated among evaluated feasible allocations under the request.

**59. How are competing roof allocations controlled?**

Both consume the shared roof pool capacity.

**60. What does the independence flag do?**

It permits mixed portfolios under explicit disjoint-area and independent-effect assumptions.

## Mathematics

**61. Calculate LST for DN 50,000.**

About 46.751°C after scaling and Kelvin conversion.

**62. What is NDVI for NIR 0.5 and red 0.1?**

0.667.

**63. What is NDBI for SWIR 0.3 and NIR 0.2?**

0.2.

**64. What is NDWI for green 0.25 and NIR 0.05?**

0.667.

**65. What is estimated albedo when all input reflectances are 0.2?**

0.2014.

**66. What if the ratio denominator is zero?**

The code returns missing for that sample.

**67. What coverage results from 2 valid samples of 4?**

50% sample coverage.

**68. How is temperature anomaly computed?**

Subtract the valid acquisition mean from one cell's temperature.

**69. What does a positive Gi* z-score imply?**

The weighted neighborhood is on the warm side of the global expectation.

**70. What is the smallest p-value with 999 permutations?**

0.001 with the add-one rule.

**71. What frequency is 3 hot dates out of 5 valid dates?**

0.6.

**72. What does alpha do in Ridge?**

It weights the squared coefficient penalty.

**73. How are SHAP contributions added?**

Baseline plus the sum equals the model prediction up to floating-point rounding.

**74. What is MAE for residuals [−1,2]?**

1.5°C.

**75. What is RMSE for residuals [−1,2]?**

Square root of 2.5, approximately 1.581°C.

**76. Can R² be negative?**

Yes, squared error can exceed the dataset-mean benchmark.

**77. What energy change follows for albedo increase 0.4 at 600 W/m² and 10% treatment?**

−24 W/m² across the reference footprint.

**78. What ΔT follows from −24 W/m² and a coefficient of 20?**

−1.2°C conditional surface-temperature change.

**79. What is irrigation demand for 1 mm across 100 m² at 80% efficiency?**

125 L before extra service water.

**80. What installation cost follows at ₹500/m² for 100 m²?**

₹50,000.

## Scientific validation

**81. What is confirmed about the active real row counts?**

Pune 9,890 and Delhi 32,552, for 42,442 QA-masked rows.

**82. Why is the pooled training count smaller?**

72 Delhi rows fail the optical predictor eligibility gate.

**83. How many verified acquisition dates are used per real-data city?**

Pune five and Delhi four.

**84. How many active real predictors enter training?**

Six optical predictors.

**85. Does 100% grid coverage mean all pixels are valid?**

Grid coverage measures qualifying cells, while sample coverage describes pixels within cells.

**86. Can the real model use temperature-derived predictors?**

Its feature contract avoids target-derived variables and uses optical inputs.

**87. Does a good spatial score imply a good temporal score?**

Each score addresses generalization under a different split.

**88. Are local SHAP explanations out-of-sample metrics?**

Local explanations describe fitted output for one record. Use held-out reports for performance.

**89. Can the constrained model lose to the unconstrained model?**

Yes. Physical priors change the learnable response and bias–variance trade-off.

**90. Why are there separate data modes?**

To preserve provenance and prevent synthetic demonstration results from being mistaken for observed performance.

**91. What is validation scope for cross-city results?**

Two city-to-city transfers between Pune and Delhi.

**92. What is a calibrated interval?**

An interval evaluated against independent residuals to establish empirical coverage.

**93. Are prediction intervals available?**

The shipped real release does not advertise calibrated uncertainty.

**94. Is sensitivity to the heat-transfer coefficient a confidence interval?**

It is scenario variation across supplied coefficient values.

**95. What remains unverified after the tests were run?**

An active Python test-client dependency blocked six module imports. Historical test counts are separate.

## Challenging judge questions

**96. Why not plant trees everywhere?**

**Spoken answer.** A mapped park is a search envelope. Planting depends on roots, space, ownership and water.

**Technical answer.** Tree cooling combines shade and evaporation under stated inputs. Field staff must assess utilities, survival, mature canopy, irrigation and maintenance.

**97. Does SHAP prove causation?**

**Spoken answer.** SHAP explains the model prediction.

**Technical answer.** The estimated contributions depend on chosen predictors, their dependencies, the trained trees and reference conventions. A causal claim needs an appropriate design and field evidence.

**98. Can TAPAS guarantee temperature reduction?**

**Spoken answer.** It reports conditional surface changes.

**Technical answer.** The energy calculation varies with irradiance, area, albedo, ET and effective transfer. Verified change requires instrumented before/after or controlled observations.

**99. Why does the constrained model perform differently?**

**Spoken answer.** A physical prior restricts how the model fits.

**Technical answer.** The prior can suppress noise or remove patterns useful in a particular split. Compare variants within the same held-out rows and report chapter 17 metrics.

**100. Why is LST different from air temperature?**

**Spoken answer.** LST measures a surface. A weather station measures surrounding air.

**Technical answer.** The radiometric mixture includes roofs, soil or canopy. Human comfort also depends on radiation, humidity, wind, clothing and activity.

**101. Are all 20 cities scientifically validated?**

**Spoken answer.** Two cities have active QA-masked real ML releases.

**Technical answer.** Other registry entries have distinct legacy or unavailable states. Some legacy cities support exploratory statistics. None should inherit Pune or Delhi model scores.

**102. Why should a planner trust TAPAS?**

**Spoken answer.** The planner can inspect provenance and assumptions.

**Technical answer.** A report carries source dates, QA, validation scope and site evidence. Candidate envelopes and conditional outputs support pilot screening and independent verification.

**103. How is it different from an ordinary GIS dashboard?**

**Spoken answer.** The selected hotspot carries through explanation, scenarios, portfolio search and reporting.

**Technical answer.** The application connects independent analyses in shared city/date/grid context and exposes trade-offs and availability.

**104. How do you know a recommendation is feasible?**

**Spoken answer.** We check the request against mapped or assumed area and resource bounds.

**Technical answer.** Structural, legal, material and operating conditions still require field verification. Optimizer feasibility pertains to its mathematical constraints.

**105. What if satellite data is missing?**

**Spoken answer.** The interface shows unavailability or partial coverage, and hypothetical planning can remain available.

**Technical answer.** Invalid pixels and unavailable optical data have separate paths. The system carries masked observations and training gates and keeps synthetic mode explicitly labelled.
