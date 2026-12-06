import numpy as np
import pytest

from src.config import CLASS_NAMES, SEQ_LEN, TrainConfig
from src.data import split_dataset, synthetic_dataframe
from src.metrics import evaluate_multiclass, wilson_interval
from src.model import ARCHITECTURES, MOTIF_LAYER, build_model, compile_model


@pytest.mark.parametrize("arch", ARCHITECTURES)
def test_output_is_probability_distribution(arch):
    m = build_model(arch=arch)
    out = m.predict(np.zeros((3, SEQ_LEN, 4), dtype="float32"), verbose=0)
    assert out.shape == (3, len(CLASS_NAMES))
    np.testing.assert_allclose(out.sum(axis=1), 1.0, atol=1e-5)


def test_motif_layer_has_expected_filters():
    assert build_model(arch="pooled").get_layer(MOTIF_LAYER).kernel.shape == (9, 4, 64)
    assert build_model(arch="positional").get_layer(MOTIF_LAYER).kernel.shape == (9, 4, 32)


def test_unknown_architecture_rejected():
    with pytest.raises(ValueError):
        build_model(arch="nope")


@pytest.mark.parametrize("arch", ARCHITECTURES)
def test_learns_planted_motifs_on_synthetic_data(arch):
    d = split_dataset(synthetic_dataframe(900), TrainConfig())
    m = compile_model(build_model(arch=arch), 1e-3)
    m.fit(*d["train"], epochs=12, batch_size=64, verbose=0)
    r = evaluate_multiclass(d["test"][1], m.predict(d["test"][0], verbose=0).argmax(1), CLASS_NAMES)
    assert r["macro_f1"] > 0.7        # chance is about 0.33


def test_perfect_predictions_give_macro_f1_one():
    y = np.array([0, 1, 2, 2, 1, 0])
    r = evaluate_multiclass(y, y, CLASS_NAMES)
    assert r["macro_f1"] == 1.0 and r["accuracy"] == 1.0
    assert r["confusion_matrix"] == [[2, 0, 0], [0, 2, 0], [0, 0, 2]]


def test_wilson_interval_bounds():
    lo, hi = wilson_interval(50, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60