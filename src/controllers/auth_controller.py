# src/controllers/auth_controller.py
from typing import List, Optional, Dict, Any
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import secrets

from src.models.usuario import Usuario

class AuthController:
    """Controller responsável pela autenticação e gestão de sessões."""
    
    def __init__(self):
        self.sessao_atual = None
        self.sessoes_ativas = {}
    
    def login(self, usuario: str, senha: str) -> Optional[Dict]:
        """Autentica um usuário e cria uma sessão."""
        usuario_obj = Usuario.autenticar(usuario, senha)
        if not usuario_obj:
            return None
        
        # Cria token de sessão
        token = secrets.token_hex(32)
        expiracao = datetime.now() + timedelta(hours=8)  # Sessão de 8 horas
        
        sessao = {
            'token': token,
            'usuario': usuario_obj,
            'expiracao': expiracao,
            'data_login': datetime.now()
        }
        
        self.sessoes_ativas[token] = sessao
        self.sessao_atual = sessao
        
        return {
            'token': token,
            'usuario': {
                'id': usuario_obj.id,
                'nome': usuario_obj.nome,
                'usuario': usuario_obj.usuario,
                'nivel_acesso': usuario_obj.nivel_acesso
            },
            'expiracao': expiracao
        }
    
    def logout(self, token: str = None) -> bool:
        """Encerra uma sessão."""
        if token:
            if token in self.sessoes_ativas:
                del self.sessoes_ativas[token]
                return True
            return False
        
        if self.sessao_atual:
            token = self.sessao_atual['token']
            if token in self.sessoes_ativas:
                del self.sessoes_ativas[token]
            self.sessao_atual = None
            return True
        
        return False
    
    def verificar_sessao(self, token: str) -> Optional[Dict]:
        """Verifica se uma sessão é válida."""
        if token not in self.sessoes_ativas:
            return None
        
        sessao = self.sessoes_ativas[token]
        
        # Verifica expiração
        if datetime.now() > sessao['expiracao']:
            del self.sessoes_ativas[token]
            return None
        
        # Renova a expiração
        sessao['expiracao'] = datetime.now() + timedelta(hours=8)
        
        return {
            'usuario': sessao['usuario'],
            'expiracao': sessao['expiracao']
        }
    
    def obter_usuario_logado(self) -> Optional[Usuario]:
        """Retorna o usuário atualmente logado."""
        if not self.sessao_atual:
            return None
        
        if datetime.now() > self.sessao_atual['expiracao']:
            self.logout()
            return None
        
        return self.sessao_atual['usuario']
    
    def usuario_tem_permissao(self, permissao: str = None) -> bool:
        """Verifica se o usuário logado tem permissão."""
        usuario = self.obter_usuario_logado()
        if not usuario:
            return False
        
        if permissao == 'admin':
            return usuario.nivel_acesso == 'admin'
        
        return True  # Permissão básica para todos usuários logados
    
    def alterar_senha(self, senha_atual: str, nova_senha: str) -> bool:
        """Altera a senha do usuário logado."""
        usuario = self.obter_usuario_logado()
        if not usuario:
            return False
        
        if not usuario.verificar_senha(senha_atual):
            return False
        
        usuario.definir_senha(nova_senha)
        usuario.salvar()
        return True
    
    def listar_usuarios(self) -> List[Usuario]:
        """Lista todos os usuários (apenas admin)."""
        if not self.usuario_tem_permissao('admin'):
            raise PermissionError("Apenas administradores podem listar usuários")
        
        return Usuario.listar_todos()
    
    def criar_usuario(self, dados: Dict[str, Any]) -> Usuario:
        """Cria um novo usuário (apenas admin)."""
        if not self.usuario_tem_permissao('admin'):
            raise PermissionError("Apenas administradores podem criar usuários")
        
        if not dados.get('nome') or not dados.get('usuario'):
            raise ValueError("Nome e usuário são obrigatórios")
        
        if Usuario.buscar_por_usuario(dados['usuario']):
            raise ValueError("Usuário já existe")
        
        usuario = Usuario(
            nome=dados['nome'],
            usuario=dados['usuario'],
            nivel_acesso=dados.get('nivel_acesso', 'usuario')
        )
        
        senha = dados.get('senha', '123456')  # Senha padrão
        usuario.definir_senha(senha)
        usuario.salvar()
        
        return usuario
    
    def limpar_sessoes_expiradas(self):
        """Remove sessões expiradas."""
        agora = datetime.now()
        tokens_expirados = []
        
        for token, sessao in self.sessoes_ativas.items():
            if agora > sessao['expiracao']:
                tokens_expirados.append(token)
        
        for token in tokens_expirados:
            del self.sessoes_ativas[token]