"""Create the small files the deployed app needs (the dataset itself is not committed).

    python export_artifacts.py              # needs models/splice_cnn.keras from train.py and data/splice.data
    python export_artifacts.py --synthetic  # smoke test only

Writes: models/lr_position_weights.npz, samples/test_sequences.csv, samples/export_info.json
"""
import argparse
import json
from pathlib import Path

import keras
import numpy as np
import pandas as pd
import tensorflow as tf

from src.analysis import lr_position_weights
from src.config import CLASS_NAMES, TrainConfig
from src.data import deduplicate, load_raw, split_dataset, split_indices, synthetic_dataframe
from src.encoding import encode_batch

ROOT = Path(__file__).resolve().parent


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--per-class", type=int, default=2)
    ap.add_argument("--data-file", default=str(ROOT / "data" / "splice.data"))
    args = ap.parse_args(argv)

    cfg = TrainConfig()
    tag = "synthetic_smoke" if args.synthetic else "splice_cnn"
    suffix = "_synthetic" if args.synthetic else ""
    model = tf.keras.models.load_model(ROOT / "models" / f"{tag}.keras")

    df = deduplicate(synthetic_dataframe(seed=cfg.seed) if args.synthetic else load_raw(args.data_file))
    data = split_dataset(df, cfg)
    weights = lr_position_weights(*data["train"])

    test_df = df.iloc[split_indices(df, cfg)["test"]].reset_index(drop=True)
    x_te, y_te = data["test"]
    probs = model.predict(x_te, verbose=0)
    pred = probs.argmax(axis=1)

    picks = []
    for k in range(len(CLASS_NAMES)):                       # a few correct examples per class
        picks += [int(i) for i in np.where((y_te == k) & (pred == k))[0][: args.per_class]]
    wrong = [int(i) for i in np.where(pred != y_te)[0][:2]]  # and some of the model's mistakes
    rows = []
    for i in picks + wrong:
        rows.append({"seq": test_df.loc[i, "seq"], "label": CLASS_NAMES[y_te[i]], "predicted": CLASS_NAMES[pred[i]],
                     "category": "correct" if i in picks else "mistake",
                     **{f"prob_{c}": float(probs[i, j]) for j, c in enumerate(CLASS_NAMES)}})
    (ROOT / "samples").mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(ROOT / "samples" / f"test_sequences{suffix}.csv", index=False)
    np.savez_compressed(ROOT / "models" / f"lr_position_weights{suffix}.npz", weights=weights,
                        class_names=np.array(CLASS_NAMES))
    (ROOT / "samples" / f"export_info{suffix}.json").write_text(json.dumps(
        {"env": f"TensorFlow {tf.__version__}, Keras {keras.__version__}", "n_samples": len(rows)}))
    # sanity: the encoded sequences must reproduce the stored probabilities
    check = model.predict(encode_batch([r["seq"] for r in rows]), verbose=0)
    assert np.allclose(check.max(axis=1), [max(r[f"prob_{c}"] for c in CLASS_NAMES) for r in rows], atol=1e-4)
    print(f"Saved {len(rows)} example sequences ({len(wrong)} mistakes) and LR position weights.")


if __name__ == "__main__":
    main()