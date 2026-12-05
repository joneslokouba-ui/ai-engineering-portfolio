# ADR-002: PneumoniaMNIST with TensorFlow/Keras

**Status:** Accepted

## Context
Module 14 used TensorFlow. The portfolio needs a vision module that runs on Streamlit Cloud's free tier.

## Decision
- Dataset: PneumoniaMNIST from MedMNIST v3 (public, de-identified paediatric chest X-rays, official train/val/test split). Default 28x28; larger sizes can be selected.
- Framework: TensorFlow/Keras, which also supports Grad-CAM through `tf.GradientTape`.
- The trained model is small enough to commit, so the deployed app does not train or download data at start-up.

## Consequences
- No PHI is handled anywhere in this module.
- 28x28 images limit what a model can show clinically; this is stated in the model card.
- Switching to PyTorch later would only touch the model and Grad-CAM code, not the metrics.