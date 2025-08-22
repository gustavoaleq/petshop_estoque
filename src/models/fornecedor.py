from src.database.database import Database
from dataclasses import dataclass
from typing import List, Optional
import sqlite3

# Vamos usar dataclass para representar nossos modelos de forma clean
@dataclass
class Fornecedor:
    """Classe que representa a entidade Fornecedor."""
    id: Optional[int] = None
    razao_social: str = ""
    nome_fantasia: str = ""
    tipo_inscricao: str = "CNPJ"  # Valor padrão
    inscricao: str = ""
    ativo: int = 1
    cep: str = ""
    endereco: str = ""
    bairro: str = ""
    cidade: str = ""
    uf: str = ""
    telefone: str = ""
    email: str = ""
    contato: str = ""
    observacao: str = ""
    metodo_pagamento: str = ""
    dias_pagamento: int = 0

    def salvar(self) -> None:
        """Salva o fornecedor no banco de dados (insert ou update)."""
        # Validação básica
        if not self.razao_social or not self.inscricao:
            raise ValueError("Razão social e inscrição são obrigatórios!")
        
        if self.id is None:
            # INSERT - Novo fornecedor
            query = """
                INSERT INTO fornecedores 
                (razao_social, nome_fantasia, tipo_inscricao, inscricao, ativo, cep, 
                 endereco, bairro, cidade, uf, telefone, email, contato, observacao, 
                 metodo_pagamento, dias_pagamento)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.razao_social, self.nome_fantasia, self.tipo_inscricao, self.inscricao,
                self.ativo, self.cep, self.endereco, self.bairro, self.cidade, self.uf,
                self.telefone, self.email, self.contato, self.observacao,
                self.metodo_pagamento, self.dias_pagamento
            )
        else:
            # UPDATE - Fornecedor existente
            query = """
                UPDATE fornecedores SET
                razao_social=?, nome_fantasia=?, tipo_inscricao=?, inscricao=?, ativo=?,
                cep=?, endereco=?, bairro=?, cidade=?, uf=?, telefone=?, email=?,
                contato=?, observacao=?, metodo_pagamento=?, dias_pagamento=?
                WHERE id=?
            """
            params = (
                self.razao_social, self.nome_fantasia, self.tipo_inscricao, self.inscricao,
                self.ativo, self.cep, self.endereco, self.bairro, self.cidade, self.uf,
                self.telefone, self.email, self.contato, self.observacao,
                self.metodo_pagamento, self.dias_pagamento, self.id
            )
        
        try:
            with Database() as cursor:
                cursor.execute(query, params)
                # Se foi um INSERT, pega o ID gerado
                if self.id is None:
                    self.id = cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Já existe um fornecedor com esta inscrição!")

    @classmethod
    def buscar_por_id(cls, id: int) -> Optional['Fornecedor']:
        """Busca um fornecedor pelo ID."""
        query = "SELECT * FROM fornecedores WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def listar_todos(cls, ativo: bool = True) -> List['Fornecedor']:
        """Lista todos os fornecedores, filtrando por status ativo/inativo."""
        query = "SELECT * FROM fornecedores"
        params = ()
        if ativo:
            query += " WHERE ativo = 1"
        query += " ORDER BY razao_social"
        
        with Database() as cursor:
            cursor.execute(query, params)
            return [cls._row_para_objeto(row) for row in cursor.fetchall()]

    @classmethod
    def _row_para_objeto(cls, row) -> 'Fornecedor':
        """Converte uma linha do banco em um objeto Fornecedor."""
        return cls(
            id=row['id'],
            razao_social=row['razao_social'],
            nome_fantasia=row['nome_fantasia'],
            tipo_inscricao=row['tipo_inscricao'],
            inscricao=row['inscricao'],
            ativo=row['ativo'],
            cep=row['cep'],
            endereco=row['endereco'],
            bairro=row['bairro'],
            cidade=row['cidade'],
            uf=row['uf'],
            telefone=row['telefone'],
            email=row['email'],
            contato=row['contato'],
            observacao=row['observacao'],
            metodo_pagamento=row['metodo_pagamento'],
            dias_pagamento=row['dias_pagamento']
        )

    def desativar(self) -> None:
        """Desativa o fornecedor (soft delete)."""
        if self.id is not None:
            self.ativo = 0
            self.salvar()