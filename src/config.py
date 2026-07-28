"""
Configuración central del proyecto Bimbambuy Agent.
Todas las rutas y parámetros ajustables viven aquí para no repetirlos
por todo el código.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- Rutas ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS_DIR = os.path.join(BASE_DIR, "data", "uploads")
VECTORSTORE_DIR = os.path.join(BASE_DIR, "vectorstore", "chroma_db")

# Carpeta base de conocimiento: todo lo que esté aquí se indexa automáticamente
# al arrancar la app (además de lo que el usuario suba desde la interfaz).
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "know")

# Manifiesto que recuerda qué archivos ya fueron indexados (nombre + fecha de
# modificación), para no reprocesar todo cada vez que se reinicia Streamlit.
MANIFEST_PATH = os.path.join(VECTORSTORE_DIR, "manifest.json")

# Extensiones que la app sabe leer dentro de know/ y en las cargas manuales
EXTENSIONES_SOPORTADAS = (".pdf", ".txt")

# --- Modelo de lenguaje (LLM) ---
# Se usa Google Gemini a través de su API (capa gratuita, sin costo).
# Obtener API key en: https://aistudio.google.com/apikey
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# --- Embeddings (para la búsqueda semántica) ---
# Modelo local, gratuito y liviano, no requiere API key.
EMBEDDINGS_MODEL = os.getenv("EMBEDDINGS_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# --- Procesamiento de documentos ---
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1000))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 150))

# --- Recuperación (retrieval) ---
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", 6))

# --- Colección de Chroma ---
COLLECTION_NAME = "bimbambuy_documentos"
