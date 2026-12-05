import math

import numpy as np
import pytest

from src.metrics import confusion_counts, evaluate, threshold_for_sensitivity


def test_confusion_counts():
    c = confusion_counts([1, 1, 0, 0, 1], [1, 0, 0, 1, 1])
    assert c == {"tp": 2, "tn": 1, "fp": 1, "fn": 1}


def test_perfect_classifier():
    r = evaluate([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9])
    assert r["sensitivity"] == 1.0 and r["specificity"] == 1.0
    assert r["auc"] == 1.0 and r["accuracy"] == 1.0


def test_known_rates():
    y = [1, 1, 1, 1, 0, 0, 0, 0]
    p = [0.9, 0.8, 0.7, 0.2, 0.6, 0.3, 0.2, 0.1]
    r = evaluate(y, p, threshold=0.5)
    assert r["sensitivity"] == pytest.approx(0.75)   # 3 of 4 pneumonia caught
    assert r["specificity"] == pytest.approx(0.75)   # 3 of 4 normals cleared
    assert r["precision"] == pytest.approx(0.75)


def test_accuracy_can_flatter_imbalanced_data():
    y = [1] * 90 + [0] * 10
    p = [0.9] * 90 + [0.9] * 10  # predicts "pneumonia" for everyone
    r = evaluate(y, p)
    assert r["accuracy"] == pytest.approx(0.9)
    assert r["specificity"] == 0.0


def test_single_class_raises():
    with pytest.raises(ValueError):
        evaluate([1, 1, 1], [0.2, 0.5, 0.9])


def test_no_predicted_positives_gives_nan_precision():
    r = evaluate([1, 0, 1, 0], [0.1, 0.2, 0.3, 0.4], threshold=0.9)
    assert math.isnan(r["precision"]) and r["sensitivity"] == 0.0


def test_threshold_for_sensitivity_reaches_target():
    rng = np.random.default_rng(0)
    y = np.r_[np.ones(200), np.zeros(100)]
    p = np.r_[rng.beta(5, 2, 200), rng.beta(2, 5, 100)]
    thr = threshold_for_sensitivity(y, p, target=0.95)
    assert evaluate(y, p, threshold=thr)["sensitivity"] >= 0.95


def test_wilson_interval_known_value_and_bounds():
    from src.metrics import wilson_interval

    lo, hi = wilson_interval(50, 100)
    assert lo == pytest.approx(0.404, abs=0.002) and hi == pytest.approx(0.596, abs=0.002)
    lo, hi = wilson_interval(100, 100)
    assert 0.95 < lo < 1.0 and hi == pytest.approx(1.0)
    with pytest.raises(ValueError):
        wilson_interval(0, 0)