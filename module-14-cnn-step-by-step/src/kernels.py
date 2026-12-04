"""Named 3x3 convolution kernels. Each is a plain NumPy array, easy to inspect and test."""
import numpy as np

KERNELS: dict[str, np.ndarray] = {
    "Edge detection (Laplacian)": np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]], dtype=np.float32),
    "Sharpen": np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32),
    "Box blur": np.full((3, 3), 1 / 9, dtype=np.float32),
    "Sobel X (vertical edges)": np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32),
    "Sobel Y (horizontal edges)": np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float32),
    "Emboss": np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]], dtype=np.float32),
    "Identity": np.array([[0, 0, 0], [0, 1, 0], [0, 0, 0]], dtype=np.float32),
}

DEFAULT_KERNEL = "Edge detection (Laplacian)"


def get_kernel(name: str) -> np.ndarray:
    if name not in KERNELS:
        raise KeyError(f"Unknown kernel '{name}'. Available: {list(KERNELS)}")
    return KERNELS[name]