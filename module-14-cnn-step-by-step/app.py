"""Streamlit dashboard: step through the CNN stages on an uploaded or built-in image."""
import streamlit as st

from src.image_io import preprocess, synthetic_image
from src.kernels import DEFAULT_KERNEL, KERNELS
from src.pipeline import run_pipeline
from src.viz import to_display

st.set_page_config(page_title="CNN Step-by-Step", layout="wide")
st.title("Module 14: CNN Step-by-Step")
st.caption("Convolution, ReLU, max pooling, flatten and a dense layer, with every intermediate shape shown.")

with st.sidebar:
    upload = st.file_uploader("Image (JPEG or PNG)", type=["jpg", "jpeg", "png"])
    kernel_name = st.selectbox("Kernel", list(KERNELS), index=list(KERNELS).index(DEFAULT_KERNEL))
    pool_size = st.slider("Pooling window", 2, 4, 2)
    dense_units = st.select_slider("Dense units", options=[16, 32, 64, 128], value=64)
    seed = st.number_input("Dense weight seed", value=42, step=1)

image = preprocess(upload.getvalue()) if upload else synthetic_image()
stages = run_pipeline(image, kernel_name, pool_size, dense_units, int(seed))

st.subheader("Kernel")
st.dataframe(KERNELS[kernel_name], hide_index=True)

spatial = [s for s in stages if len(s.shape) == 4]
cols = st.columns(len(spatial))
for col, stage in zip(cols, spatial):
    col.image(to_display(stage.as_image()), caption=f"{stage.name} {stage.shape}", use_container_width=True)

flat, fc = stages[4], stages[5]
c1, c2 = st.columns(2)
c1.metric("Flatten output", str(flat.shape))
c1.write("First 20 values:")
c1.code(str(flat.tensor.numpy()[0][:20]))
c2.metric("Dense output", str(fc.shape))
c2.warning("Dense weights are random and untrained. This module shows the forward pass only; "
           "it does not classify anything.")