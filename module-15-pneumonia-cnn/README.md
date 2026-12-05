# Module 15: PneumoniaMNIST CNN

A small convolutional network that classifies chest X-rays as normal or pneumonia, evaluated the way health teams expect (sensitivity, specificity, AUC) with Grad-CAM explanations.

> **Learning project, not a diagnostic tool.** Public, de-identified data only; no PHI.

**Live demo:** https://ai-engineering-portfolio-peter.streamlit.app/

## Headline result (test split, threshold chosen on validation)
Sensitivity 0.964, specificity 0.705, AUC 0.954. Full table, intervals and limitations: `docs/MODEL_CARD.md`.

## Status
| Step | State |
|---|---|
| Scaffold, ADRs, model card draft | done |
| Metrics code + tests | done |
| Data loader, CNN, `train.py` (smoke-tested on synthetic data) | done |
| Real training on PneumoniaMNIST | done (see MODEL_CARD.md) |
| Grad-CAM + `explain.py` | done |
| Streamlit `app.py`, `export_samples.py` | done (local test) |
| Streamlit Cloud deployment | done |

## Reproducibility
`requirements.txt` pins `tensorflow==2.19.1` and `keras==3.14.1`. `export_samples.py` records the probabilities and library versions at export time, and the app shows a parity warning if its live output drifts from them.

## Structure
```
module-15-pneumonia-cnn/
├── README.md
├── requirements.txt
├── requirements-train.txt
├── conftest.py
├── .gitignore
├── train.py
├── explain.py
├── export_samples.py
├── app.py
├── docs/
│   ├── ADR-001-metrics-over-accuracy.md
│   ├── ADR-002-dataset-and-framework.md
│   └── MODEL_CARD.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── metrics.py
│   ├── data.py
│   ├── model.py
│   ├── gradcam.py
│   └── inference.py
├── tests/
│   ├── __init__.py
│   ├── test_metrics.py
│   ├── test_data.py
│   ├── test_model.py
│   ├── test_gradcam.py
│   └── test_inference.py
├── models/
│   ├── .gitkeep
│   ├── pneumonia_cnn.keras
│   └── pneumonia_cnn_metrics.json
├── samples/
│   └── test_samples.npz
└── data/.gitkeep
```

## Run (PyCharm, Python 3.11)
Mark this module folder (not `src`) as Sources Root.
```
pip install -r requirements-train.txt
pytest
python train.py --synthetic   # optional pipeline smoke test, fake data
python train.py                 # real training (downloads PneumoniaMNIST on first run)
python explain.py               # saves docs/gradcam_examples.png from the trained model
python export_samples.py        # saves samples/test_samples.npz for the deployed app
streamlit run app.py
```