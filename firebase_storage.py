"""
Módulo de Armazenamento Firebase
Gerencia a persistência de dados usando Firebase Realtime Database
"""

import os
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv
from typing import Dict, Optional

# Carrega variáveis de ambiente
load_dotenv()

class FirebaseStorage:
    """Gerenciador de armazenamento Firebase"""

    def __init__(self):
        self.initialized = False
        self.db_ref = None
        self._initialize_firebase()

    def _initialize_firebase(self):
        """Inicializa a conexão com Firebase"""
        try:
            # Verifica se já foi inicializado
            if firebase_admin._apps:
                print("✅ Firebase já inicializado")
                self.initialized = True
                self.db_ref = db.reference('/')
                return

            # Pega as credenciais do arquivo JSON
            cred_path = os.getenv('FIREBASE_ADMIN_CREDENTIALS', 'serviceAccountKey.json')
            database_url = os.getenv('FIREBASE_DATABASE_URL')

            if not database_url:
                raise ValueError("❌ FIREBASE_DATABASE_URL não configurada no .env")

            if not os.path.exists(cred_path):
                raise FileNotFoundError(
                    f"❌ Arquivo de credenciais não encontrado: {cred_path}\n"
                    "   Baixe o arquivo no Console do Firebase:\n"
                    "   Configurações do Projeto > Contas de Serviço > Gerar nova chave privada"
                )

            # Inicializa Firebase Admin SDK
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred, {
                'databaseURL': database_url
            })

            self.db_ref = db.reference('/')
            self.initialized = True
            print("✅ Firebase inicializado com sucesso!")

        except Exception as e:
            print(f"⚠️ Erro ao inicializar Firebase: {e}")
            print("   O sistema usará armazenamento local (JSON)")
            self.initialized = False

    def salvar_dados(self, dados: Dict) -> bool:
        """Salva dados no Firebase"""
        if not self.initialized:
            return False

        try:
            self.db_ref.set(dados)
            print("💾 Dados salvos no Firebase")
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar no Firebase: {e}")
            return False

    def carregar_dados(self) -> Optional[Dict]:
        """Carrega dados do Firebase"""
        if not self.initialized:
            return None

        try:
            dados = self.db_ref.get()
            if dados:
                print(f"✅ Dados carregados do Firebase")
                return dados
            else:
                print("📭 Nenhum dado encontrado no Firebase")
                return None
        except Exception as e:
            print(f"❌ Erro ao carregar do Firebase: {e}")
            return None

    def salvar_livros(self, livros: Dict) -> bool:
        """Salva apenas livros no Firebase"""
        if not self.initialized:
            return False

        try:
            self.db_ref.child('livros').set(livros)
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar livros: {e}")
            return False

    def salvar_usuarios(self, usuarios: Dict) -> bool:
        """Salva apenas usuários no Firebase"""
        if not self.initialized:
            return False

        try:
            self.db_ref.child('usuarios').set(usuarios)
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar usuários: {e}")
            return False

    def salvar_emprestimos(self, emprestimos: Dict) -> bool:
        """Salva apenas empréstimos no Firebase"""
        if not self.initialized:
            return False

        try:
            self.db_ref.child('emprestimos').set(emprestimos)
            return True
        except Exception as e:
            print(f"❌ Erro ao salvar empréstimos: {e}")
            return False

    def atualizar_proximo_id(self, proximo_id: int) -> bool:
        """Atualiza o contador de IDs no Firebase"""
        if not self.initialized:
            return False

        try:
            self.db_ref.child('proximo_id').set(proximo_id)
            return True
        except Exception as e:
            print(f"❌ Erro ao atualizar próximo ID: {e}")
            return False
