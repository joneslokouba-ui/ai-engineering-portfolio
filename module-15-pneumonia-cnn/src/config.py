"""Single source of truth for dataset and training settings."""
from dataclasses import dataclass

DATASET_FLAG = "pneumoniamnist"
CLASS_NAMES = ("normal", "pneumonia")  # label 0 = normal, label 1 = pneumonia (positive class)
POSITIVE_LABEL = 1


@dataclass(frozen=True)
class TrainConfig:
    image_size: int = 28          # MedMNIST default; larger sizes (64/128/224) are available
    batch_size: int = 64
    epochs: int = 15
    learning_rate: float = 1e-3
    seed: int = 42
    target_sensitivity: float = 0.95  # clinical-style operating point (see ADR-001)