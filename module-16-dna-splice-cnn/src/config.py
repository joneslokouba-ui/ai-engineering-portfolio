"""Settings shared by data, model and training code."""
from dataclasses import dataclass

CLASS_NAMES = ("EI", "IE", "N")   # EI = donor (exon->intron), IE = acceptor (intron->exon), N = neither
SEQ_LEN = 60                      # nucleotides per example; the junction sits between positions 30 and 31
DATA_URL = ("https://archive.ics.uci.edu/ml/machine-learning-databases/"
            "molecular-biology/splice-junction-gene-sequences/splice.data")


@dataclass(frozen=True)
class TrainConfig:
    batch_size: int = 64
    epochs: int = 40
    learning_rate: float = 1e-3
    seed: int = 42
    val_fraction: float = 0.15
    test_fraction: float = 0.15