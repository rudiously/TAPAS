# Machine learning and regression

Artificial intelligence is the broader field of systems that perform tasks such as recognizing patterns or making decisions. Machine learning estimates patterns from examples. In supervised learning each training row has inputs and a known target. TAPAS predicts continuous degrees Celsius, so the task is regression. Classification instead predicts a category, such as cloud or clear.

A feature is an input measurement. A parameter is learned during fitting, such as a tree split or a linear coefficient. A hyperparameter controls how fitting proceeds. A loss function quantifies prediction errors. Training learns from examples, inference applies the fitted model, and testing estimates how well it generalizes to unseen data. Overfitting learns details peculiar to training. Underfitting misses useful patterns. Leakage lets test information influence training and can make validation look easier than deployment.

## Ridge baseline

$$\hat y_i=\beta_0+\sum_j\beta_j x_{ij},\qquad
\min_\beta\sum_i(y_i-\hat y_i)^2+\alpha\sum_j\beta_j^2.$$

$y_i$ is observed LST, $\hat y_i$ predicted LST, $x_{ij}$ feature $j$ for row $i$, $\beta_0$ intercept, $\beta_j$ feature coefficient, and $\alpha$ strength of the squared L2 penalty. The intercept is excluded from the penalty. The real training pipeline uses median imputation inside each fit followed by default scikit-learn Ridge. Illustrative centered inputs $-1,1$ and temperatures $-2,2$ relative to a baseline give slope $4/(2+1)=1.333$ with $\alpha=1$. The shrunk slope makes a simple comparison model.

## XGBoost

A regression tree asks questions such as “is NDVI above 0.3?” and returns one numeric leaf value. An ensemble combines trees. Gradient boosting adds new trees to reduce errors left by earlier trees. Under squared error, residual $y_i-\hat y_i$ is proportional to the negative gradient.

A supporting XGBoost objective is $\sum_i\ell(y_i,\hat y_i)+\sum_t\Omega(f_t)$, with tree penalty $\Omega=\gamma L+\frac12\lambda\sum_l w_l^2$ for standard L2 exposition. $f_t$ is a tree, $L$ its leaf count, $w_l$ a leaf score, and $\gamma,\lambda$ are regularization coefficients. At a boosting step $\hat y^{(t)}=\hat y^{(t-1)}+\eta f_t(x)$, where $\eta$ is the learning rate. Hypothetical current prediction 42°C, tree increment 3 and learning rate 0.1 give 42.3°C. This explains the library algorithm. TAPAS calls XGBoost and does not reimplement the tree objective.

Actual latest reports use 40 estimators, depth 4, learning rate 0.1, histogram split search, seed 42 and one training job. Tree models accommodate nonlinearities and interactions. Reported accuracy varies by location and validation split. Use chapter 17 rather than expecting either tree variant to win universally.

Trace: `models/tapas_train.py:make_model,evaluate,train`, `pipeline/ml_features.py`.
