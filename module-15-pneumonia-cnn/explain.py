"""Save a Grad-CAM example grid (true/false positives and negatives) from a trained model.

    python explain.py               # real model + real test split -> docs/gradcam_examples.png
    python explain.py --synthetic   # smoke test on the synthetic model (fake data)
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf

from src.data import load_splits
from src.gradcam import grad_cam, overlay

ROOT = Path(__file__).resolve().parent


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--per-group", type=int, default=2)
    args = ap.parse_args(argv)

    tag = "synthetic_smoke" if args.synthetic else "pneumonia_cnn"
    model = tf.keras.models.load_model(ROOT / "models" / f"{tag}.keras")
    meta = json.loads((ROOT / "models" / f"{tag}_metrics.json").read_text())
    thr = meta["validation_chosen_threshold"]
    size = meta["image_size"]

    x, y = load_splits(size, root=str(ROOT / "data"), synthetic=args.synthetic)["test"]
    p = model.predict(x, verbose=0).ravel()
    pred = (p >= thr).astype(int)
    groups = {
        "True positive": (y == 1) & (pred == 1), "False negative (missed)": (y == 1) & (pred == 0),
        "False positive": (y == 0) & (pred == 1), "True negative": (y == 0) & (pred == 0),
    }

    n = args.per_group
    fig, axes = plt.subplots(len(groups), 2 * n, figsize=(2.2 * 2 * n, 2.4 * len(groups)))
    for r, (name, mask) in enumerate(groups.items()):
        idx = np.where(mask)[0][:n]
        for c in range(n):
            a_img, a_cam = axes[r, 2 * c], axes[r, 2 * c + 1]
            for a in (a_img, a_cam):
                a.axis("off")
            if c < len(idx):
                i = idx[c]
                a_img.imshow(np.squeeze(x[i]), cmap="gray", vmin=0, vmax=1)
                a_cam.imshow(overlay(x[i], grad_cam(model, x[i])))
                a_img.set_title(f"p={p[i]:.2f}", fontsize=8)
        axes[r, 0].text(-0.1, 0.5, name, transform=axes[r, 0].transAxes, rotation=90,
                        va="center", ha="right", fontsize=8)
    fig.suptitle("Grad-CAM examples (learning project, not a diagnostic tool)", fontsize=9)
    out = ROOT / "docs" / f"gradcam_examples{'_synthetic' if args.synthetic else ''}.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print("Saved", out)


if __name__ == "__main__":
    main()