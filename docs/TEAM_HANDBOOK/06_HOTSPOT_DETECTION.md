# Spatial statistics and recurring heat

One hot square is a high reading. A statistical hotspot is a square whose neighborhood has unusually high values relative to the acquisition as a whole. A connected cluster joins adjacent significant hot squares. A persistent hotspot passes the recurrence rule across multiple available dates.

Spatial autocorrelation means nearby measurements may resemble one another. A neighborhood defines which cells influence the test. TAPAS computes Euclidean distances between projected centroids. The default distance is 750 m and binary weights include the focal cell itself. Queen contiguity is a different rule used later for clusters: touching at an edge or corner counts, with 0.01 m tolerance.

$$z_i=\frac{\sum_j w_{ij}(x_j-\bar{x})}{s\sqrt{k_i(n-k_i)/(n-1)}}.$$

Here $i$ is the focal cell, $j$ indexes valid cells, $x_j$ is LST in °C, $\bar{x}$ is the date mean, $s$ is population standard deviation in °C, $n$ is the number of valid cells, $w_{ij}$ is 1 inside the radius including self and 0 otherwise, and $k_i=\sum_jw_{ij}$. A z-score is dimensionless. Isolated, constant or degenerate cases return undefined scores. LST anomaly is $x_i-\bar{x}$ in °C.

**Hypothetical example.** Four cells read 30, 32, 36 and 38°C. Mean is 34°C and population standard deviation is $\sqrt{10}$. A neighborhood containing the last two has centered sum 6, $k=2$ and $z=6/(\sqrt{10}\sqrt{4/3})\approx1.643$. That alone is below the first nominal hot threshold.

The nominal two-sided p-value is $2\Phi(-|z|)$, where $\Phi$ is the standard normal cumulative distribution. Nominal map labels use absolute thresholds 1.645, 1.96 and 2.576. A p-value concerns the test statistic under a null model. Testing many cells can create chance discoveries, so the code applies Benjamini–Hochberg false discovery rate (FDR) adjustment over finite p-values per date. If sorted p-values are $p_{(r)}$ for rank $r$ among $m$ tests, adjusted $q_{(r)}=\min(1,\min_{j\ge r}mp_{(j)}/j)$. At FDR 0.05, positive significant Gi* cells enter connected hot clusters. For example, sorted p-values 0.01, 0.04 and 0.2 become 0.03, 0.06 and 0.2.

Persistence independently permutes temperature labels at fixed valid grid positions. It compares absolute local sums and uses $p=(1+b)/(1+B)$, with $B$ permutations and $b$ exceedances inclusive of ties. With $B=999$, the smallest possible p-value is 0.001. Benjamini–Hochberg power depends on how many cells share small p-values. Recurrence is significant hot dates divided by valid dates. At least three valid dates, at least two hot dates, and frequency at least 0.5 give recurring status. Otherwise, at least one hot date with sufficient observations gives occasional status. An absent date contributes no observation.

Sensitivity compares 500, 750 and 1,000 m. Jaccard similarity is intersection size divided by union size. These results describe the selected acquisitions.

Trace: `models/tapas_hotspots.py:distance_weights,gi_star,adjust_bh,classify,identify_clusters,analyze_date`; `models/tapas_persistence.py:permutation_significance,recurrence`. Chapter 17 reports per-date counts and radius sensitivity.
