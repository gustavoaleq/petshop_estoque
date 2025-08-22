# src/models/usuario.py
from dataclasses import dataclass
from typing import List, Optional
import sqlite3
import hashlib
import secrets

from src.database.database import Database

@dataclass
class Usuario:
    """Classe que representa a entidade Usuario do sistema."""
    id: Optional[int] = None
    nome: str = ""
    usuario: str = ""
    senha_hash: str = ""
    nivel_acesso: str = "usuario"  # 'admin' ou 'usuario'
    salt: str = ""

    def definir_senha(self, senha: str) -> None:
        """Define uma nova senha com hash seguro."""
        if not senha:
            raise ValueError("Senha não pode estar vazia!")
        
        if len(senha) < 4:
            raise ValueError("Senha muito curta! Mínimo 4 caracteres.")
        
        # Gera um salt aleatório
        self.salt = secrets.token_hex(16)
        # Cria o hash da senha + salt
        self.senha_hash = self._hash_senha(senha, self.salt)

    def verificar_senha(self, senha: str) -> bool:
        """Verifica se a senha fornecida está correta."""
        if not self.senha_hash or not self.salt:
            return False
        
        return self.senha_hash == self._hash_senha(senha, self.salt)

    def _hash_senha(self, senha: str, salt: str) -> str:
        """Gera o hash SHA-256 da senha + salt."""
        return hashlib.sha256((senha + salt).encode()).hexdigest()

    def salvar(self) -> None:
        """Salva o usuário no banco de dados."""
        self._validar()
        
        if self.id is None:
            query = """
                INSERT INTO usuarios (nome, usuario, senha_hash, nivel_acesso, salt)
                VALUES (?, ?, ?, ?, ?)
            """
            params = (self.nome, self.usuario, self.senha_hash, self.nivel_acesso, self.salt)
        else:
            query = """
                UPDATE usuarios 
                SET nome = ?, usuario = ?, senha_hash = ?, nivel_acesso = ?, salt = ?
                WHERE id = ?
            """
            params = (self.nome, self.usuario, self.senha_hash, self.nivel_acesso, self.salt, self.id)
        
        try:
            with Database() as cursor:
                cursor.execute(query, params)
                if self.id is None:
                    self.id = cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Já existe um usuário com este nome de usuário!")

    def _validar(self) -> None:
        """Valida os dados do usuário antes de salvar."""
        if not self.nome.strip():
            raise ValueError("Nome do usuário é obrigatório!")
        
        if not self.usuario.strip():
            raise ValueError("Nome de usuário é obrigatório!")
        
        if not self.senha_hash:
            raise ValueError("Senha não foi definida!")
        
        if self.nivel_acesso not in ['admin', 'usuario']:
            raise ValueError("Nível de acesso inválido!")

    @classmethod
    def buscar_por_id(cls, id: int) -> Optional['Usuario']:
        """Busca um usuário pelo ID."""
        query = "SELECT * FROM usuarios WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def buscar_por_usuario(cls, usuario: str) -> Optional['Usuario']:
        """Busca um usuário pelo nome de usuário."""
        query = "SELECT * FROM usuarios WHERE usuario = ?"
        with Database() as cursor:
            cursor.execute(query, (usuario,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def autenticar(cls, usuario: str, senha: str) -> Optional['Usuario']:
        """Autentica um usuário com nome de usuário e senha."""
        usuario_obj = cls.buscar_por_usuario(usuario)
        if usuario_obj and usuario_obj.verificar_senha(senha):
            return usuario_obj
        return None

    @classmethod
    def listar_todos(cls) -> List['Usuario']:
        """Lista todos os usuários."""
        query = "SELECT * FROM usuarios ORDER BY nome"
        with Database() as cursor:
            cursor.execute(query)
            return [cls._row_para_objeto(row) for row in cursor.fetchall()]

    @classmethod
    def _row_para_objeto(cls, row) -> 'Usuario':
        """Converte uma linha do banco em um objeto Usuario."""
        return cls(
            id=row['id'],
            nome=row['nome'],
            usuario=row['usuario'],
            senha_hash=row['senha_hash'],
            nivel_acesso=row['nivel_acesso'],
            salt=row['salt']
        )

    def tem_permissao_admin(self) -> bool:
        """Verifica se o usuário tem permissões de administrador."""
        return self.nivel_acesso == 'admin'

    def __str__(self) -> str:
        return f"{self.nome} ({self.usuario}) - {self.nivel_acesso}" 