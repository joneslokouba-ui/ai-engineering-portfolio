# Module 16: DNA Splice-Junction 1D-CNN

A 1D convolutional network that reads a 60-nucleotide DNA window and classifies it as a splice **donor** (EI), **acceptor** (IE) or **neither** (N). It is the sequence-level counterpart to the image CNNs in Modules 14-15, and a conceptual companion to Module 11 (Helix), since splicing errors underlie many genetic disorders.

> **Learning project.** Public benchmark data. It does not predict or diagnose any genetic disorder.

**Live demo:** https://ai-engineering-portfolioketurah.streamlit.app/

## Pipeline
```mermaid
flowchart LR
    A[60-nt DNA window] --> B[One-hot encode A C G T]
    B --> C[Conv1D 64 filters, width 9]
    C --> D[MaxPool, Conv1D 64, GlobalMaxPool]
    D --> E[Dense 32]
    E --> F[Softmax: EI / IE / N]
```

## Status
| Step | State |
|---|---|
| Scaffold, ADRs, model card draft | done |
| Encoding, data loading, dedup, split (tested) | done |
| 1D-CNN, baselines, `train.py` | done |
| First real run (`pooled`): CNN 0.833 macro-F1 vs logistic regression 0.943 | done (see MODEL_CARD.md) |
| Position-aware architecture, chosen on validation: test macro-F1 0.960 vs 0.943 for logistic regression | done (see MODEL_CARD.md) |
| Explanation tools (LR position weights, in-silico mutagenesis), `export_artifacts.py`, `app.py` | done (local test) |
| Run `export_artifacts.py`, inspect plots, deploy to Streamlit Cloud | done |

## Structure
```
module-16-dna-splice-cnn/
├── README.md
├── requirements.txt
├── requirements-train.txt
├── conftest.py
├── .gitignore
├── train.py
├── export_artifacts.py
├── app.py
├── docs/
│   ├── ADR-001-dataset-and-framing.md
│   ├── ADR-002-evaluation-and-baselines.md
│   ├── ADR-003-position-aware-architecture.md
│   ├── ADR-004-explanation-methods.md
│   └── MODEL_CARD.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── encoding.py
│   ├── data.py
│   ├── model.py
│   ├── metrics.py
│   └── analysis.py
├── tests/
│   ├── __init__.py
│   ├── test_encoding.py
│   ├── test_data.py
│   ├── test_model.py
│   └── test_analysis.py
├── models/
│   ├── .gitkeep
│   ├── splice_cnn_v1.keras
│   ├── splice_cnn_v1_metrics.json
│   ├── splice_cnn.keras
│   ├── splice_cnn_metrics.json
│   └── lr_position_weights.npz
├── samples/
│   ├── test_sequences.csv
│   └── export_info.json
└── data/.gitkeep
```

## Run (PyCharm, Python 3.11)
Mark this module folder (not `src`) as Sources Root.
```
pip install -r requirements-train.txt
pytest
python train.py --synthetic     # optional smoke test on fake DNA
python train.py                 # downloads the UCI dataset on first run
python export_artifacts.py      # saves the small files the app needs (examples, LR weights)
streamlit run app.py
```
If the download fails, save `splice.data` manually to `data/splice.data` (the error message gives the URL).