from google import genai
from src import config

client = genai.Client(api_key=config.GOOGLE_API_KEY)

print("TODOS los modelos disponibles:\n")
todos = list(client.models.list())
print(f"Total de modelos encontrados: {len(todos)}\n")

for modelo in todos:
    metodos = getattr(modelo, "supported_actions", None) or []
    print(f"- {modelo.name} | métodos: {metodos}")

print("\n" + "=" * 60)
print("Modelos que SÍ soportan generateContent (los que sirven para chat):")
print("=" * 60)
for modelo in todos:
    metodos = getattr(modelo, "supported_actions", None) or []
    if "generateContent" in metodos:
        print(f"- {modelo.name}")