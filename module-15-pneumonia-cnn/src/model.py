"""Small CNN for binary chest X-ray classification. Output = P(pneumonia)."""
import tensorflow as tf
from tensorflow.keras import layers

LAST_CONV_NAME = "last_conv"  # Grad-CAM (step 3) hooks into this layer


def build_model(image_size: int = 28, seed: int = 42) -> tf.keras.Model:
    inputs = layers.Input(shape=(image_size, image_size, 1), name="xray")
    x = layers.RandomRotation(0.05, seed=seed)(inputs)      # active only during training
    x = layers.RandomZoom(0.1, seed=seed)(x)
    x = layers.Conv2D(32, 3, padding="same", activation="relu")(x)
    x = layers.MaxPooling2D()(x)
    x = layers.Conv2D(64, 3, padding="same", activation="relu")(x)
    x = layers.MaxPooling2D()(x)
    x = layers.Conv2D(64, 3, padding="same", activation="relu", name=LAST_CONV_NAME)(x)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3, seed=seed)(x)
    x = layers.Dense(32, activation="relu")(x)
    outputs = layers.Dense(1, activation="sigmoid", name="p_pneumonia")(x)
    return tf.keras.Model(inputs, outputs, name="pneumonia_cnn")


def compile_model(model: tf.keras.Model, learning_rate: float = 1e-3) -> tf.keras.Model:
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate),
        loss="binary_crossentropy",
        metrics=[tf.keras.metrics.AUC(name="auc")],
    )
    return model