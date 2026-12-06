import numpy as np
import pytest

from src.encoding import encode_batch, encode_sequence


def test_unambiguous_bases_are_one_hot():
    x = encode_sequence("ACGT")
    assert x.shape == (4, 4)
    np.testing.assert_array_equal(x, np.eye(4, dtype=np.float32))


def test_ambiguity_codes_split_weight_and_rows_sum_to_one():
    x = encode_sequence("NRD")
    np.testing.assert_allclose(x[0], [0.25] * 4)
    np.testing.assert_allclose(x[1], [0.5, 0, 0.5, 0])        # R = A or G
    np.testing.assert_allclose(x[2], [1 / 3, 0, 1 / 3, 1 / 3])  # D = A, G or T
    np.testing.assert_allclose(x.sum(axis=1), 1.0)


def test_lowercase_accepted_and_unknown_rejected():
    np.testing.assert_array_equal(encode_sequence("acgt"), encode_sequence("ACGT"))
    with pytest.raises(ValueError):
        encode_sequence("ACXT")


def test_batch_shape_and_length_check():
    assert encode_batch(["ACGT", "TTTT"]).shape == (2, 4, 4)
    with pytest.raises(ValueError):
        encode_batch(["ACGT", "AC"])