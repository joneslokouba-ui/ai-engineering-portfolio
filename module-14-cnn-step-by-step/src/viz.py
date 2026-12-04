"""Display helpers shared by the CLI script and the Streamlit app."""
import numpy as np


def to_display(arr: np.ndarray) -> np.ndarray:
    """Min-max scale any 2-D array to 0-1 so negative convolution outputs are visible."""
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-12:
        return np.zeros_like(arr, dtype=np.float32)
    return ((arr - lo) / (hi - lo)).astype(np.float32)