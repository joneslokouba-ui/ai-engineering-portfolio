"""Train, choose the threshold on validation, evaluate once on test.

    python train.py                 # real PneumoniaMNIST (downloads on first run)
    python train.py --synthetic     # pipeline smoke test on fake data (never reported)
"""
import argparse
import json
from pathlib import Path

import tensorflow as tf

from src.config import TrainConfig
from src.data import class_counts, class_weights, load_splits
from src.metrics import evaluate, threshold_for_sensitivity
from src.model import build_model, compile_model

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"


def main(argv=None) -> dict:
    cfg = TrainConfig()
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=cfg.epochs)
    ap.add_argument("--image-size", type=int, default=cfg.image_size, choices=[28, 64, 128, 224])
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args(argv)

    tf.keras.utils.set_random_seed(cfg.seed)
    data = load_splits(args.image_size, root=str(ROOT / "data"), synthetic=args.synthetic, seed=cfg.seed)
    (x_tr, y_tr), (x_va, y_va), (x_te, y_te) = data["train"], data["val"], data["test"]
    counts = {k: class_counts(v[1]) for k, v in data.items()}
    print("Class counts (0=normal, 1=pneumonia):", counts)

    model = compile_model(build_model(args.image_size, cfg.seed), cfg.learning_rate)
    model.fit(
        x_tr, y_tr, validation_data=(x_va, y_va), epochs=args.epochs, batch_size=cfg.batch_size,
        class_weight=class_weights(y_tr), verbose=2,
        callbacks=[tf.keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=4,
                                                    restore_best_weights=True)],
    )

    p_va = model.predict(x_va, verbose=0).ravel()
    p_te = model.predict(x_te, verbose=0).ravel()
    thr = threshold_for_sensitivity(y_va, p_va, cfg.target_sensitivity)   # chosen on VALIDATION only
    result = {
        "data_source": "SYNTHETIC (smoke test, not medical data)" if args.synthetic else "PneumoniaMNIST (MedMNIST v3)",
        "image_size": args.image_size,
        "class_counts": counts,
        "target_sensitivity": cfg.target_sensitivity,
        "validation_chosen_threshold": thr,
        "test_at_chosen_threshold": evaluate(y_te, p_te, thr),
        "test_at_0.5": evaluate(y_te, p_te, 0.5),
    }

    tag = "synthetic_smoke" if args.synthetic else "pneumonia_cnn"
    MODELS.mkdir(exist_ok=True)
    model.save(MODELS / f"{tag}.keras")
    (MODELS / f"{tag}_metrics.json").write_text(json.dumps(result, indent=2))

    t = result["test_at_chosen_threshold"]
    print(f"\n[{result['data_source']}]  threshold={thr:.3f} (chosen on validation)")
    print(f"TEST  sensitivity={t['sensitivity']:.3f}  specificity={t['specificity']:.3f}  "
          f"AUC={t['auc']:.3f}  tp/fn/fp/tn={t['tp']}/{t['fn']}/{t['fp']}/{t['tn']}")
    print(f"Saved models/{tag}.keras and models/{tag}_metrics.json")
    return result


if __name__ == "__main__":
    main()