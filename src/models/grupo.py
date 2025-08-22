# src/models/grupo.py
from dataclasses import dataclass
from typing import List, Optional
import sqlite3

from src.database.database import Database

@dataclass
class Grupo:
    """Classe que representa a entidade Grupo/Categoria de produtos."""
    id: Optional[int] = None
    nome: str = ""
    descricao: str = ""

    def salvar(self) -> None:
        """Salva o grupo no banco de dados."""
        self._validar()
        
        if self.id is None:
            query = "INSERT INTO grupos (nome, descricao) VALUES (?, ?)"
            params = (self.nome, self.descricao)
        else:
            query = "UPDATE grupos SET nome = ?, descricao = ? WHERE id = ?"
            params = (self.nome, self.descricao, self.id)
        
        try:
            with Database() as cursor:
                cursor.execute(query, params)
                if self.id is None:
                    self.id = cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Já existe um grupo com este nome!")

    def _validar(self) -> None:
        """Valida os dados do grupo antes de salvar."""
        if not self.nome.strip():
            raise ValueError("Nome do grupo é obrigatório!")
        
        if len(self.nome) > 50:
            raise ValueError("Nome do grupo muito longo! Máximo 50 caracteres.")

    @classmethod
    def buscar_por_id(cls, id: int) -> Optional['Grupo']:
        """Busca um grupo pelo ID."""
        query = "SELECT * FROM grupos WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def buscar_por_nome(cls, nome: str) -> Optional['Grupo']:
        """Busca um grupo pelo nome exato."""
        query = "SELECT * FROM grupos WHERE nome = ?"
        with Database() as cursor:
            cursor.execute(query, (nome,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def listar_todos(cls) -> List['Grupo']:
        """Lista todos os grupos em ordem alfabética."""
        query = "SELECT * FROM grupos ORDER BY nome"
        with Database() as cursor:
            cursor.execute(query)
            return [cls._row_para_objeto(row) for row in cursor.fetchall()]

    @classmethod
    def _row_para_objeto(cls, row) -> 'Grupo':
        """Converte uma linha do banco em um objeto Grupo."""
        return cls(
            id=row['id'],
            nome=row['nome'],
            descricao=row['descricao'] or ""
        )

    def contar_produtos(self) -> int:
        """Retorna quantos produtos pertencem a este grupo."""
        if self.id is None:
            return 0
            
        query = "SELECT COUNT(*) as total FROM produtos WHERE grupo_id = ?"
        with Database() as cursor:
            cursor.execute(query, (self.id,))
            return cursor.fetchone()['total']

    def excluir(self) -> bool:
        """Exclui o grupo se não houver produtos vinculados."""
        if self.id is None:
            return False
            
        if self.contar_produtos() > 0:
            raise ValueError("Não é possível excluir grupo com produtos vinculados!")
        
        query = "DELETE FROM grupos WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (self.id,))
            return cursor.rowcount > 0

    def __str__(self) -> str:
        return self.nome