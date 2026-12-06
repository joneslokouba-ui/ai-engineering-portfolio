"""Train the splice-junction 1D-CNN, compare with simple baselines, evaluate once on test.

    python train.py                  # downloads the UCI dataset to data/splice.data on first run
    python train.py --synthetic      # pipeline smoke test on fake DNA (never reported)
    python train.py --data-file PATH # use a manually downloaded splice.data
"""
import argparse
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.linear_model import LogisticRegression

from src.config import CLASS_NAMES, TrainConfig
from src.data import class_counts, deduplicate, load_raw, split_dataset, synthetic_dataframe, validate
from src.metrics import evaluate_multiclass
from src.model import ARCHITECTURES, build_model, compile_model

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"


def main(argv=None) -> dict:
    cfg = TrainConfig()
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=cfg.epochs)
    ap.add_argument("--archs", nargs="+", default=list(ARCHITECTURES), choices=ARCHITECTURES)
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--data-file", default=str(ROOT / "data" / "splice.data"))
    args = ap.parse_args(argv)

    tf.keras.utils.set_random_seed(cfg.seed)
    raw = synthetic_dataframe(seed=cfg.seed) if args.synthetic else load_raw(args.data_file)
    df = deduplicate(raw)
    validate(df)
    print(f"Sequences: {len(raw)} raw -> {len(df)} after removing duplicate/conflicting sequences")
    data = split_dataset(df, cfg)
    (x_tr, y_tr), (x_va, y_va), (x_te, y_te) = data["train"], data["val"], data["test"]
    counts = {k: class_counts(v[1]) for k, v in data.items()}
    print("Class counts:", counts)

    # baselines: majority class and logistic regression on the flattened one-hot sequence
    majority = np.full_like(y_te, np.bincount(y_tr).argmax())
    base_major = evaluate_multiclass(y_te, majority, CLASS_NAMES)
    lr = LogisticRegression(max_iter=3000).fit(x_tr.reshape(len(x_tr), -1), y_tr)
    base_lr = evaluate_multiclass(y_te, lr.predict(x_te.reshape(len(x_te), -1)), CLASS_NAMES)

    weights = len(y_tr) / (len(CLASS_NAMES) * np.bincount(y_tr))
    base_lr_val = evaluate_multiclass(y_va, lr.predict(x_va.reshape(len(x_va), -1)), CLASS_NAMES)
    trained = {}
    for arch in args.archs:                       # architectures are compared on VALIDATION only
        tf.keras.utils.set_random_seed(cfg.seed)
        model = compile_model(build_model(seed=cfg.seed, arch=arch), cfg.learning_rate)
        model.fit(x_tr, y_tr, validation_data=(x_va, y_va), epochs=args.epochs, batch_size=cfg.batch_size,
                  class_weight={i: float(w) for i, w in enumerate(weights)}, verbose=2,
                  callbacks=[tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=6,
                                                              restore_best_weights=True)])
        val = evaluate_multiclass(y_va, model.predict(x_va, verbose=0).argmax(axis=1), CLASS_NAMES)
        trained[arch] = (model, val)
        print(f"[{arch}] validation macro-F1 = {val['macro_f1']:.3f}")
    print(f"[logistic_regression] validation macro-F1 = {base_lr_val['macro_f1']:.3f}")
    chosen = max(trained, key=lambda a: trained[a][1]["macro_f1"])
    model = trained[chosen][0]
    cnn = evaluate_multiclass(y_te, model.predict(x_te, verbose=0).argmax(axis=1), CLASS_NAMES)  # test scored once

    result = {
        "data_source": "SYNTHETIC (smoke test, not biological data)" if args.synthetic
        else "UCI Molecular Biology: Splice-junction Gene Sequences",
        "sequences_raw": len(raw), "sequences_after_dedup": len(df), "class_counts": counts,
        "class_names": list(CLASS_NAMES), "chosen_arch": chosen,
        "validation_macro_f1": {**{a: v[1]["macro_f1"] for a, v in trained.items()},
                                "logistic_regression": base_lr_val["macro_f1"]},
        "test": {"majority_baseline": base_major, "logistic_regression": base_lr, f"cnn_{chosen}": cnn},
    }
    tag = "synthetic_smoke" if args.synthetic else "splice_cnn"
    MODELS.mkdir(exist_ok=True)
    model.save(MODELS / f"{tag}.keras")
    (MODELS / f"{tag}_metrics.json").write_text(json.dumps(result, indent=2))

    print(f"\n[{result['data_source']}] chosen on validation: {chosen}. TEST macro-F1 (accuracy)")
    for name, r in result["test"].items():
        print(f"  {name:<20} {r['macro_f1']:.3f} ({r['accuracy']:.3f})")
    print("CNN per-class recall:", {k: round(v["recall"], 3) for k, v in cnn["per_class"].items()})
    print(f"Saved models/{tag}.keras and models/{tag}_metrics.json")
    return result


if __name__ == "__main__":
    main()