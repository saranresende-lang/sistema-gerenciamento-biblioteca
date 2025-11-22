from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
import os
from dotenv import load_dotenv
from firebase_storage import FirebaseStorage

# Carrega variáveis de ambiente
load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# ---- Classes do Sistema ----
class Livro:
    def __init__(self, id: int, titulo: str, autor: str, ano_publicacao: int, copias_total: int):
        self.id = id
        self.titulo = titulo
        self.autor = autor
        self.ano_publicacao = ano_publicacao
        self.copias_total = copias_total
        self.copias_disponiveis = copias_total

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'titulo': self.titulo,
            'autor': self.autor,
            'ano': self.ano_publicacao,
            'copias_total': self.copias_total,
            'copias_disponiveis': self.copias_disponiveis
        }

class Usuario:
    def __init__(self, id: int, nome: str, numero_identificacao: str, contato: str):
        self.id = id
        self.nome = nome
        self.numero_identificacao = numero_identificacao
        self.contato = contato
        self.livros_emprestados: List[int] = []

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'nome': self.nome,
            'numero_identificacao': self.numero_identificacao,
            'contato': self.contato,
            'livros_emprestados': self.livros_emprestados
        }

class Emprestimo:
    def __init__(self, id: int, livro_id: int, usuario_id: int):
        self.id = id
        self.livro_id = livro_id
        self.usuario_id = usuario_id
        self.data_emprestimo = datetime.now()
        self.data_prevista_devolucao = self.data_emprestimo + timedelta(days=14)
        self.data_devolucao: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'livro_id': self.livro_id,
            'usuario_id': self.usuario_id,
            'data_emprestimo': self.data_emprestimo.isoformat(),
            'data_prevista_devolucao': self.data_prevista_devolucao.isoformat(),
            'data_devolucao': self.data_devolucao.isoformat() if self.data_devolucao else None,
            'esta_atrasado': self.esta_atrasado()
        }

    def esta_atrasado(self) -> bool:
        return datetime.now() > self.data_prevista_devolucao if not self.data_devolucao else False

class SistemaBiblioteca:
    def __init__(self):
        self.livros: Dict[int, Livro] = {}
        self.usuarios: Dict[int, Usuario] = {}
        self.emprestimos: Dict[int, Emprestimo] = {}
        self.proximo_id = 1
        self.arquivo_dados = 'biblioteca_dados.json'

        # Determina tipo de armazenamento
        self.storage_type = os.getenv('STORAGE_TYPE', 'local').lower()
        self.firebase = None

        if self.storage_type == 'firebase':
            print("🔥 Modo: FIREBASE")
            self.firebase = FirebaseStorage()
            if not self.firebase.initialized:
                print("⚠️ Firebase falhou - usando armazenamento local")
                self.storage_type = 'local'
        else:
            print("💾 Modo: ARMAZENAMENTO LOCAL")

        self.carregar_dados()

    def salvar_dados(self):
        """Salva todos os dados - Firebase ou JSON local"""
        dados = {
            'livros': {id: livro.to_dict() for id, livro in self.livros.items()},
            'usuarios': {id: usuario.to_dict() for id, usuario in self.usuarios.items()},
            'emprestimos': {
                id: {
                    **emp.to_dict(),
                    'data_emprestimo': emp.data_emprestimo.isoformat(),
                    'data_prevista_devolucao': emp.data_prevista_devolucao.isoformat(),
                    'data_devolucao': emp.data_devolucao.isoformat() if emp.data_devolucao else None
                }
                for id, emp in self.emprestimos.items()
            },
            'proximo_id': self.proximo_id
        }

        # Tenta salvar no Firebase primeiro
        if self.storage_type == 'firebase' and self.firebase:
            if self.firebase.salvar_dados(dados):
                return

        # Fallback: salva localmente
        with open(self.arquivo_dados, 'w', encoding='utf-8') as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        print(f"💾 Dados salvos em {self.arquivo_dados}")

    def carregar_dados(self):
        """Carrega dados do Firebase ou JSON local"""
        dados = None

        # Tenta carregar do Firebase primeiro
        if self.storage_type == 'firebase' and self.firebase:
            dados = self.firebase.carregar_dados()

        # Se Firebase falhou ou está em modo local, carrega do arquivo
        if dados is None:
            if not os.path.exists(self.arquivo_dados):
                print("📚 Primeira execução - criando dados de exemplo...")
                self.criar_dados_exemplo()
                self.salvar_dados()
                return

            try:
                with open(self.arquivo_dados, 'r', encoding='utf-8') as f:
                    dados = json.load(f)
            except Exception as e:
                print(f"⚠️ Erro ao carregar dados locais: {e}")
                print("📚 Criando dados de exemplo...")
                self.criar_dados_exemplo()
                self.salvar_dados()
                return

        # Reconstrói os objetos a partir dos dados
        if dados:
            self._reconstruir_objetos(dados)

    def _reconstruir_objetos(self, dados: dict):
        """Reconstrói objetos a partir dos dados carregados"""
        # Reconstrói livros
        for id_str, livro_data in dados.get('livros', {}).items():
            livro = Livro(
                id=int(id_str),
                titulo=livro_data['titulo'],
                autor=livro_data['autor'],
                ano_publicacao=livro_data['ano'],
                copias_total=livro_data['copias_total']
            )
            livro.copias_disponiveis = livro_data['copias_disponiveis']
            self.livros[int(id_str)] = livro

        # Reconstrói usuários
        for id_str, usuario_data in dados.get('usuarios', {}).items():
            usuario = Usuario(
                id=int(id_str),
                nome=usuario_data['nome'],
                numero_identificacao=usuario_data['numero_identificacao'],
                contato=usuario_data['contato']
            )
            usuario.livros_emprestados = usuario_data.get('livros_emprestados', [])
            self.usuarios[int(id_str)] = usuario

        # Reconstrói empréstimos
        for id_str, emp_data in dados.get('emprestimos', {}).items():
            emprestimo = Emprestimo(
                id=int(id_str),
                livro_id=emp_data['livro_id'],
                usuario_id=emp_data['usuario_id']
            )
            emprestimo.data_emprestimo = datetime.fromisoformat(emp_data['data_emprestimo'])
            emprestimo.data_prevista_devolucao = datetime.fromisoformat(emp_data['data_prevista_devolucao'])
            if emp_data.get('data_devolucao'):
                emprestimo.data_devolucao = datetime.fromisoformat(emp_data['data_devolucao'])
            self.emprestimos[int(id_str)] = emprestimo

        self.proximo_id = dados.get('proximo_id', 1)

        storage_info = "Firebase" if self.storage_type == 'firebase' else "local"
        print(f"✅ Dados carregados ({storage_info}): {len(self.livros)} livros, {len(self.usuarios)} usuários")

    def criar_dados_exemplo(self):
        """Criar dados de exemplo para teste"""
        print("📚 Criando dados de exemplo...")

        livros_exemplo = [
            {"titulo": "1984", "autor": "George Orwell", "ano": 1949, "copias": 3},
            {"titulo": "Dom Casmurro", "autor": "Machado de Assis", "ano": 1899, "copias": 2},
            {"titulo": "O Senhor dos Anéis", "autor": "J.R.R. Tolkien", "ano": 1954, "copias": 5},
            {"titulo": "Python Fluente", "autor": "Luciano Ramalho", "ano": 2015, "copias": 4}
        ]

        for livro_data in livros_exemplo:
            livro = Livro(self.proximo_id, livro_data["titulo"], livro_data["autor"],
                         livro_data["ano"], livro_data["copias"])
            self.livros[self.proximo_id] = livro
            self.proximo_id += 1

        usuarios_exemplo = [
            {"nome": "Ana Silva", "numero_identificacao": "123.456.789-00", "contato": "ana@email.com"},
            {"nome": "Carlos Santos", "numero_identificacao": "987.654.321-00", "contato": "carlos@email.com"},
            {"nome": "Maria Oliveira", "numero_identificacao": "456.789.123-00", "contato": "maria@email.com"}
        ]

        for usuario_data in usuarios_exemplo:
            usuario = Usuario(self.proximo_id, usuario_data["nome"],
                            usuario_data["numero_identificacao"], usuario_data["contato"])
            self.usuarios[self.proximo_id] = usuario
            self.proximo_id += 1

        print(f"✅ Sistema iniciado com {len(self.livros)} livros e {len(self.usuarios)} usuários!")

    def adicionar_livro(self, titulo: str, autor: str, ano: int, copias: int) -> Livro:
        livro = Livro(self.proximo_id, titulo, autor, ano, copias)
        self.livros[self.proximo_id] = livro
        self.proximo_id += 1
        self.salvar_dados()
        return livro

    def adicionar_usuario(self, nome: str, numero_identificacao: str, contato: str) -> Usuario:
        usuario = Usuario(self.proximo_id, nome, numero_identificacao, contato)
        self.usuarios[self.proximo_id] = usuario
        self.proximo_id += 1
        self.salvar_dados()
        return usuario

    def realizar_emprestimo(self, livro_id: int, usuario_id: int) -> Emprestimo:
        livro = self.livros.get(livro_id)
        usuario = self.usuarios.get(usuario_id)

        if not livro:
            raise ValueError("Livro não encontrado")
        if not usuario:
            raise ValueError("Usuário não encontrado")
        if livro.copias_disponiveis <= 0:
            raise ValueError("Livro indisponível para empréstimo")

        livro.copias_disponiveis -= 1
        usuario.livros_emprestados.append(livro_id)
        emprestimo = Emprestimo(self.proximo_id, livro_id, usuario_id)
        self.emprestimos[self.proximo_id] = emprestimo
        self.proximo_id += 1
        self.salvar_dados()
        return emprestimo

    def devolver_livro(self, emprestimo_id: int) -> bool:
        emprestimo = self.emprestimos.get(emprestimo_id)
        if not emprestimo or emprestimo.data_devolucao:
            return False

        emprestimo.data_devolucao = datetime.now()
        livro = self.livros.get(emprestimo.livro_id)
        usuario = self.usuarios.get(emprestimo.usuario_id)

        if livro:
            livro.copias_disponiveis += 1
        if usuario and emprestimo.livro_id in usuario.livros_emprestados:
            usuario.livros_emprestados.remove(emprestimo.livro_id)

        self.salvar_dados()
        return True

    def buscar_livros(self, termo: str = "", tipo: str = "titulo") -> List[Livro]:
        if not termo:
            return list(self.livros.values())

        resultados = []
        termo_lower = termo.lower()

        for livro in self.livros.values():
            if tipo == "titulo" and termo_lower in livro.titulo.lower():
                resultados.append(livro)
            elif tipo == "autor" and termo_lower in livro.autor.lower():
                resultados.append(livro)
            elif tipo == "ano":
                try:
                    if livro.ano_publicacao == int(termo):
                        resultados.append(livro)
                except ValueError:
                    pass

        return resultados

    def relatorio_livros_disponiveis(self) -> List[Livro]:
        return [livro for livro in self.livros.values() if livro.copias_disponiveis > 0]

    def relatorio_emprestimos_ativos(self) -> List[dict]:
        emprestimos_ativos = []
        for emprestimo in self.emprestimos.values():
            if not emprestimo.data_devolucao:
                livro = self.livros.get(emprestimo.livro_id)
                usuario = self.usuarios.get(emprestimo.usuario_id)
                emprestimos_ativos.append({
                    'emprestimo': emprestimo.to_dict(),
                    'livro': livro.titulo if livro else 'Desconhecido',
                    'usuario': usuario.nome if usuario else 'Desconhecido',
                    'atrasado': emprestimo.esta_atrasado()
                })
        return emprestimos_ativos

    def relatorio_emprestimos_atrasados(self) -> List[dict]:
        return [emp for emp in self.relatorio_emprestimos_ativos() if emp['atrasado']]

sistema = SistemaBiblioteca()

# ===== ROTAS =====
@app.route("/", methods=["GET"])
def home():
    storage_info = "Firebase ☁️" if sistema.storage_type == 'firebase' else "Local 💾"
    return jsonify({
        "message": "Sistema de Biblioteca - API Funcionando",
        "storage": storage_info,
        "livros_cadastrados": len(sistema.livros),
        "usuarios_cadastrados": len(sistema.usuarios),
        "emprestimos_ativos": len([e for e in sistema.emprestimos.values() if not e.data_devolucao])
    })

@app.route("/livros", methods=["GET"])
def listar_livros():
    return jsonify([livro.to_dict() for livro in sistema.livros.values()])

@app.route("/livros", methods=["POST"])
def adicionar_livro():
    dados = request.json
    try:
        livro = sistema.adicionar_livro(
            titulo=dados["titulo"],
            autor=dados["autor"],
            ano=dados["ano"],
            copias=dados["copias"]
        )
        return jsonify(livro.to_dict()), 201
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/livros/buscar", methods=["GET"])
def buscar_livros():
    termo = request.args.get('termo', '')
    tipo = request.args.get('tipo', 'titulo')
    resultados = sistema.buscar_livros(termo, tipo)
    return jsonify([livro.to_dict() for livro in resultados])

@app.route("/usuarios", methods=["GET"])
def listar_usuarios():
    return jsonify([usuario.to_dict() for usuario in sistema.usuarios.values()])

@app.route("/usuarios", methods=["POST"])
def adicionar_usuario():
    dados = request.json
    try:
        usuario = sistema.adicionar_usuario(
            nome=dados["nome"],
            numero_identificacao=dados["numero_identificacao"],
            contato=dados["contato"]
        )
        return jsonify(usuario.to_dict()), 201
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/usuarios/<int:usuario_id>", methods=["GET"])
def obter_usuario(usuario_id):
    usuario = sistema.usuarios.get(usuario_id)
    if usuario:
        return jsonify(usuario.to_dict())
    return jsonify({"erro": "Usuário não encontrado"}), 404

@app.route("/emprestimos", methods=["GET"])
def listar_emprestimos():
    emprestimos_ativos = [emp.to_dict() for emp in sistema.emprestimos.values() if not emp.data_devolucao]
    return jsonify(emprestimos_ativos)

@app.route("/emprestimos", methods=["POST"])
def criar_emprestimo():
    dados = request.json
    try:
        emprestimo = sistema.realizar_emprestimo(
            livro_id=dados["livro_id"],
            usuario_id=dados["usuario_id"]
        )
        return jsonify(emprestimo.to_dict()), 201
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/emprestimos/<int:emprestimo_id>/devolver", methods=["POST"])
def devolver_livro(emprestimo_id):
    try:
        sucesso = sistema.devolver_livro(emprestimo_id)
        if sucesso:
            return jsonify({"message": "Livro devolvido com sucesso"})
        else:
            return jsonify({"erro": "Empréstimo não encontrado ou já devolvido"}), 404
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/relatorios/disponiveis", methods=["GET"])
def relatorio_disponiveis():
    livros_disponiveis = sistema.relatorio_livros_disponiveis()
    return jsonify([livro.to_dict() for livro in livros_disponiveis])

@app.route("/relatorios/emprestados", methods=["GET"])
def relatorio_emprestados():
    emprestimos_ativos = sistema.relatorio_emprestimos_ativos()
    return jsonify(emprestimos_ativos)

@app.route("/relatorios/atrasados", methods=["GET"])
def relatorio_atrasados():
    emprestimos_atrasados = sistema.relatorio_emprestimos_atrasados()
    return jsonify(emprestimos_atrasados)

@app.route("/relatorios/usuarios", methods=["GET"])
def relatorio_usuarios():
    return jsonify([usuario.to_dict() for usuario in sistema.usuarios.values()])

@app.route("/relatorios/estatisticas", methods=["GET"])
def relatorio_estatisticas():
    total_livros = len(sistema.livros)
    total_usuarios = len(sistema.usuarios)
    total_emprestimos = len(sistema.emprestimos)
    emprestimos_ativos = len([e for e in sistema.emprestimos.values() if not e.data_devolucao])
    emprestimos_atrasados = len(sistema.relatorio_emprestimos_atrasados())
    livros_disponiveis = len(sistema.relatorio_livros_disponiveis())

    return jsonify({
        "total_livros": total_livros,
        "total_usuarios": total_usuarios,
        "total_emprestimos": total_emprestimos,
        "emprestimos_ativos": emprestimos_ativos,
        "emprestimos_atrasados": emprestimos_atrasados,
        "livros_disponiveis": livros_disponiveis,
        "taxa_utilizacao": round((emprestimos_ativos / total_livros * 100), 2) if total_livros > 0 else 0,
        "storage_type": sistema.storage_type
    })

@app.route("/test", methods=["GET"])
def teste_sistema():
    try:
        livros_count = len(sistema.livros)
        usuarios_count = len(sistema.usuarios)
        emprestimos_count = len(sistema.emprestimos)

        return jsonify({
            "status": "success",
            "message": "Sistema funcionando corretamente",
            "storage": sistema.storage_type,
            "dados": {
                "livros": livros_count,
                "usuarios": usuarios_count,
                "emprestimos": emprestimos_count
            }
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Erro no sistema: {str(e)}"
        }), 500

from flask import send_file

@app.route("/interface")
def interface():
    return send_file('sistema_gerenciamento_biblioteca.html')


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 SISTEMA DE BIBLIOTECA - Sara Resende")
    print("=" * 60)
    print("📚 Funcionalidades:")
    print("   ✅ Gestão Completa de Livros")
    print("   ✅ Gestão de Usuários")
    print("   ✅ Sistema de Empréstimos e Devoluções")
    print("   ✅ Relatórios Detalhados")
    print("   ✅ Busca Avançada")

    if sistema.storage_type == 'firebase':
        print("   ✅ Armazenamento em Nuvem (Firebase) ☁️")
    else:
        print("   ✅ Persistência de Dados (JSON Local) 💾")

    print("   ✅ Modelagem Normalizada (3FN)")
    print()
    print("🌐 Acesso:")
    print("   • API REST: http://127.0.0.1:5000")
    print("   • Interface: Abra o HTML no navegador")
    print("   • Teste: http://127.0.0.1:5000/test")
    print()

    if sistema.storage_type == 'firebase':
        print("💾 Armazenamento: Firebase Realtime Database")
    else:
        print("💾 Armazenamento: biblioteca_dados.json")

    print("📊 Arquitetura: Camadas (Dados + Lógica + Apresentação)")
    print("=" * 60)
    app.run(debug=True, port=5000)
