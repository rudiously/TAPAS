"""Compatibility entry point for the leakage-safe TAPAS trainer.

Use --mode synthetic_demo to train a new isolated demo artifact.
The historical model artifacts remain available to existing C1 callers.
"""

from models.tapas_train import main
from pipeline.ml_features import DEMO_FEATURES

TARGET = "lst_mean"
FEATURE_COLS = list(DEMO_FEATURES)

if __name__ == "__main__":
    main()
