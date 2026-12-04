# ADR-001: Forward pass only, with functional stages

**Status:** Accepted

## Context
The goal of Module 14 is to make each CNN stage visible and testable, not to train a classifier.

## Decision
- Each stage is a small function in `src/layers.py` using `tf.nn` ops (convolution, ReLU, max pool) so shapes and values can be inspected between steps.
- The dense layer uses seeded random weights and is labelled untrained in the UI and README.
- Images are scaled to 0-1 *before* resizing (`convert_image_dtype` only rescales integer input).

## Consequences
- Fully unit-testable without a dataset.
- No accuracy claims are made. A later module can add training (e.g. MNIST) on top of these stages.