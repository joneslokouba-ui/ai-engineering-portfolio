"""CLI version of the walkthrough: python run_pipeline.py [image_path]. Close each plot to advance."""
import sys

import matplotlib.pyplot as plt

from src.image_io import load_image, synthetic_image
from src.kernels import DEFAULT_KERNEL
from src.pipeline import run_pipeline
from src.viz import to_display

plt.rc("image", cmap="gray")
plt.rc("figure", autolayout=True)


def main() -> None:
    image = load_image(sys.argv[1]) if len(sys.argv) > 1 else synthetic_image()
    for stage in run_pipeline(image, DEFAULT_KERNEL):
        print(f"{stage.name:<12} shape: {stage.shape}")
        if len(stage.shape) == 4:
            plt.figure(figsize=(5, 5))
            plt.imshow(to_display(stage.as_image()))
            plt.title(stage.name)
            plt.axis("off")
            plt.show()
        elif stage.name == "Flatten":
            print("First 20 flattened values:", stage.tensor.numpy()[0][:20])


if __name__ == "__main__":
    main()