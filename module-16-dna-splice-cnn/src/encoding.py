"""One-hot encoding of DNA with IUPAC ambiguity codes (e.g. N = any base -> 0.25 each)."""
from __future__ import annotations

import numpy as np

BASES = "ACGT"
IUPAC = {
    "A": "A", "C": "C", "G": "G", "T": "T",
    "R": "AG", "Y": "CT", "S": "CG", "W": "AT", "K": "GT", "M": "AC",
    "B": "CGT", "D": "AGT", "H": "ACT", "V": "ACG", "N": "ACGT",
}


def encode_sequence(seq: str) -> np.ndarray:
    """(L,) string -> (L, 4) float32; an ambiguous base spreads weight evenly over its options."""
    out = np.zeros((len(seq), 4), dtype=np.float32)
    for i, ch in enumerate(seq.upper()):
        options = IUPAC.get(ch)
        if options is None:
            raise ValueError(f"Unknown nucleotide code '{ch}' at position {i}.")
        for b in options:
            out[i, BASES.index(b)] = 1.0 / len(options)
    return out


def encode_batch(seqs) -> np.ndarray:
    seqs = list(seqs)
    if len({len(s) for s in seqs}) > 1:
        raise ValueError("All sequences must have the same length.")
    return np.stack([encode_sequence(s) for s in seqs]).astype(np.float32)