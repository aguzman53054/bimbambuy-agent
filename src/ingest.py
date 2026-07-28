"""
ingest.py
---------
Se encarga de la PRIMERA parte del reto: leer y procesar los archivos PDF
(manuales, políticas, informes, FAQ, guías de tiempos, etc.) para dejarlos
listos para que el agente los pueda consultar.

Flujo:
    1. Lee todos los PDF de data/uploads/ (o un archivo puntual).
    2. Extrae el texto de cada página con PyPDFLoader.
    3. Divide el texto en fragmentos (chunks) manejables.
    4. Genera embeddings (representación numérica del significado del texto).
    5. Guarda todo en una base vectorial Chroma persistente en disco.

Se puede ejecutar de forma independiente:
    python src/ingest.py
o ser importado desde app.py cuando el usuario sube archivos desde la interfaz.
"""

import os
import glob
import json
import hashlib
from typing import List, Optional, Dict

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

from src import config


def _cargar_un_archivo(ruta: str) -> List[Document]:
    """Elige el loader correcto según la extensión (.pdf o .txt) y devuelve
    los documentos con metadata de la fuente ya asignada."""
    extension = os.path.splitext(ruta)[1].lower()

    if extension == ".pdf":
        loader = PyPDFLoader(ruta)
        paginas = loader.load()
    elif extension == ".txt":
        loader = TextLoader(ruta, encoding="utf-8")
        paginas = loader.load()
        for p in paginas:
            p.metadata.setdefault("page", 0)
    else:
        print(f"Extensión no soportada, se omite: {ruta}")
        return []

    for pagina in paginas:
        pagina.metadata["fuente"] = os.path.basename(ruta)
    return paginas


def cargar_pdfs(rutas: Optional[List[str]] = None) -> List[Document]:
    """
    Carga uno o varios archivos (PDF o TXT) y devuelve una lista de
    documentos, cada uno con metadata (nombre de archivo, número de página).

    Si no se pasan rutas, procesa automáticamente todo lo que haya en
    data/uploads/.
    """
    if rutas is None:
        rutas = glob.glob(os.path.join(config.UPLOADS_DIR, "*.pdf"))

    if not rutas:
        print(f"No se encontraron archivos en {config.UPLOADS_DIR}")
        return []

    documentos = []
    for ruta in rutas:
        print(f"Leyendo: {os.path.basename(ruta)}")
        documentos.extend(_cargar_un_archivo(ruta))

    print(f"Total de páginas cargadas: {len(documentos)}")
    return documentos


def dividir_en_fragmentos(documentos: List[Document]) -> List[Document]:
    """
    Divide documentos largos en fragmentos (chunks) más pequeños, con un
    poco de solapamiento para no perder contexto entre cortes.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    fragmentos = splitter.split_documents(documentos)
    print(f"Documentos divididos en {len(fragmentos)} fragmentos")
    return fragmentos


def obtener_embeddings() -> HuggingFaceEmbeddings:
    """Modelo de embeddings local (no requiere API key ni costo)."""
    return HuggingFaceEmbeddings(model_name=config.EMBEDDINGS_MODEL)


def construir_vectorstore(fragmentos: List[Document]) -> Chroma:
    """
    Crea (o actualiza) la base vectorial Chroma persistida en disco a partir
    de los fragmentos de texto ya procesados.
    """
    embeddings = obtener_embeddings()
    ids = _generar_ids(fragmentos)
    vectorstore = Chroma.from_documents(
        documents=fragmentos,
        embedding=embeddings,
        collection_name=config.COLLECTION_NAME,
        persist_directory=config.VECTORSTORE_DIR,
        ids=ids,
    )
    print(f"Vectorstore actualizado en: {config.VECTORSTORE_DIR}")
    return vectorstore


def cargar_vectorstore_existente() -> Chroma:
    """Abre la base vectorial ya existente en disco, sin volver a procesar los PDF."""
    embeddings = obtener_embeddings()
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=config.VECTORSTORE_DIR,
    )


def procesar_pdfs(rutas: Optional[List[str]] = None) -> Chroma:
    """Función de conveniencia: hace todo el pipeline de una sola vez."""
    documentos = cargar_pdfs(rutas)
    if not documentos:
        raise ValueError(
            "No hay documentos para procesar. Sube al menos un PDF a data/uploads/."
        )
    fragmentos = dividir_en_fragmentos(documentos)
    return construir_vectorstore(fragmentos)


# ---------------------------------------------------------------------------
# Indexación automática de la carpeta base "know/" (con persistencia)
# ---------------------------------------------------------------------------
#
# Estrategia de persistencia: guardamos un manifiesto en JSON
# (vectorstore/chroma_db/manifest.json) que registra, para cada archivo ya
# indexado, su nombre y un hash SHA1 de su CONTENIDO (no su fecha de
# modificación). En cada arranque comparamos ese manifiesto contra lo que
# hay físicamente en know/:
#   - Un archivo nuevo o con contenido distinto (hash distinto) -> se
#     procesa y se agrega al vectorstore con vectorstore.add_documents(...).
#   - Un archivo ya indexado y sin cambios de contenido          -> se omite.
#
# Se usa hash de contenido en vez de mtime porque mtime cambia con solo
# copiar, descomprimir o clonar el proyecto (aunque el contenido sea
# idéntico), lo que causaba re-indexaciones innecesarias en cada arranque.

def _generar_ids(fragmentos: List[Document]) -> List[str]:
    """
    Genera un ID determinista para cada fragmento, basado en el archivo,
    la página y un hash del contenido del propio fragmento. Esto permite
    que vectorstore.add_documents() sea idempotente: si el mismo fragmento
    ya existe (mismo ID), Chroma lo sobrescribe en vez de duplicarlo,
    sin importar cuántas veces se ejecute la indexación.
    """
    ids = []
    for doc in fragmentos:
        fuente = doc.metadata.get("fuente", "desconocido")
        pagina = doc.metadata.get("page", "0")
        contenido_hash = hashlib.sha1(doc.page_content.encode("utf-8")).hexdigest()[:12]
        ids.append(f"{fuente}::p{pagina}::{contenido_hash}")
    return ids

def _hash_archivo(ruta: str) -> str:
    """Hash del contenido del archivo — a diferencia de mtime, no cambia
    al copiar, descomprimir o clonar el proyecto, solo si el contenido
    real del archivo cambia."""
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(8192), b""):
            h.update(bloque)
    return h.hexdigest()


def _leer_manifest() -> Dict[str, str]:
    if os.path.exists(config.MANIFEST_PATH):
        with open(config.MANIFEST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _guardar_manifest(manifest: Dict[str, str]) -> None:
    os.makedirs(os.path.dirname(config.MANIFEST_PATH), exist_ok=True)
    with open(config.MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)


def listar_archivos_know() -> List[str]:
    """Lista todos los archivos soportados (.pdf, .txt) dentro de know/."""
    os.makedirs(config.KNOWLEDGE_DIR, exist_ok=True)
    archivos = []
    for nombre in sorted(os.listdir(config.KNOWLEDGE_DIR)):
        ruta = os.path.join(config.KNOWLEDGE_DIR, nombre)
        if os.path.isfile(ruta) and nombre.lower().endswith(config.EXTENSIONES_SOPORTADAS):
            archivos.append(ruta)
    return archivos


def indexar_carpeta_know(vectorstore: Optional[Chroma] = None) -> tuple[Chroma, int]:
    """
    Revisa la carpeta know/, detecta qué archivos son nuevos o cambiaron de
    contenido desde la última vez (comparando hash SHA1), y solo esos se
    procesan y agregan al vectorstore.

    Devuelve (vectorstore, cantidad_de_archivos_nuevos_procesados).
    """
    manifest = _leer_manifest()
    archivos_disco = listar_archivos_know()

    pendientes = []
    for ruta in archivos_disco:
        nombre = os.path.basename(ruta)
        hash_actual = _hash_archivo(ruta)
        if manifest.get(nombre) != hash_actual:
            pendientes.append(ruta)

    if vectorstore is None:
        vectorstore = cargar_vectorstore_existente()

    if not pendientes:
        print("La carpeta know/ ya está completamente indexada, no hay cambios.")
        return vectorstore, 0

    print(f"Indexando {len(pendientes)} archivo(s) nuevo(s) o modificado(s) de know/...")
    documentos = cargar_pdfs(pendientes)
    fragmentos = dividir_en_fragmentos(documentos)
    if fragmentos:
        ids = _generar_ids(fragmentos)
        vectorstore.add_documents(fragmentos, ids=ids)

    for ruta in pendientes:
        manifest[os.path.basename(ruta)] = _hash_archivo(ruta)
    _guardar_manifest(manifest)

    return vectorstore, len(pendientes)


def agregar_archivo_al_vectorstore(vectorstore: Chroma, ruta: str) -> None:
    """Procesa e indexa un único archivo nuevo (usado por el uploader de la
    interfaz) y actualiza el manifiesto para que no se vuelva a reprocesar."""
    documentos = _cargar_un_archivo(ruta)
    fragmentos = dividir_en_fragmentos(documentos)
    if fragmentos:
        ids = _generar_ids(fragmentos)
        vectorstore.add_documents(fragmentos, ids=ids)

    manifest = _leer_manifest()
    manifest[os.path.basename(ruta)] = _hash_archivo(ruta)
    _guardar_manifest(manifest)


if __name__ == "__main__":
    # Permite correr: python src/ingest.py
    # para (re)procesar todo lo que esté en data/uploads/
    procesar_pdfs()