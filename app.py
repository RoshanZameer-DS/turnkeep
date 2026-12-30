"""Streamlit host for the screens in ui/."""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Turnkeep", layout="wide")
st.markdown("""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"] {display:none}
.block-container {padding:0 !important; max-width:100% !important}
iframe {height:100vh !important; display:block}
.stApp {background:#070b22}
</style>""", unsafe_allow_html=True)

components.declare_component("turnkeep", path=str(Path(__file__).parent / "ui"))(key="screen", default=None)
