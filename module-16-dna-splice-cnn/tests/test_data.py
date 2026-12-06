import pandas as pd
import pytest

from src.config import SEQ_LEN, TrainConfig
from src.data import (class_counts, deduplicate, parse_splice_lines, split_dataset,
                      synthetic_dataframe, validate)


def test_parse_uci_style_lines():
    lines = ["EI,ATRINS-DONOR-521,                   " + "A" * 60, "", "N,HUMALPHA-NEG-1,   " + "C" * 60]
    df = parse_splice_lines(lines)
    assert list(df["label"]) == ["EI", "N"] and df["seq"].str.len().eq(60).all()


def test_parse_rejects_malformed_line():
    with pytest.raises(ValueError):
        parse_splice_lines(["EI,only-two-fields"])


def test_deduplicate_drops_repeats_and_conflicts():
    df = pd.DataFrame({"label": ["EI", "EI", "IE", "N", "IE"], "name": list("abcde"),
                       "seq": ["AAA", "AAA", "CCC", "CCC", "GGG"]})
    out = deduplicate(df)
    assert sorted(out["seq"]) == ["AAA", "GGG"]   # AAA kept once; CCC dropped (EI vs N conflict)


def test_deduplicate_keeps_one_copy_of_consistent_duplicates():
    df = pd.DataFrame({"label": ["EI", "EI", "N"], "name": list("abc"), "seq": ["AAA", "AAA", "TTT"]})
    assert sorted(deduplicate(df)["seq"]) == ["AAA", "TTT"]


def test_validate_catches_bad_label_and_length():
    good = synthetic_dataframe(30)
    validate(good)
    with pytest.raises(ValueError):
        validate(good.assign(label="XX"))
    with pytest.raises(ValueError):
        validate(good.assign(seq=good["seq"].str[:-1]))


def test_split_is_stratified_and_disjoint():
    df = synthetic_dataframe(600)
    d = split_dataset(df, TrainConfig())
    n = sum(len(v[1]) for v in d.values())
    assert n == len(df) and d["train"][0].shape[1:] == (SEQ_LEN, 4)
    assert len(d["test"][1]) == pytest.approx(0.15 * n, abs=3)
    tr, te = class_counts(d["train"][1]), class_counts(d["test"][1])
    assert abs(tr["N"] / sum(tr.values()) - te["N"] / sum(te.values())) < 0.05