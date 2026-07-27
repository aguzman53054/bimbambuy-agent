"""
app.py
------
Interfaz web (Streamlit) del "Agente Bimbambuy".

Cumple 5 requerimientos de diseño y funcionalidad:
  1. Título exclusivo: "Agente Bimbambuy" (page_config + encabezado H1).
  2. Identidad visual inspirada en smashingmagazine.com (ver src/styles.py).
  3. Indexación automática de la carpeta base know/ al iniciar.
  4. Uploader que guarda los archivos en know/ y reindexa en caliente.
  5. Loader personalizado (rojo, minimalista) en vez del spinner por defecto.

Ejecutar con:
    streamlit run app.py
"""

import os
import streamlit as st

from src import config
from src.ingest import (
    indexar_carpeta_know,
    agregar_archivo_al_vectorstore,
    cargar_vectorstore_existente,
    listar_archivos_know,
)
from src.agent import BimbambuyAgent
from src.styles import inyectar_css, bb_spinner

# ---------------------------------------------------------------------------
# 1. Título y configuración de página
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Agente Bimbambuy",
    page_icon="🟥",
    layout="wide",
)

# ---------------------------------------------------------------------------
# 2. Identidad visual (Smashing Magazine)
# ---------------------------------------------------------------------------
inyectar_css()

os.makedirs(config.KNOWLEDGE_DIR, exist_ok=True)
os.makedirs(config.UPLOADS_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Recursos cacheados: el vectorstore y el agente son costosos de crear
# (cargan el modelo de embeddings y conectan con Ollama), así que se cachean
# a nivel de sesión de Streamlit y solo se recrean cuando de verdad hace
# falta (por ejemplo, tras indexar un archivo nuevo).
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _obtener_vectorstore():
    return cargar_vectorstore_existente()


def _refrescar_agente():
    """Reconstruye el objeto agente a partir del vectorstore en memoria
    (barato: no recarga embeddings ni el LLM, solo referencia el retriever)."""
    st.session_state.agente = BimbambuyAgent(vectorstore=st.session_state.vectorstore)


# ---------------------------------------------------------------------------
# 3. Indexación automática de la carpeta base know/ (una sola vez por sesión)
# ---------------------------------------------------------------------------
if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = _obtener_vectorstore()

if "know_indexada" not in st.session_state:
    with bb_spinner("Indexando la base de conocimiento (know/)..."):
        st.session_state.vectorstore, nuevos = indexar_carpeta_know(
            st.session_state.vectorstore
        )
    st.session_state.know_indexada = True
    st.session_state.ultimo_conteo_nuevos = nuevos

if "agente" not in st.session_state:
    _refrescar_agente()

if "historial" not in st.session_state:
    st.session_state.historial = []


# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.markdown('<div class="bb-eyebrow">Bimbambuy · Conocimiento interno</div>', unsafe_allow_html=True)
st.markdown("# Agente Bimbambuy")
st.caption(
    "Pregunta en lenguaje natural sobre las políticas, manuales y guías "
    "de la empresa. El agente ya conoce todo lo que hay en la carpeta "
    "`know/` y lo que subas a continuación."
)

if st.session_state.get("ultimo_conteo_nuevos"):
    st.info(
        f"Se indexaron {st.session_state.ultimo_conteo_nuevos} archivo(s) "
        f"nuevo(s) de la carpeta `know/` al iniciar."
    )

# ---------------------------------------------------------------------------
# 4. Barra lateral: estado de know/ + carga de nuevos archivos en caliente
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📁 Base de conocimiento")
    archivos_know = listar_archivos_know()
    if archivos_know:
        st.caption(f"{len(archivos_know)} archivo(s) en `know/`:")
        for ruta in archivos_know:
            st.markdown(f"- {os.path.basename(ruta)}")
    else:
        st.caption("La carpeta `know/` está vacía por ahora.")

    st.divider()
    st.markdown("### ⬆️ Subir nuevo documento")
    st.caption("Se guarda en `know/` y se indexa de inmediato, sin reiniciar la app.")

    nuevo_archivo = st.file_uploader(
        "PDF o TXT",
        type=["pdf", "txt"],
        accept_multiple_files=False,
        label_visibility="collapsed",
    )

    if nuevo_archivo is not None:
        if st.button("Guardar e indexar", type="primary"):
            ruta_destino = os.path.join(config.KNOWLEDGE_DIR, nuevo_archivo.name)
            with open(ruta_destino, "wb") as f:
                f.write(nuevo_archivo.getbuffer())

            with bb_spinner(f"Indexando '{nuevo_archivo.name}'..."):
                agregar_archivo_al_vectorstore(st.session_state.vectorstore, ruta_destino)
                _refrescar_agente()

            st.success(f"'{nuevo_archivo.name}' quedó indexado. Ya puedes preguntar por su contenido.")
            st.rerun()

    st.divider()
    st.caption(
        f"Modelo LLM: `{config.OLLAMA_MODEL}` (Gemma vía Ollama)\n\n"
        f"Embeddings: `{config.EMBEDDINGS_MODEL}`"
    )

# ---------------------------------------------------------------------------
# Área principal: chat
# ---------------------------------------------------------------------------
st.markdown("## 💬 Pregúntale al agente")

for mensaje in st.session_state.historial:
    with st.chat_message(mensaje["rol"]):
        st.markdown(mensaje["contenido"])

pregunta = st.chat_input("Escribe tu pregunta sobre los documentos de Bimbambuy...")
if pregunta:
    st.session_state.historial.append({"rol": "user", "contenido": pregunta})
    with st.chat_message("user"):
        st.markdown(pregunta)

    with st.chat_message("assistant"):
        # 5. Loader personalizado (rojo, minimalista) en vez de st.spinner
        with bb_spinner("Buscando en los documentos y generando la respuesta..."):
            respuesta, fuentes = st.session_state.agente.preguntar(pregunta)
        st.markdown(respuesta)
        if fuentes:
            with st.expander("📚 Fuentes consultadas"):
                for doc in fuentes:
                    archivo = doc.metadata.get("fuente", "?")
                    pagina = doc.metadata.get("page", "?")
                    st.markdown(f"**{archivo}** — página {pagina}")
                    st.caption(doc.page_content[:300] + "...")

    st.session_state.historial.append({"rol": "assistant", "contenido": respuesta})
