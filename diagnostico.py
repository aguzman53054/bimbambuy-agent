from src.agent import PROMPT, _formatear_contexto, construir_agente
from src.ingest import cargar_vectorstore_existente
from src import config

pregunta = "¿Cuánto tiempo tengo para solicitar un reembolso?"  # ajusta si quieres otra

vs = cargar_vectorstore_existente()
retriever = vs.as_retriever(search_kwargs={"k": config.TOP_K_RESULTS})
docs = retriever.invoke(pregunta)
contexto = _formatear_contexto(docs)

prompt_final = PROMPT.invoke({"pregunta": pregunta, "contexto": contexto})

print("=" * 80)
print("PROMPT FINAL QUE SE ENVÍA AL MODELO:")
print("=" * 80)
for mensaje in prompt_final.to_messages():
    print(f"\n[ROL: {mensaje.type}]")
    print(mensaje.content)
print("=" * 80)

print("\n\nAhora probando el agente completo...\n")
agente = construir_agente()
respuesta, fuentes = agente.preguntar(pregunta)
print("RESPUESTA DEL AGENTE:")
print(respuesta)