"""Small 1D-CNN for 3-class splice-junction classification. Output = class probabilities."""
import tensorflow as tf
from tensorflow.keras import layers

from src.config import CLASS_NAMES, SEQ_LEN

MOTIF_LAYER = "motif_conv"  # first conv layer: its filters act as learned motif detectors


ARCHITECTURES = ("pooled", "positional")


def build_model(seq_len: int = SEQ_LEN, n_classes: int = len(CLASS_NAMES), seed: int = 42,
                arch: str = "pooled") -> tf.keras.Model:
    """arch='pooled': motif detectors + global max pool (position-invariant).
    arch='positional': keeps WHERE a motif fires (flatten), since splice signals sit at fixed positions."""
    if arch not in ARCHITECTURES:
        raise ValueError(f"arch must be one of {ARCHITECTURES}")
    inputs = layers.Input(shape=(seq_len, 4), name="dna")
    if arch == "pooled":
        x = layers.Conv1D(64, 9, padding="same", activation="relu", name=MOTIF_LAYER)(inputs)
        x = layers.MaxPooling1D(2)(x)
        x = layers.Conv1D(64, 5, padding="same", activation="relu")(x)
        x = layers.GlobalMaxPooling1D()(x)
        x = layers.Dropout(0.4, seed=seed)(x)
        x = layers.Dense(32, activation="relu")(x)
    else:
        x = layers.Conv1D(32, 9, padding="same", activation="relu", name=MOTIF_LAYER)(inputs)
        x = layers.Dropout(0.3, seed=seed)(x)
        x = layers.Flatten()(x)
        x = layers.Dense(32, activation="relu", kernel_regularizer=tf.keras.regularizers.l2(1e-3))(x)
        x = layers.Dropout(0.4, seed=seed)(x)
    outputs = layers.Dense(n_classes, activation="softmax", name="class_probs")(x)
    return tf.keras.Model(inputs, outputs, name="splice_cnn")


def compile_model(model: tf.keras.Model, learning_rate: float = 1e-3) -> tf.keras.Model:
    model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model