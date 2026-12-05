"""Save a few test images (including the model's mistakes) so the deployed app needs no download.

    python export_samples.py              # -> samples/test_samples.npz  (commit this file)
    python export_samples.py --synthetic  # smoke test only
"""
import argparse
import json
from pathlib import Path

import keras
import numpy as np
import tensorflow as tf

from src.data import load_splits

ROOT = Path(__file__).resolve().parent
CATEGORIES = ("true_positive", "false_negative", "false_positive", "true_negative")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--per-group", type=int, default=3)
    args = ap.parse_args(argv)

    tag = "synthetic_smoke" if args.synthetic else "pneumonia_cnn"
    model = tf.keras.models.load_model(ROOT / "models" / f"{tag}.keras")
    meta = json.loads((ROOT / "models" / f"{tag}_metrics.json").read_text())
    thr, size = meta["validation_chosen_threshold"], meta["image_size"]

    x, y = load_splits(size, root=str(ROOT / "data"), synthetic=args.synthetic)["test"]
    probs_all = model.predict(x, verbose=0).ravel()
    pred = (probs_all >= thr).astype(int)
    masks = {"true_positive": (y == 1) & (pred == 1), "false_negative": (y == 1) & (pred == 0),
             "false_positive": (y == 0) & (pred == 1), "true_negative": (y == 0) & (pred == 0)}

    imgs, labels, cats, probs = [], [], [], []
    for name in CATEGORIES:
        for i in np.where(masks[name])[0][: args.per_group]:
            imgs.append((np.squeeze(x[i]) * 255).round().astype(np.uint8))
            labels.append(int(y[i]))
            cats.append(name)
            probs.append(float(probs_all[i]))

    out = ROOT / "samples" / ("test_samples_synthetic.npz" if args.synthetic else "test_samples.npz")
    out.parent.mkdir(exist_ok=True)
    np.savez_compressed(out, images=np.stack(imgs), labels=np.array(labels), categories=np.array(cats),
                        probs=np.array(probs), env=np.array(f"TensorFlow {tf.__version__}, Keras {keras.__version__}"))
    print(f"Saved {len(imgs)} samples to {out}")


if __name__ == "__main__":
    main()