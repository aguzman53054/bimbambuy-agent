# 🧠 Bimbambuy Agent — Agente de IA sobre Documentos Internos

Agente de inteligencia artificial que permite a cualquier persona
colaboradora de **Bimbambuy** hacer preguntas en lenguaje natural sobre los
documentos internos de la empresa (políticas internas, política de
reembolsos y devoluciones, manual de garantía de productos, preguntas
frecuentes, guías de tiempos, programa de afiliados, etc.) sin tener que
abrir ni buscar manualmente dentro de cada PDF.

---

## 📌 Tabla de contenidos

- [Arquitectura](#-arquitectura)
- [Tecnologías usadas](#-tecnologías-usadas)
- [Estructura del repositorio](#-estructura-del-repositorio)
- [Ejemplos de preguntas y respuestas](#-ejemplos-de-preguntas-y-respuestas)
- [Cómo ejecutar el proyecto en local](#-cómo-ejecutar-el-proyecto-en-local)
- [Despliegue en la nube (OCI)](#-despliegue-en-la-nube-oci)
- [Publicar en GitHub](#-publicar-en-github)
- [Limitaciones y mejoras futuras](#-limitaciones-y-mejoras-futuras)

---

## 🏗️ Arquitectura

El proyecto sigue el patrón **RAG (Retrieval-Augmented Generation)**: en
lugar de que el modelo de lenguaje "adivine" la respuesta, primero se busca
la información relevante dentro de los propios documentos de la empresa y
luego se le entrega ese contexto al modelo para que redacte una respuesta
fundamentada.

```
                       ┌─────────────────────────┐
   Usuario sube PDF →  │   1. Ingesta (ingest.py) │
                       │  PyPDFLoader → chunks    │
                       │  Embeddings (MiniLM)     │
                       └────────────┬────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │ Base vectorial (Chroma) │
                       │  persistida en disco    │
                       └────────────┬────────────┘
                                    │  búsqueda semántica (top-k)
                                    ▼
Usuario pregunta   →   ┌─────────────────────────┐
"¿Cuál es la          │  2. Agente (agent.py)   │
política de           │  Retriever + Prompt +   │
devoluciones?"         │  Gemma (LLM vía Ollama) │
                       └────────────┬────────────┘
                                    │
                                    ▼
                       Respuesta en lenguaje natural
                          + fuentes citadas (archivo y página)
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │ 3. Interfaz (app.py)    │
                       │   Streamlit (chat web)  │
                       └─────────────────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │ 4. Deploy (Docker + OCI)│
                       │  OCI Compute / Container│
                       │        Instances        │
                       └─────────────────────────┘
```

**Componentes:**

| Módulo | Responsabilidad |
|---|---|
| `src/ingest.py` | Lee los PDF, los divide en fragmentos y construye la base vectorial (Chroma). |
| `src/agent.py` | Recupera los fragmentos relevantes para una pregunta y usa Gemma para generar la respuesta, citando la fuente. |
| `app.py` | Interfaz web en Streamlit: subir documentos y chatear con el agente. |
| `src/config.py` | Configuración centralizada (modelo, rutas, tamaños de fragmento, etc.). |

---

## 🛠️ Tecnologías usadas

- **Python 3.11**
- **LangChain** — orquestación del pipeline RAG y del agente.
- **PyPDF** (`PyPDFLoader`) — lectura y extracción de texto de los PDF.
- **Chroma** — base de datos vectorial para la búsqueda semántica.
- **sentence-transformers (`all-MiniLM-L6-v2`)** — embeddings locales, sin costo ni API key.
- **Gemma** (servido con **Ollama**) — modelo de lenguaje (LLM) que genera las respuestas.
- **Streamlit** — interfaz web de chat.
- **Docker / Docker Compose** — empaquetado para el despliegue.
- **OCI Compute** — nube donde se despliega la aplicación.

> Estas son las tecnologías sugeridas por la guía del reto; cualquiera de
> ellas puede sustituirse por una equivalente si el equipo lo considera
> mejor para su proyecto (por ejemplo, FAISS en vez de Chroma, o Pandas
> para documentos que además incluyan tablas estructuradas).

---

## 📂 Estructura del repositorio

```
bimbambuy-agent/
├── app.py                     # Interfaz Streamlit (chat + carga de PDF)
├── src/
│   ├── config.py               # Configuración central
│   ├── ingest.py                # Lectura y procesamiento de PDF → vectorstore
│   └── agent.py                 # Lógica del agente (retriever + Gemma)
├── data/
│   └── uploads/                 # PDF subidos por el usuario (no se versiona el contenido)
├── vectorstore/
│   └── chroma_db/               # Base vectorial persistida (no se versiona el contenido)
├── docs/
│   ├── oci_deploy.md            # Instrucciones detalladas de despliegue en OCI
│   └── screenshot_oci_deploy.png # Captura de la app corriendo en OCI (agregar tras el deploy)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 💬 Ejemplos de preguntas y respuestas

Estos ejemplos asumen que ya se cargaron documentos como la política de
reembolsos, el manual de garantía y las preguntas frecuentes de Bimbambuy.
Las respuestas exactas dependerán del contenido real de cada PDF que subas.

**Pregunta:** "¿Cuántos días tengo para solicitar una devolución?"
**Respuesta esperada del agente:** "Según la Política de Reembolsos y
Devoluciones (página 2), tienes 30 días calendario desde la fecha de compra
para solicitar una devolución, siempre que el producto esté en su empaque
original."

**Pregunta:** "¿Qué cubre la garantía de los productos?"
**Respuesta esperada del agente:** "De acuerdo con el Manual de Garantía de
Productos (página 1), la garantía cubre defectos de fabricación durante 12
meses, pero no cubre daños por mal uso ni desgaste natural."

**Pregunta:** "¿Cómo me uno al programa de afiliados?"
**Respuesta esperada del agente:** "Según el documento del Programa de
Afiliados, debes registrarte en el portal de afiliados, aceptar los
términos comerciales y cumplir con la meta mínima de ventas mensual
indicada en la sección 3."

**Pregunta:** "¿Cuál es el tiempo estimado de entrega en ciudades
principales?"
**Respuesta esperada del agente:** "La Guía de Tiempos indica un plazo de
entrega de 2 a 4 días hábiles para ciudades principales y de 5 a 8 días
hábiles para el resto del país."

**Pregunta fuera del alcance de los documentos:**
"¿Cuál fue el producto más vendido en diciembre de 2015?"
**Respuesta esperada del agente:** "No encontré esa información en los
documentos cargados." (el agente no inventa datos que no estén respaldados
por el contenido de los PDF)

---

## 💻 Cómo ejecutar el proyecto en local

### Opción A — Entorno Python directo

**1. Clonar el repositorio**
```bash
git clone https://github.com/<tu-usuario>/bimbambuy-agent.git
cd bimbambuy-agent
```

**2. Crear entorno virtual e instalar dependencias**
```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**3. Instalar Ollama y descargar Gemma**

Ollama permite correr Gemma localmente sin necesidad de API keys ni GPU
potente.

- Descargar Ollama: https://ollama.com/download
- Descargar el modelo:
  ```bash
  ollama pull gemma2:2b
  ```
- Dejar el servicio corriendo (Ollama normalmente arranca solo tras
  instalarse; si no, ejecuta `ollama serve`).

**4. Configurar variables de entorno**
```bash
cp .env.example .env
```
(Los valores por defecto ya funcionan para un entorno local estándar.)

**5. Ejecutar la aplicación**
```bash
streamlit run app.py
```

Abre `http://localhost:8501`, sube tus PDF desde la barra lateral, presiona
**"Procesar documentos"** y comienza a preguntar.

### Opción B — Con Docker Compose (incluye Ollama)

```bash
docker compose up -d --build
docker exec -it bimbambuy-ollama ollama pull gemma2:2b
```

Abre `http://localhost:8501`.

### Opción C — Procesar documentos por línea de comandos

Si prefieres cargar los PDF sin usar la interfaz web (por ejemplo, para
dejar el repositorio con una base de conocimiento ya lista):

```bash
# Copia tus PDF a data/uploads/ y luego ejecuta:
python -m src.ingest

# Para probar el agente por consola:
python -m src.agent
```

---

## ☁️ Despliegue en la nube (OCI)

Las instrucciones completas, paso a paso, para desplegar esta aplicación en
**Oracle Cloud Infrastructure (OCI Compute)** están en
[`docs/oci_deploy.md`](docs/oci_deploy.md). Cubren:

- Creación de la instancia de cómputo (nivel gratuito Always Free).
- Apertura de puertos (Security List / NSG).
- Instalación de Docker en la instancia.
- Despliegue con `docker compose up -d --build`.
- Alternativa usando OCI Container Instances.

**Evidencia del despliegue:**
`docs/screenshot_oci_deploy.png` *(agregar la captura de pantalla real
después de desplegar; ver `docs/oci_deploy.md`, sección 7)*
o enlace directo: `http://<IP_PUBLICA_DE_LA_INSTANCIA>:8501`

---

## 🚀 Publicar en GitHub

```bash
cd bimbambuy-agent
git init
git add .
git commit -m "Agente de IA sobre documentos internos de Bimbambuy"
git branch -M main
git remote add origin https://github.com/<tu-usuario>/bimbambuy-agent.git
git push -u origin main
```

Recuerda que `data/uploads/` y `vectorstore/chroma_db/` están excluidos por
`.gitignore` (solo se versiona la estructura de carpetas mediante
`.gitkeep`), para no subir documentos internos sensibles ni archivos
binarios pesados al repositorio público.

---

## ⚠️ Limitaciones y mejoras futuras

- El modelo Gemma servido vía Ollama se ejecuta por CPU en instancias
  pequeñas; para mayor velocidad se recomienda una shape con más OCPU/RAM
  (por ejemplo, `Ampere A1` de OCI, también dentro del nivel gratuito).
- Actualmente el agente usa una sola herramienta (búsqueda en los
  documentos). El diseño con LangChain permite añadir más herramientas en
  el futuro (por ejemplo, consultar una base de datos de ventas o una API
  interna) sin cambiar la interfaz del agente.
- Para documentos con tablas complejas (por ejemplo, reportes financieros),
  se sugiere complementar `PyPDFLoader` con `pandas` para extraer tablas de
  forma más precisa.
- No hay control de acceso ni autenticación en la interfaz de Streamlit;
  para un entorno productivo real se recomendaría agregar login corporativo
  antes de exponer el puerto públicamente.
