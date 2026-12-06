"""Loading, cleaning and splitting the UCI splice-junction dataset (public, 60-nt DNA windows).

Pure helpers (parse, deduplicate, split) need no network. `synthetic_dataframe` makes a stand-in
dataset for smoke tests only; it is NOT biological data and must never be reported.
"""
from __future__ import annotations

import os
import urllib.request

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import CLASS_NAMES, DATA_URL, SEQ_LEN, TrainConfig
from src.encoding import encode_batch


def parse_splice_lines(lines) -> pd.DataFrame:
    """Lines look like: 'EI,ATRINS-DONOR-521,   CCAGCTGC...' -> DataFrame[label, name, seq]."""
    rows = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3:
            raise ValueError(f"Unexpected line format: {line[:60]!r}")
        rows.append((parts[0].upper(), parts[1], parts[2].upper()))
    return pd.DataFrame(rows, columns=["label", "name", "seq"])


def download_splice(path: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    urllib.request.urlretrieve(DATA_URL, path)
    return path


def load_raw(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        try:
            download_splice(path)
        except Exception as exc:  # network blocked, URL moved, etc.
            raise RuntimeError(
                f"Could not download the dataset ({exc}). Download 'splice.data' manually from\n  {DATA_URL}\n"
                f"and save it as {path}, then run again."
            ) from exc
    with open(path, encoding="utf-8") as fh:
        return parse_splice_lines(fh)


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Drop repeated sequences; drop ALL copies if the same sequence carries conflicting labels."""
    labels_per_seq = df.groupby("seq")["label"].nunique()
    conflicting = set(labels_per_seq[labels_per_seq > 1].index)
    out = df[~df["seq"].isin(conflicting)].drop_duplicates(subset="seq", keep="first")
    return out.reset_index(drop=True)


def validate(df: pd.DataFrame) -> None:
    bad = set(df["label"]) - set(CLASS_NAMES)
    if bad:
        raise ValueError(f"Unexpected labels: {bad}")
    lengths = df["seq"].str.len().unique()
    if len(lengths) != 1 or lengths[0] != SEQ_LEN:
        raise ValueError(f"Expected every sequence to have length {SEQ_LEN}, found {sorted(lengths)}.")


def split_indices(df: pd.DataFrame, cfg: TrainConfig = TrainConfig()):
    """Stratified train/val/test row indices (same seed -> same split every time)."""
    y = df["label"].map({c: i for i, c in enumerate(CLASS_NAMES)}).to_numpy()
    idx = np.arange(len(df))
    train_idx, rest_idx = train_test_split(
        idx, test_size=cfg.val_fraction + cfg.test_fraction, stratify=y, random_state=cfg.seed)
    val_idx, test_idx = train_test_split(
        rest_idx, test_size=cfg.test_fraction / (cfg.val_fraction + cfg.test_fraction),
        stratify=y[rest_idx], random_state=cfg.seed)
    return {"train": train_idx, "val": val_idx, "test": test_idx}


def split_dataset(df: pd.DataFrame, cfg: TrainConfig = TrainConfig()):
    """Stratified train/val/test split. Returns {'train'|'val'|'test': (x, y)} with x (N, L, 4)."""
    y = df["label"].map({c: i for i, c in enumerate(CLASS_NAMES)}).to_numpy()
    seqs = df["seq"].to_numpy()
    return {name: (encode_batch(seqs[i]), y[i].astype(np.int32))
            for name, i in split_indices(df, cfg).items()}


def class_counts(y) -> dict[str, int]:
    y = np.asarray(y)
    return {c: int((y == i).sum()) for i, c in enumerate(CLASS_NAMES)}


def synthetic_dataframe(n: int = 900, seed: int = 0) -> pd.DataFrame:
    """Fake DNA with planted donor/acceptor-like motifs. Pipeline smoke test only."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        seq = list(rng.choice(list("ACGT"), SEQ_LEN))
        label = rng.choice(CLASS_NAMES, p=[0.25, 0.25, 0.5])
        if label == "EI":
            seq[30:36] = list("GTAAGT")
        elif label == "IE":
            seq[16:28] = list("TTTCTTTTCTTT")
            seq[28:30] = list("AG")
        rows.append((label, f"SYN-{i}", "".join(seq)))
    return pd.DataFrame(rows, columns=["label", "name", "seq"])