"""
styles.py
---------
Identidad visual de "Agente Bimbambuy", inspirada en smashingmagazine.com:
fondo blanco/crema claro, rojo característico (#d33a2c) como acento,
tipografía de titulares sin serifa y en negrita, y contenedores/botones con
bordes sólidos y sombras duras (marca registrada del sitio).

Este módulo solo contiene CSS/HTML y un helper de "loading state" — no toca
lógica de negocio, así se puede ajustar el diseño sin tocar app.py ni el
pipeline del agente.
"""

import time
import contextlib
import streamlit as st

# --- Tokens de diseño ---
COLOR_FONDO = "#FBF9F4"        # crema claro, casi blanco
COLOR_FONDO_PANEL = "#FFFFFF"
COLOR_ROJO = "#D33A2C"         # rojo Smashing Magazine
COLOR_ROJO_HOVER = "#B72E22"
COLOR_TEXTO = "#1A1A1A"        # gris muy oscuro / negro
COLOR_TEXTO_SECUNDARIO = "#4A4A4A"
COLOR_BORDE = "#1A1A1A"
FUENTE_TITULOS = "'Helvetica Neue', Helvetica, Arial, sans-serif"
FUENTE_TEXTO = "'Helvetica Neue', Helvetica, Arial, sans-serif"

CSS_SMASHING = f"""
<style>
    html, body, [class*="css"] {{
        font-family: {FUENTE_TEXTO};
        color: {COLOR_TEXTO};
    }}

    .stApp {{
        background-color: {COLOR_FONDO};
    }}

    /* --- Encabezados: sin serifa, en negrita, alto contraste --- */
    h1, h2, h3 {{
        font-family: {FUENTE_TITULOS} !important;
        font-weight: 800 !important;
        color: {COLOR_TEXTO} !important;
        letter-spacing: -0.02em;
    }}

    h1 {{
        border-bottom: 4px solid {COLOR_ROJO};
        padding-bottom: 0.4rem;
        display: inline-block;
    }}

    /* --- Barra lateral: panel blanco con borde sólido --- */
    section[data-testid="stSidebar"] {{
        background-color: {COLOR_FONDO_PANEL};
        border-right: 3px solid {COLOR_TEXTO};
    }}

    /* --- Botones: rojo sólido, borde duro, sombra dura característica --- */
    .stButton > button {{
        background-color: {COLOR_ROJO};
        color: #FFFFFF;
        font-weight: 700;
        border: 2px solid {COLOR_TEXTO};
        border-radius: 2px;
        box-shadow: 4px 4px 0px {COLOR_TEXTO};
        transition: transform 0.08s ease, box-shadow 0.08s ease;
        padding: 0.5rem 1.2rem;
    }}
    .stButton > button:hover {{
        background-color: {COLOR_ROJO_HOVER};
        color: #FFFFFF;
        transform: translate(2px, 2px);
        box-shadow: 2px 2px 0px {COLOR_TEXTO};
    }}
    .stButton > button:active {{
        transform: translate(4px, 4px);
        box-shadow: 0px 0px 0px {COLOR_TEXTO};
    }}

    /* --- Contenedores tipo "tarjeta" con borde sólido y sombra dura --- */
    div[data-testid="stFileUploader"],
    div[data-testid="stChatMessage"],
    div[data-testid="stExpander"] {{
        background-color: {COLOR_FONDO_PANEL};
        border: 2px solid {COLOR_TEXTO};
        border-radius: 2px;
        box-shadow: 5px 5px 0px rgba(26, 26, 26, 0.15);
        padding: 0.6rem;
    }}

    /* --- Caja de entrada del chat --- */
    div[data-testid="stChatInput"] textarea {{
        border: 2px solid {COLOR_TEXTO} !important;
        border-radius: 2px !important;
    }}

    /* --- Alertas de éxito/información con el acento rojo --- */
    div[data-testid="stAlert"] {{
        border-left: 5px solid {COLOR_ROJO};
        border-radius: 2px;
    }}

    a, a:visited {{
        color: {COLOR_ROJO};
        font-weight: 600;
    }}

    .bb-eyebrow {{
        text-transform: uppercase;
        letter-spacing: 0.12em;
        font-size: 0.8rem;
        font-weight: 700;
        color: {COLOR_ROJO};
        margin-bottom: -0.5rem;
    }}
</style>
"""

# --- Animación de carga personalizada (reemplaza st.spinner) ---
def _loader_html(mensaje: str) -> str:
    """Genera el HTML del loader con el mensaje ya insertado."""
    return f"""
<div class="bb-loader-wrap" style="display:flex; align-items:center; gap:0.75rem; padding:0.75rem 0;">
    <div class="bb-loader-ring"></div>
    <span style="font-weight:600; color:{COLOR_TEXTO};">{mensaje}</span>
</div>
<style>
    .bb-loader-ring {{
        width: 22px;
        height: 22px;
        border: 3px solid rgba(211, 58, 44, 0.25);
        border-top: 3px solid {COLOR_ROJO};
        border-radius: 50%;
        animation: bb-spin 0.7s linear infinite;
    }}
    @keyframes bb-spin {{
        0%   {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(360deg); }}
    }}
</style>
"""


def inyectar_css():
    """Inyecta el CSS de identidad visual una sola vez por render de página."""
    st.markdown(CSS_SMASHING, unsafe_allow_html=True)


@contextlib.contextmanager
def bb_spinner(mensaje: str = "Procesando..."):
    """
    Reemplazo del st.spinner por defecto de Streamlit: muestra un loader
    circular rojo minimalista, coherente con la identidad de Smashing
    Magazine, mientras se ejecuta el bloque `with`.

    Uso:
        with bb_spinner("Indexando documentos..."):
            hacer_algo_lento()
    """
    marcador = st.empty()
    marcador.markdown(_loader_html(mensaje), unsafe_allow_html=True)
    try:
        yield
    finally:
        marcador.empty()