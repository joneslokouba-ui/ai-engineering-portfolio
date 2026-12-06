"""Streamlit app: splice-junction 1D-CNN vs logistic regression. Learning project, benchmark data only."""
# TensorFlow first: on some Windows setups, loading pandas/streamlit before it breaks the DLL load.
import tensorflow as tf  # isort: skip

import json
import re
from pathlib import Path

import keras
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from src.analysis import center_weights, ism
from src.config import CLASS_NAMES, SEQ_LEN
from src.encoding import IUPAC, encode_sequence
from src.metrics import wilson_interval

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "splice_cnn.keras"
META_PATH = ROOT / "models" / "splice_cnn_metrics.json"
LR_PATH = ROOT / "models" / "lr_position_weights.npz"
SAMPLES_PATH = ROOT / "samples" / "test_sequences.csv"
INFO_PATH = ROOT / "samples" / "export_info.json"
FULL = {"EI": "donor site (exon to intron)", "IE": "acceptor site (intron to exon)", "N": "neither"}
JUNCTION = SEQ_LEN // 2
POS_LABELS = [f"{p}" for p in list(range(-JUNCTION, 0)) + list(range(1, SEQ_LEN - JUNCTION + 1))]

st.set_page_config(page_title="DNA Splice-Junction CNN", layout="wide")
st.title("Module 16: DNA Splice-Junction 1D-CNN")
st.error("**Learning project on a public benchmark.** It classifies 60-nucleotide windows from one old dataset. "
         "It does not interpret real variants and must not be used for any clinical or research decision.")

needed = [MODEL_PATH, META_PATH, LR_PATH, SAMPLES_PATH]
if not all(p.exists() for p in needed):
    st.warning("Some files are missing: " + ", ".join(p.name for p in needed if not p.exists()) +
               ". Run `python train.py` then `python export_artifacts.py`, and commit models/ and samples/.")
    st.stop()


@st.cache_resource
def get_model():
    return tf.keras.models.load_model(MODEL_PATH)


def heatmap(values, title, ax, vmax=None, cmap="RdBu_r"):
    vmax = vmax or float(np.abs(values).max()) or 1.0
    im = ax.imshow(values.T, aspect="auto", cmap=cmap, vmin=-vmax, vmax=vmax)
    ax.set_yticks(range(4), list("ACGT"))
    ax.set_xticks(range(0, SEQ_LEN, 5), POS_LABELS[::5], fontsize=7)
    ax.axvline(JUNCTION - 0.5, color="black", lw=1, ls="--")
    ax.set_title(title, fontsize=9)
    return im


model = get_model()
meta = json.loads(META_PATH.read_text())
samples = pd.read_csv(SAMPLES_PATH)
weights = center_weights(np.load(LR_PATH)["weights"])
chosen = meta["chosen_arch"]

tab_cls, tab_learn, tab_perf, tab_about = st.tabs(
    ["Classify a sequence", "What the models learned", "Performance", "About and limits"])

with tab_cls:
    source = st.radio("Sequence source", ["Example from the test split", "Paste a sequence"], horizontal=True)
    seq, truth, stored = None, None, None
    if source == "Example from the test split":
        names = [f"Example {i + 1}: true {r.label}, {r.category}" for i, r in samples.iterrows()]
        pick = st.selectbox("Choose an example (includes the model's mistakes)", range(len(names)),
                            format_func=lambda i: names[i])
        row = samples.iloc[pick]
        seq, truth = row["seq"], row["label"]
        stored = np.array([row[f"prob_{c}"] for c in CLASS_NAMES])
    else:
        raw = st.text_area(f"Paste exactly {SEQ_LEN} nucleotides (A, C, G, T; IUPAC codes allowed)", height=80)
        cleaned = re.sub(r"\s+", "", raw).upper()
        if cleaned:
            if len(cleaned) != SEQ_LEN or any(c not in IUPAC for c in cleaned):
                st.warning(f"Need exactly {SEQ_LEN} valid nucleotide letters; got {len(cleaned)}.")
            else:
                seq = cleaned
                st.caption("The model only knows this benchmark's windows, centred on a candidate junction "
                           "between positions 30 and 31. Random or off-centre DNA gives meaningless output.")
    if seq:
        x = encode_sequence(seq)
        probs = model.predict(x[None], verbose=0)[0]
        k = int(probs.argmax())
        st.code(seq[:JUNCTION] + " | " + seq[JUNCTION:], language=None)
        c1, c2 = st.columns([1, 2])
        c1.metric("Model output", f"{CLASS_NAMES[k]}: {FULL[CLASS_NAMES[k]]}", f"{probs[k]:.3f} probability",
                  delta_color="off")
        c1.dataframe(pd.DataFrame({"class": CLASS_NAMES, "probability": probs.round(3)}), hide_index=True)
        if truth:
            c1.write(f"Actual label: **{truth}**")
        delta, _, _ = ism(model, x, k)
        fig, ax = plt.subplots(figsize=(8, 1.9))
        im = heatmap(delta, f"Change in P({CLASS_NAMES[k]}) if each base were swapped (dashed line = junction)", ax)
        fig.colorbar(im, ax=ax, fraction=0.02)
        c2.pyplot(fig)
        plt.close(fig)
        st.caption("In-silico mutagenesis: each cell shows how the probability would change if that position held "
                   "that base. Strong cells show where the model is sensitive. This is an explanation aid, "
                   "not proof of biological mechanism.")
        if stored is not None and np.abs(probs - stored).max() > 0.01:
            st.warning("Parity check: this environment gives different probabilities from those recorded at export. "
                       "Library versions may differ from the training machine.")

with tab_learn:
    st.subheader("Logistic-regression weights by position and base")
    st.write("Each panel shows what pushes the baseline model toward a class (red) or away from it (blue). "
             "Positions are counted from the junction (dashed line); weights are centred within each position.")
    fig, axes = plt.subplots(len(CLASS_NAMES), 1, figsize=(9, 5.2), sharex=True)
    vmax = float(np.abs(weights).max())
    for k, ax in enumerate(axes):
        im = heatmap(weights[k], f"{CLASS_NAMES[k]}: {FULL[CLASS_NAMES[k]]}", ax, vmax)
    fig.colorbar(im, ax=axes, fraction=0.02)
    st.pyplot(fig)
    plt.close(fig)
    st.markdown("**Textbook consensus for comparison:** at a donor site the first two intron bases are almost "
                "always GT (just after the junction), preceded by an exon end often ending in AG. At an "
                "acceptor site the intron ends in AG (just before the junction), preceded by a stretch rich in "
                "C and T (the polypyrimidine tract). Judge for yourself how closely the panels above follow these patterns.")

with tab_perf:
    st.subheader("Test split, scored once")
    t = meta["test"]
    cnn_key = next(k for k in t if k.startswith("cnn_"))
    val = meta.get("validation_macro_f1", {})
    rows = [("Majority class", None, t["majority_baseline"]), ("Logistic regression", val.get("logistic_regression"),
            t["logistic_regression"]), (f"1D-CNN ({chosen}, chosen on validation)", val.get(chosen), t[cnn_key])]
    st.dataframe(pd.DataFrame({"Model": [r[0] for r in rows],
                               "Validation macro-F1": [None if r[1] is None else round(r[1], 3) for r in rows],
                               "Test macro-F1": [round(r[2]["macro_f1"], 3) for r in rows],
                               "Test accuracy": [round(r[2]["accuracy"], 3) for r in rows]}), hide_index=True)
    cnn = t[cnn_key]
    cm = np.array(cnn["confusion_matrix"])
    st.write("CNN per-class recall (95% Wilson interval):")
    st.dataframe(pd.DataFrame([{"class": c, "recall": round(v["recall"], 3),
                                "95% interval": f"{v['recall_ci95'][0]:.3f} to {v['recall_ci95'][1]:.3f}",
                                "n": v["support"]} for c, v in cnn["per_class"].items()]), hide_index=True)
    st.write("Confusion matrix (rows = actual, columns = predicted)")
    st.dataframe(pd.DataFrame(cm, index=[f"actual {c}" for c in CLASS_NAMES],
                              columns=[f"predicted {c}" for c in CLASS_NAMES]))
    st.caption(f"{meta['sequences_raw']} raw sequences, {meta['sequences_after_dedup']} after removing duplicates. "
               "The first CNN design (global max pool) scored 0.833 test macro-F1 and lost to logistic regression; "
               "the position-aware design fixed that. The gap to logistic regression is small and untested for "
               "significance. Details in docs/MODEL_CARD.md.")

with tab_about:
    info = json.loads(INFO_PATH.read_text()) if INFO_PATH.exists() else {}
    st.markdown(
        "- Public UCI splice-junction benchmark: 60-nucleotide windows labelled donor (EI), acceptor (IE) or neither (N).\n"
        "- Random train/test split; related sequences may sit on both sides, so scores may overstate performance on new genes.\n"
        "- One seed, one split. The test split was seen once before the position-aware design (ADR-003).\n"
        "- Explanations (weights, mutagenesis) show what influenced predictions, not biological mechanism.\n"
        f"- Runtime now: TensorFlow {tf.__version__}, Keras {keras.__version__}."
        + (f" Exported with: {info['env']}." if info.get("env") else "") + "\n"
        "- Full details: `docs/MODEL_CARD.md` and the three ADRs in the repository."
    )