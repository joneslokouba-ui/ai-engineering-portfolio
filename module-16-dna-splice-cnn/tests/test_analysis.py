import numpy as np

from src.analysis import center_weights, ism, lr_position_weights
from src.config import CLASS_NAMES, SEQ_LEN, TrainConfig
from src.data import split_dataset, synthetic_dataframe
from src.model import build_model, compile_model


def _trained_synthetic_model():
    d = split_dataset(synthetic_dataframe(900), TrainConfig())
    m = compile_model(build_model(arch="positional"), 1e-3)
    m.fit(*d["train"], epochs=15, batch_size=64, verbose=0)
    return m, d


def test_lr_weights_shape_and_centering():
    d = split_dataset(synthetic_dataframe(300), TrainConfig())
    w = lr_position_weights(*d["train"])
    assert w.shape == (len(CLASS_NAMES), SEQ_LEN, 4)
    np.testing.assert_allclose(center_weights(w).sum(axis=-1), 0.0, atol=1e-6)


def test_lr_weights_find_planted_donor_motif():
    d = split_dataset(synthetic_dataframe(900), TrainConfig())
    w = center_weights(lr_position_weights(*d["train"]))
    ei = CLASS_NAMES.index("EI")
    assert w[ei, 30].argmax() == "ACGT".index("G") and w[ei, 31].argmax() == "ACGT".index("T")


def test_ism_shape_zero_on_current_base_and_localises_motif():
    m, d = _trained_synthetic_model()
    x_te, y_te = d["test"]
    i = int(np.where(y_te == CLASS_NAMES.index("EI"))[0][0])
    delta, base_p, k = ism(m, x_te[i], CLASS_NAMES.index("EI"))
    assert delta.shape == (SEQ_LEN, 4) and 0.0 <= base_p <= 1.0
    current = x_te[i].argmax(axis=1)
    np.testing.assert_allclose(delta[np.arange(SEQ_LEN), current], 0.0, atol=1e-5)
    assert np.abs(delta[30:36]).max() > 3 * np.abs(delta[:10]).max()   # planted GTAAGT stands out