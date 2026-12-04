# Module 14: CNN Step-by-Step

A transparent forward pass through a convolutional neural network, one stage at a time, with shapes and images at every step.

## Pipeline

```mermaid
flowchart LR
    A[Image 300x300x1] --> B[Conv 3x3 kernel]
    B --> C[ReLU]
    C --> D[Max pool 2x2]
    D --> E[Flatten 22500]
    E --> F[Dense 64]
```

| Stage | Output shape (defaults) |
|---|---|
| Preprocess | (1, 300, 300, 1) |
| Convolution (SAME) | (1, 300, 300, 1) |
| ReLU | (1, 300, 300, 1) |
| Max pooling 2x2 | (1, 150, 150, 1) |
| Flatten | (1, 22500) |
| Dense (64, ReLU) | (1, 64) |

## Status and limits
- Forward pass only. The dense layer has **random, untrained weights**; nothing is classified.
- Kernels are hand-set (edge detection, sharpen, blur, Sobel, emboss), not learned.

## Run (PyCharm, Python 3.11)
Mark this module folder (not `src`) as Sources Root.

```
pip install -r requirements.txt
python run_pipeline.py            # built-in test image
python run_pipeline.py my.jpg     # your own JPEG/PNG
streamlit run app.py
pytest
```

## Structure
```
module-14-cnn-step-by-step/
├── README.md
├── requirements.txt
├── conftest.py
├── app.py
├── run_pipeline.py
├── docs/ADR-001-forward-pass-only.md
├── src/   (__init__, kernels, image_io, layers, pipeline, viz)
└── tests/ (test_layers, test_image_io)
```