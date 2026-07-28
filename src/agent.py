"""
agent.py
--------
Segunda parte del reto: el agente de IA que responde preguntas en lenguaje
natural sobre los documentos cargados (políticas internas, reembolsos,
garantías, FAQ, guías de tiempos, programa de afiliados, etc.).

Arquitectura (RAG = Retrieval-Augmented Generation):

    Pregunta del usuario
            │
            ▼
    Buscar fragmentos relevantes en Chroma (retriever)
            │
            ▼
    Armar un prompt con la pregunta + los fragmentos encontrados
            │
            ▼
    Gemma (LLM, servido localmente vía Ollama) genera la respuesta
            │
            ▼
    Respuesta en lenguaje natural + fuentes citadas (archivo y página)

El componente se expone como una "herramienta" (Tool) de LangChain para que,
si en el futuro se agregan más fuentes de datos (otra base de datos, una
API interna, etc.), el mismo agente pueda decidir cuál usar. Hoy cuenta con
una sola herramienta: buscar en los documentos de la empresa.
"""

from typing import List, Tuple

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document

from src import config
from src.ingest import cargar_vectorstore_existente

PLANTILLA_PROMPT = """Eres el asistente virtual interno de Bimbambuy.
Tu trabajo es responder preguntas de las personas colaboradoras usando
ÚNICAMENTE la información de los documentos internos que se te entregan
como contexto (políticas, manuales, informes, FAQ, guías de tiempos, etc.).

Reglas:
- Responde siempre en español, de forma clara, directa y profesional.
- Si la pregunta usa un término distinto al de los documentos (por ejemplo,
  "reembolso" en vez de "retracto" o "cambio"), relaciona el concepto con las
  categorías equivalentes que sí aparezcan en el contexto antes de concluir
  que no hay información.
- Combina información de varios fragmentos si es necesario para responder
  de forma completa.
- Si después de intentar relacionar conceptos la respuesta definitivamente
  no está en el contexto entregado, dilo honestamente:
  "No encontré esa información en los documentos cargados." No inventes datos.
- Si la pregunta es ambigua, responde con la interpretación más razonable
  y menciona brevemente el supuesto que hiciste.
- Cuando sea útil, menciona de qué documento (archivo) sale la información.

Contexto recuperado de los documentos:
{contexto}

Pregunta de la persona colaboradora:
{pregunta}

Respuesta:"""

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("human", PLANTILLA_PROMPT),
    ]
)


def _formatear_contexto(documentos: List[Document]) -> str:
    """Convierte los fragmentos recuperados en un bloque de texto legible,
    citando el archivo y la página de origen de cada fragmento."""
    bloques = []
    for i, doc in enumerate(documentos, start=1):
        fuente = doc.metadata.get("fuente", "documento desconocido")
        pagina = doc.metadata.get("page", "?")
        bloques.append(
            f"[Fragmento {i} | archivo: {fuente} | página: {pagina}]\n{doc.page_content}"
        )
    return "\n\n".join(bloques) if bloques else "No se encontraron fragmentos relevantes."


class BimbambuyAgent:
    """
    Agente de preguntas y respuestas sobre los documentos internos de
    Bimbambuy. Encapsula el retriever (búsqueda) y el LLM (generación)
    en una sola interfaz simple: agent.preguntar("...").
    """

    def __init__(self, vectorstore=None):
        # Si ya se tiene un vectorstore cargado (por ejemplo, cacheado en la
        # sesión de Streamlit), se reutiliza en vez de volver a abrirlo.
        self.vectorstore = vectorstore if vectorstore is not None else cargar_vectorstore_existente()
        self.retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": config.TOP_K_RESULTS}
        )
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=0.1,
        )
        self.chain = PROMPT | self.llm | StrOutputParser()

    def preguntar(self, pregunta: str) -> Tuple[str, List[Document]]:
        """
        Recibe una pregunta en lenguaje natural y devuelve:
          - la respuesta generada por Gemma
          - la lista de fragmentos (Document) usados como fuente,
            para poder mostrar transparencia sobre de dónde salió la info.
        """
        documentos_relevantes = self.retriever.invoke(pregunta)
        contexto = _formatear_contexto(documentos_relevantes)
        respuesta = self.chain.invoke({"pregunta": pregunta, "contexto": contexto})
        return respuesta, documentos_relevantes


def construir_agente() -> BimbambuyAgent:
    """Función de conveniencia usada por app.py."""
    return BimbambuyAgent()


if __name__ == "__main__":
    # Prueba rápida por consola: python src/agent.py
    agente = construir_agente()
    print("Agente Bimbambuy listo. Escribe 'salir' para terminar.\n")
    while True:
        pregunta = input("Pregunta: ")
        if pregunta.strip().lower() in {"salir", "exit", "quit"}:
            break
        respuesta, fuentes = agente.preguntar(pregunta)
        print(f"\nRespuesta: {respuesta}\n")
        print("Fuentes consultadas:")
        for doc in fuentes:
            print(f" - {doc.metadata.get('fuente')} (página {doc.metadata.get('page')})")
        print()
