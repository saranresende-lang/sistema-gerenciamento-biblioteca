import pandas as pd
import requests
import time
import os

# ===== CONFIGURAR DIRETÓRIO =====
caminho = r"c:\Users\saran\OneDrive\Inteligência de Mercado e Análise de Dados\05 Projeto Integrado Síntese - Dados\Gerenciamento_Biblioteca"
os.chdir(caminho)

print("📂 Diretório de trabalho:", os.getcwd())
print("=" * 70)

API_URL = "http://127.0.0.1:5000"

sucessos_livros = 0
erros_livros = 0
sucessos_usuarios = 0
erros_usuarios = 0

# ===== CADASTRAR LIVROS =====
print("📚 CADASTRANDO LIVROS...")
print("-" * 70)

try:
    tabela_livros = pd.read_excel("banco_livros.xlsx")
    total_livros = len(tabela_livros)
    print(f"📖 {total_livros} livros encontrados\n")
    
    for index, linha in tabela_livros.iterrows():
        livro = {
            "titulo": str(linha["Titulo"]),
            "autor": str(linha["Autor"]),
            "ano": int(linha["Ano de Publicacao"]),
            "copias": int(linha["Numero de Copias"])
        }
        
        try:
            response = requests.post(f"{API_URL}/livros", json=livro)
            if response.status_code == 201:
                print(f"✅ [{index+1}/{total_livros}] {livro['titulo']}")
                sucessos_livros += 1
            else:
                print(f"❌ [{index+1}/{total_livros}] ERRO: {livro['titulo']}")
                erros_livros += 1
        except Exception as e:
            print(f"❌ [{index+1}/{total_livros}] FALHA: {livro['titulo']}")
            erros_livros += 1
        
        time.sleep(0.1)
    
    print(f"\n📊 RESULTADO LIVROS: {sucessos_livros} ✅ | {erros_livros} ❌")

except FileNotFoundError:
    print("❌ Arquivo 'banco_livros.xlsx' não encontrado!")
except Exception as e:
    print(f"❌ Erro ao processar livros: {e}")

# ===== CADASTRAR USUÁRIOS =====
print("\n" + "=" * 70)
print("👥 CADASTRANDO USUÁRIOS...")
print("-" * 70)

try:
    tabela_usuarios = pd.read_excel("banco_usuarios.xlsx")
    total_usuarios = len(tabela_usuarios)
    print(f"👤 {total_usuarios} usuários encontrados\n")
    
    for index, linha in tabela_usuarios.iterrows():
        usuario = {
            "nome": str(linha["Nome Completo"]),
            "numero_identificacao": str(linha["Numero de Identificacao"]),
            "contato": str(linha["Contato (Email/Telefone)"])
        }
        
        try:
            response = requests.post(f"{API_URL}/usuarios", json=usuario)
            if response.status_code == 201:
                print(f"✅ [{index+1}/{total_usuarios}] {usuario['nome']}")
                sucessos_usuarios += 1
            else:
                print(f"❌ [{index+1}/{total_usuarios}] ERRO: {usuario['nome']}")
                erros_usuarios += 1
        except Exception as e:
            print(f"❌ [{index+1}/{total_usuarios}] FALHA: {usuario['nome']}")
            erros_usuarios += 1
        
        time.sleep(0.1)
    
    print(f"\n📊 RESULTADO USUÁRIOS: {sucessos_usuarios} ✅ | {erros_usuarios} ❌")

except FileNotFoundError:
    print("❌ Arquivo 'banco_usuarios.xlsx' não encontrado!")
except Exception as e:
    print(f"❌ Erro ao processar usuários: {e}")

# ===== RESUMO FINAL =====
print("\n" + "=" * 70)
print("✅ AUTOMAÇÃO CONCLUÍDA!")
print("=" * 70)
print(f"📚 Livros cadastrados: {sucessos_livros}")
print(f"👥 Usuários cadastrados: {sucessos_usuarios}")
print(f"\n🌐 Acesse: sistema_gerenciamento_biblioteca.html")
print("   (Abra o arquivo HTML diretamente no navegador)")
print("=" * 70)