# 🧠 Bimbambuy Agent — Agente de IA sobre Documentos Internos

Agente de inteligencia artificial que permite a cualquier persona
colaboradora de **Bimbambuy** hacer preguntas en lenguaje natural sobre los
documentos internos de la empresa (políticas internas, política de
reembolsos y devoluciones, manual de garantía de productos, preguntas
frecuentes, guías de tiempos, programa de afiliados, etc.) sin tener que
abrir ni buscar manualmente dentro de cada PDF.

---

## 🌐 Demo pública

La aplicación está desplegada y disponible públicamente en **Streamlit
Community Cloud**:

**🔗 Enlace de la app:** https://bimbambuy-agent.streamlit.app/

### Capturas de pantalla

| Vista | Captura |
|---|---|
| Prueba local del agente | `[docs/screenshots/local_agent.png]` |
| Aplicacion en la nube | `[docs/screenshots/production_agente.png]` |

---

## 📌 Tabla de contenidos

- [Arquitectura](#-arquitectura)
- [Tecnologías usadas](#-tecnologías-usadas)
- [Estructura del repositorio](#-estructura-del-repositorio)
- [Ejemplos de preguntas y respuestas](#-ejemplos-de-preguntas-y-respuestas)
- [Cómo ejecutar el proyecto en local](#-cómo-ejecutar-el-proyecto-en-local)
- [Despliegue en la nube (Streamlit Community Cloud)](#️-despliegue-en-la-nube-streamlit-community-cloud)
- [Publicar en GitHub](#-publicar-en-github)
- [Limitaciones y mejoras futuras](#️-limitaciones-y-mejoras-futuras)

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
                       │  (IDs deterministas,    │
                       │   sin duplicados)       │
                       └────────────┬────────────┘
                                    │  búsqueda semántica (top-k)
                                    ▼
Usuario pregunta   →   ┌─────────────────────────┐
"¿Cuál es la          │  2. Agente (agent.py)   │
política de           │  Retriever + Prompt +   │
devoluciones?"         │  Google Gemini (API)    │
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
                       │ 4. Deploy               │
                       │  Streamlit Community    │
                       │  Cloud (gratuito)       │
                       └─────────────────────────┘
```

**Componentes:**

| Módulo | Responsabilidad |
|---|---|
| `src/ingest.py` | Lee los PDF, los divide en fragmentos, genera IDs deterministas (evita duplicados) y construye la base vectorial (Chroma). |
| `src/agent.py` | Recupera los fragmentos relevantes para una pregunta y usa Google Gemini para generar la respuesta, citando la fuente. |
| `app.py` | Interfaz web en Streamlit: subir documentos y chatear con el agente. |
| `src/config.py` | Configuración centralizada (modelo, rutas, tamaños de fragmento, etc.). |

---

## 🛠️ Tecnologías usadas

- **Python 3.11+**
- **LangChain** — orquestación del pipeline RAG y del agente.
- **PyPDF** (`PyPDFLoader`) — lectura y extracción de texto de los PDF.
- **Chroma** — base de datos vectorial para la búsqueda semántica, con IDs
  deterministas por fragmento para garantizar indexación idempotente (sin
  duplicados, sin importar cuántas veces se reindexe).
- **sentence-transformers (`all-MiniLM-L6-v2`)** — embeddings locales, sin
  costo ni API key.
- **Google Gemini** (`gemini-3.6-flash`, vía `langchain-google-genai`) —
  modelo de lenguaje (LLM) que genera las respuestas. Se usa una API en la
  nube en vez de un modelo local (Ollama/Gemma) porque el entorno de
  despliegue (Streamlit Community Cloud) no permite correr procesos de
  servidor en segundo plano ni tiene los recursos de RAM necesarios para
  servir un LLM local.
- **Streamlit** — interfaz web de chat.
- **Streamlit Community Cloud** — nube gratuita donde se despliega la
  aplicación, conectada directamente al repositorio de GitHub.

> Estas son las tecnologías sugeridas por la guía del reto; cualquiera de
> ellas puede sustituirse por una equivalente si el equipo lo considera
> mejor para su proyecto (por ejemplo, FAISS en vez de Chroma, o Pandas
> para documentos que además incluyan tablas estructuradas).

> 📦 **Nota sobre Docker/OCI:** el proyecto conserva el `Dockerfile` y
> `docker-compose.yml` como alternativa de despliegue autoalojado (por
> ejemplo, en una VM de Oracle Cloud Infrastructure con Ollama sirviendo
> Gemma localmente). Las instrucciones de esa alternativa quedan en
> [`docs/oci_deploy.md`](docs/oci_deploy.md), pero el despliegue **activo y
> recomendado** de este proyecto es Streamlit Community Cloud + Google
> Gemini, descrito más abajo.

---

## 📂 Estructura del repositorio

```
bimbambuy-agent/
├── app.py                     # Interfaz Streamlit (chat + carga de PDF)
├── src/
│   ├── config.py               # Configuración central
│   ├── ingest.py                # Lectura y procesamiento de PDF → vectorstore
│   └── agent.py                 # Lógica del agente (retriever + Gemini)
├── know/                        # Base de conocimiento inicial (PDF horneados en el repo)
├── data/
│   └── uploads/                 # PDF subidos por el usuario (no se versiona el contenido)
├── vectorstore/
│   └── chroma_db/               # Base vectorial persistida (no se versiona el contenido)
├── docs/
│   ├── oci_deploy.md            # Instrucciones de despliegue alternativo en OCI (Docker)
│   └── screenshots/              # Capturas de la app en producción (ver sección Demo pública)
├── requirements.txt
├── Dockerfile                    # Alternativa de despliegue autoalojado
├── docker-compose.yml            # Alternativa de despliegue autoalojado
├── .env.example
├── .gitignore
└── README.md
```

---

## 💬 Ejemplos de preguntas y respuestas

Estos ejemplos usan la base de conocimiento incluida en `know/` (política
de reembolsos, manual de garantía, preguntas frecuentes, guía de tiempos y
programa de afiliados de Bimbambuy).

**Pregunta:** "¿Cuánto tiempo tengo para solicitar un reembolso?"
**Respuesta del agente:** combina los distintos plazos según el motivo de
la solicitud — 10 días corridos por retracto de compra, 48 horas por
producto incorrecto/dañado, o el período de garantía aplicable en caso de
falla de funcionamiento — citando la Política de Reembolsos y Devoluciones.

**Pregunta:** "¿Qué cubre la garantía de los productos?"
**Respuesta del agente:** describe qué se considera una falla cubierta
(defecto de fabricación, materiales o ensamblaje no causado por el
cliente) según el Manual de Garantía de Productos.

**Pregunta:** "¿Cómo me uno al programa de afiliados?"
**Respuesta del agente:** explica el funcionamiento general del programa
(enlace/código rastreable, condiciones de comisión) según el documento del
Programa de Afiliados.

**Pregunta:** "¿Cuál es el tiempo estimado de entrega en ciudades
principales?"
**Respuesta del agente:** cita los plazos indicados en la Guía de Tiempos y
Costos de Envío.

**Pregunta fuera del alcance de los documentos:**
"¿Cuál fue el producto más vendido en diciembre de 2015?"
**Respuesta esperada del agente:** "No encontré esa información en los
documentos cargados." (el agente no inventa datos que no estén respaldados
por el contenido de los PDF)

---

## 💻 Cómo ejecutar el proyecto en local

### 1. Clonar el repositorio

```bash
git clone https://github.com/<tu-usuario>/bimbambuy-agent.git
cd bimbambuy-agent
```

### 2. Crear entorno virtual e instalar dependencias

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Obtener una API key de Google Gemini (gratuita)

1. Ve a https://aistudio.google.com/apikey
2. Inicia sesión con tu cuenta de Google
3. Clic en **"Create API key"** y copia la key generada

### 4. Configurar variables de entorno

```bash
cp .env.example .env
```

Edita `.env` y agrega tu API key:

```
GOOGLE_API_KEY=tu_api_key_aquí
```

### 5. Ejecutar la aplicación

```bash
streamlit run app.py
```

Abre `http://localhost:8501`. La app indexa automáticamente los PDF de
`know/` al iniciar, y puedes subir documentos adicionales desde la barra
lateral.

### Procesar documentos por línea de comandos (opcional)

Si prefieres cargar los PDF sin usar la interfaz web:

```bash
# Copia tus PDF a data/uploads/ y luego ejecuta:
python -m src.ingest

# Para probar el agente por consola:
python -m src.agent
```

---

## ☁️ Despliegue en la nube (Streamlit Community Cloud)

Este es el método de despliegue **activo** del proyecto: gratuito, sin
necesidad de administrar servidores ni contenedores.

### 1. Requisitos previos

- El repositorio debe estar en GitHub (público o privado).
- Los PDF de la base de conocimiento inicial deben estar en `know/` y
  **sí deben subirse al repositorio** (no están excluidos por
  `.gitignore`), para que queden disponibles apenas se despliegue la app.

### 2. Crear la app en Streamlit Cloud

1. Entra a https://share.streamlit.io e inicia sesión con tu cuenta de
   GitHub.
2. Clic en **"Create app"** → **"Deploy a public app from GitHub"**.
3. Selecciona el repositorio, la rama `main` y el archivo principal
   `app.py`.

### 3. Configurar el secreto de la API key

Antes de desplegar, en **"Advanced settings" → "Secrets"**, agrega:

```toml
GOOGLE_API_KEY = "tu_api_key_aquí"
```

Esto reemplaza al `.env` local — la key nunca se sube al repositorio.

### 4. Desplegar

Clic en **"Deploy"**. Streamlit Cloud instala las dependencias de
`requirements.txt` y arranca la app. La primera vez puede tardar varios
minutos (instala `sentence-transformers`, `langchain`, etc., y luego indexa
los PDF de `know/` desde cero).

> ⚠️ Es normal ver un aviso de **"Your app has been throttled"** durante el
> primer arranque, mientras se generan los embeddings de todos los PDF de
> `know/`. Es temporal y no indica un error — la app sigue funcionando,
> solo más lenta hasta que expire el throttle.

### 5. Evidencia del despliegue

Ver la sección [🌐 Demo pública](#-demo-pública) al inicio de este
documento para el enlace y las capturas.

### Alternativa: despliegue autoalojado con Docker (OCI)

Si en cambio prefieres correr el modelo de forma local con Ollama/Gemma en
tu propia instancia de cómputo (por ejemplo, Oracle Cloud Infrastructure),
las instrucciones completas están en
[`docs/oci_deploy.md`](docs/oci_deploy.md). Esta vía requiere revertir el
cambio de `ChatGoogleGenerativeAI` a `ChatOllama` en `src/agent.py` y
`config.py`, e instalar Ollama en el servidor.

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
`.gitkeep`), para no subir documentos temporales ni la base vectorial
(que se reconstruye automáticamente al iniciar la app). Los PDF de `know/`
sí se versionan, ya que forman parte de la base de conocimiento inicial
que debe quedar disponible apenas se despliegue la app.

---

## ⚠️ Limitaciones y mejoras futuras

- **Recursos limitados en Streamlit Community Cloud** (~1 GB de RAM, la
  app puede "dormir" tras un período de inactividad). Para un uso más
  intensivo en producción, conviene migrar a un plan pagado de Streamlit
  in Snowflake, o al despliegue autoalojado vía Docker/OCI.
- **Dependencia de una API externa (Google Gemini):** el agente ya no
  requiere un servidor propio de LLM, pero sí depende de la disponibilidad
  y límites de tasa (rate limits) de la capa gratuita de Google AI Studio.
- Actualmente el agente usa una sola herramienta (búsqueda en los
  documentos). El diseño con LangChain permite añadir más herramientas en
  el futuro (por ejemplo, consultar una base de datos de ventas o una API
  interna) sin cambiar la interfaz del agente.
- Para documentos con tablas complejas (por ejemplo, reportes financieros),
  se sugiere complementar `PyPDFLoader` con `pandas` para extraer tablas de
  forma más precisa.
- No hay control de acceso ni autenticación en la interfaz de Streamlit;
  para un entorno productivo real se recomendaría agregar login corporativo
  antes de exponer la app públicamente.
