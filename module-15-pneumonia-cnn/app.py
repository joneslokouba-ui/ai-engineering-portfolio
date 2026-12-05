"""Streamlit app: PneumoniaMNIST CNN with Grad-CAM. Learning project, not a diagnostic tool."""
# TensorFlow must be imported first: on some Windows setups, loading pandas/pyarrow/streamlit
# before it causes "DLL load failed while importing _pywrap_tensorflow_internal".
import tensorflow as tf  # isort: skip

import json
from pathlib import Path

import numpy as np
import pandas as pd
import keras
import streamlit as st

from src.gradcam import grad_cam, overlay
from src.inference import decide, predict_one, prepare_upload, within_tolerance
from src.metrics import wilson_interval

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "pneumonia_cnn.keras"
META_PATH = ROOT / "models" / "pneumonia_cnn_metrics.json"
SAMPLES_PATH = ROOT / "samples" / "test_samples.npz"
PRETTY = {"true_positive": "pneumonia, correctly flagged", "false_negative": "pneumonia, MISSED by the model",
          "false_positive": "normal, falsely flagged", "true_negative": "normal, correctly cleared"}

st.set_page_config(page_title="PneumoniaMNIST CNN", layout="wide")
st.title("Module 15: PneumoniaMNIST CNN with Grad-CAM")
st.error("**Learning project, not a diagnostic tool.** Trained on small 28x28 public paediatric X-rays. "
         "Never use it for any clinical decision, and do not upload real patient images.")

if not (MODEL_PATH.exists() and META_PATH.exists()):
    st.warning("Trained model files are missing. Run `python train.py` and commit `models/`.")
    st.stop()


@st.cache_resource
def get_model():
    return tf.keras.models.load_model(MODEL_PATH)


model = get_model()
meta = json.loads(META_PATH.read_text())
thr, size = meta["validation_chosen_threshold"], meta["image_size"]

tab_predict, tab_perf, tab_about = st.tabs(["Predict", "Performance", "About and limits"])

with tab_predict:
    source = st.radio("Image source", ["Test-set examples", "Upload an image"], horizontal=True)
    image, truth, stored_p = None, None, None
    if source == "Test-set examples":
        if not SAMPLES_PATH.exists():
            st.info("No sample file yet. Run `python export_samples.py` and commit `samples/test_samples.npz`.")
        else:
            s = np.load(SAMPLES_PATH)
            names = [f"Example {i + 1}: {PRETTY[c]}" for i, c in enumerate(s["categories"])]
            pick = st.selectbox("Choose an example (includes the model's mistakes)", range(len(names)),
                                format_func=lambda i: names[i])
            image = (s["images"][pick].astype(np.float32) / 255.0)[..., None]
            truth = "pneumonia" if int(s["labels"][pick]) == 1 else "normal"
            stored_p = float(s["probs"][pick]) if "probs" in s.files else None
    else:
        st.caption("Processed in memory only and not saved. A photo that is not a chest X-ray gives a meaningless result.")
        up = st.file_uploader("JPEG or PNG", type=["jpg", "jpeg", "png"])
        if up is not None:
            image = prepare_upload(up.getvalue(), size)

    if image is not None:
        p = predict_one(model, image)
        heat = grad_cam(model, image)
        c1, c2, c3 = st.columns(3)
        c1.image(np.clip(np.squeeze(image), 0, 1), caption=f"Input ({size}x{size})", width=224, clamp=True)
        c2.image(overlay(image, heat), caption="Grad-CAM overlay", width=224, clamp=True)
        c3.metric("P(pneumonia)", f"{p:.3f}")
        c3.write(f"Threshold: **{thr:.3f}** (chosen on validation data)")
        (c3.warning if p >= thr else c3.success)(f"Model output: {decide(p, thr)}")
        if truth:
            c3.write(f"Actual label: **{truth}**")
        if stored_p is not None and not within_tolerance(p, stored_p):
            st.warning(f"Parity check: this environment gives {p:.3f}, but {stored_p:.3f} was recorded when the "
                       "samples were exported. The runtime (library versions) may differ from the training machine.")
        st.caption("The heatmap is scaled to each image, so a diffuse glow does not mean disease. "
                   "It shows what influenced the score, not that the model found a lesion.")

with tab_perf:
    t = meta["test_at_chosen_threshold"]
    st.subheader("Test split, threshold fixed from validation data")
    a, b, c, d = st.columns(4)
    for col, label, num, den in [(a, "Sensitivity", t["tp"], t["tp"] + t["fn"]),
                                 (b, "Specificity", t["tn"], t["tn"] + t["fp"]),
                                 (c, "Precision", t["tp"], t["tp"] + t["fp"])]:
        lo, hi = wilson_interval(num, den)
        col.metric(label, f"{num / den:.3f}", help=f"95% interval {lo:.3f} to {hi:.3f}")
        col.caption(f"95% interval {lo:.3f} to {hi:.3f}")
    d.metric("AUC", f"{t['auc']:.3f}")
    st.write("Confusion matrix (rows = actual, columns = model output)")
    st.dataframe(pd.DataFrame([[t["tn"], t["fp"]], [t["fn"], t["tp"]]],
                              index=["actual normal", "actual pneumonia"], columns=["flagged normal", "flagged pneumonia"]))
    st.write("Class counts (normal / pneumonia):",
             {k: f"{v['0']} / {v['1']}" if '0' in v else f"{v[0]} / {v[1]}" for k, v in meta["class_counts"].items()})
    st.caption(f"Data: {meta['data_source']}. Single training run. The operating point favours sensitivity, "
               "so many normal images are flagged. Details in docs/MODEL_CARD.md.")

with tab_about:
    st.markdown(
        "- Public, de-identified paediatric chest X-rays (MedMNIST v3), reduced to 28x28 pixels.\n"
        "- One training run, no external validation; behaviour on other hospitals or age groups is unknown.\n"
        "- Prevalence of pneumonia differs between the training and test splits, so precision would change elsewhere.\n"
        "- Grad-CAM is an explanation aid, not evidence of a located lesion. At 28x28 the last convolution "
        "layer is only 7x7, so heatmaps are coarse and tend to sit in the central chest.\n"
        f"- Runtime: TensorFlow {tf.__version__}, Keras {keras.__version__}.\n"
        "- Full details: `docs/MODEL_CARD.md` and `docs/ADR-001-metrics-over-accuracy.md` in the repository."
    )