"""Two ways to order the review queue: a simple threshold and a trained model."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from .features import FEATURES

THRESHOLD_G = 0.50  # a common style of rule: anything braking harder than this gets watched


def threshold_flags(df: pd.DataFrame, threshold_g: float = THRESHOLD_G) -> np.ndarray:
    """Baseline: Review First if peak braking is at or above the threshold."""
    return (df["peak_g"].to_numpy() >= threshold_g).astype(int)


def train_model(train: pd.DataFrame, seed: int = 7) -> HistGradientBoostingClassifier:
    """Gradient-boosted trees on the sensor summary. Missing forward-sensor values
    (trucks without a forward camera or radar) are handled natively."""
    model = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.08, max_iter=250,
                                           l2_regularization=1.0, random_state=seed)
    model.fit(train[FEATURES], train["review_worthy"])
    return model


def model_scores(model: HistGradientBoostingClassifier, df: pd.DataFrame) -> np.ndarray:
    """Chance, from 0 to 1, that a reviewer watching the video would want it flagged."""
    return model.predict_proba(df[FEATURES])[:, 1]


def top_n_flags(scores: np.ndarray, n: int) -> np.ndarray:
    """Review First for the n highest scores, so the model gets the same workload as the threshold."""
    flags = np.zeros(len(scores), dtype=int)
    flags[np.argsort(-scores, kind="stable")[:n]] = 1
    return flags
