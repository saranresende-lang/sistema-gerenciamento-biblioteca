import requests

API_URL = "http://127.0.0.1:5000"

print("🔍 Testando conexão...")

try:
    response = requests.get(f"{API_URL}/test")
    print(f"✅ API funcionando!")
    print(response.json())
except Exception as e:
    print(f"❌ Erro: {e}")

print("\n🔍 Testando cadastro de livro...")

livro = {
    "titulo": "Teste",
    "autor": "Autor Teste",
    "ano": 2024,
    "copias": 1
}

try:
    response = requests.post(f"{API_URL}/livros", json=livro)
    print(f"Status: {response.status_code}")
    print(f"Resposta: {response.json()}")
except Exception as e:
    print(f"❌ Erro: {e}")