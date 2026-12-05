import numpy as np
import pytest

from src.data import class_counts, class_weights, flatten_labels, synthetic_splits, to_model_input


def test_to_model_input_scales_and_adds_channel():
    x = to_model_input(np.full((2, 28, 28), 255, dtype=np.uint8))
    assert x.shape == (2, 28, 28, 1) and x.dtype == np.float32 and x.max() == 1.0


def test_flatten_labels_from_medmnist_shape():
    assert flatten_labels(np.array([[0], [1], [1]])).tolist() == [0, 1, 1]


def test_class_weights_favour_minority():
    y = np.array([1] * 75 + [0] * 25)
    w = class_weights(y)
    assert class_counts(y) == {0: 25, 1: 75}
    assert w[0] > w[1]
    assert w[0] == pytest.approx(2.0) and w[1] == pytest.approx(2 / 3)


def test_class_weights_need_both_classes():
    with pytest.raises(ValueError):
        class_weights(np.ones(10))


def test_synthetic_splits_shapes():
    d = synthetic_splits(28, 40, 12, 12)
    assert d["train"][0].shape == (40, 28, 28, 1) and d["test"][1].shape == (12,)