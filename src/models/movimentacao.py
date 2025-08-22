# src/models/movimentacao.py
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import date
import sqlite3

from src.database.database import Database

@dataclass
class Movimentacao:
    """Classe que representa uma movimentação de estoque (MVP)."""
    id: Optional[int] = None
    tipo: str = ""  # 'entrada', 'saida', 'devolucao_saida'
    data_movimentacao: date = date.today()
    numero_documento: str = ""
    entidade_id: Optional[int] = None  # Fornecedor (entrada) ou Cliente (saída)
    usuario_id: int = 0
    observacoes: str = ""
    
    # Itens da movimentação: lista de dicionários {produto_id, quantidade, preco_unitario}
    itens: List[Dict] = None

    def salvar(self) -> None:
        """Salva a movimentação e atualiza estoques."""
        self._validar()
        
        with Database() as cursor:
            try:
                # 1. Insere a movimentação
                if self.id is None:
                    query = """
                        INSERT INTO movimentacoes 
                        (tipo, data_movimentacao, numero_documento, entidade_id, usuario_id, observacoes)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """
                    params = (
                        self.tipo, self.data_movimentacao.isoformat(), 
                        self.numero_documento, self.entidade_id, 
                        self.usuario_id, self.observacoes
                    )
                    cursor.execute(query, params)
                    self.id = cursor.lastrowid
                else:
                    # Para MVP, não vamos implementar edição de movimentações
                    raise ValueError("Edição de movimentações não suportada no MVP")
                
                # 2. Insere os itens e atualiza estoques
                for item in self.itens:
                    self._salvar_item(cursor, item)
                    self._atualizar_estoque(cursor, item)
                
            except sqlite3.Error as e:
                raise ValueError(f"Erro ao salvar movimentação: {e}")

    def _validar(self) -> None:
        """Validações básicas para MVP."""
        if self.tipo not in ['entrada', 'saida', 'devolucao_saida']:
            raise ValueError("Tipo deve ser: entrada, saida ou devolucao_saida")
        
        if not self.itens:
            raise ValueError("Adicione pelo menos um item")
        
        if self.usuario_id <= 0:
            raise ValueError("Usuário é obrigatório")
        
        # Para saídas, verifica estoque suficiente
        if self.tipo in ['saida']:
            for item in self.itens:
                estoque_atual = self._get_estoque_atual(item['produto_id'])
                if estoque_atual < item['quantidade']:
                    raise ValueError(f"Estoque insuficiente para o produto ID {item['produto_id']}")

    def _salvar_item(self, cursor, item: Dict) -> None:
        """Salva um item da movimentação."""
        query = """
            INSERT INTO movimentacao_itens 
            (movimentacao_id, produto_id, quantidade, preco_unitario)
            VALUES (?, ?, ?, ?)
        """
        params = (self.id, item['produto_id'], item['quantidade'], item['preco_unitario'])
        cursor.execute(query, params)

    def _atualizar_estoque(self, cursor, item: Dict) -> None:
        """Atualiza o estoque do produto baseado no tipo de movimentação."""
        # Não vamos implementar triggers complexas no MVP
        # Apenas uma lógica simples de soma/subtração
        sinal = 1  # entrada e devolução aumentam estoque
        if self.tipo == 'saida':
            sinal = -1  # saída diminui estoque
        
        # Atualiza algum campo de estoque se existir (podemos adicionar depois)
        # Por enquanto, vamos calcular estoque dinamicamente

    def _get_estoque_atual(self, produto_id: int) -> float:
        """Calcula o estoque atual de um produto dinamicamente."""
        query = """
            SELECT 
                COALESCE(SUM(
                    CASE WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN mi.quantidade
                         WHEN m.tipo = 'saida' THEN -mi.quantidade
                         ELSE 0 END
                ), 0) as estoque_atual
            FROM movimentacao_itens mi
            JOIN movimentacoes m ON mi.movimentacao_id = m.id
            WHERE mi.produto_id = ?
        """
        
        with Database() as cursor:
            cursor.execute(query, (produto_id,))
            result = cursor.fetchone()
            return result['estoque_atual'] if result else 0.0

    @classmethod
    def buscar_por_id(cls, id: int) -> Optional['Movimentacao']:
        """Busca uma movimentação pelo ID."""
        query = "SELECT * FROM movimentacoes WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
            if not row:
                return None
            
            mov = cls._row_para_objeto(row)
            mov.itens = cls._buscar_itens(mov.id)
            return mov

    @classmethod
    def _buscar_itens(cls, movimentacao_id: int) -> List[Dict]:
        """Busca os itens de uma movimentação."""
        query = """
            SELECT produto_id, quantidade, preco_unitario 
            FROM movimentacao_itens 
            WHERE movimentacao_id = ?
        """
        with Database() as cursor:
            cursor.execute(query, (movimentacao_id,))
            return [
                {'produto_id': row['produto_id'], 
                 'quantidade': row['quantidade'], 
                 'preco_unitario': row['preco_unitario']}
                for row in cursor.fetchall()
            ]

    @classmethod
    def _row_para_objeto(cls, row) -> 'Movimentacao':
        """Converte uma linha do banco em objeto Movimentacao."""
        from datetime import datetime
        
        data_mov = datetime.strptime(row['data_movimentacao'], '%Y-%m-%d').date()
        
        return cls(
            id=row['id'],
            tipo=row['tipo'],
            data_movimentacao=data_mov,
            numero_documento=row['nota_fiscal'] or "",  # Usando nota_fiscal como numero_documento
            entidade_id=row['entidade_id'],
            usuario_id=row['usuario_id'],
            observacoes=row['observacoes'] or "",
            itens=[]
        )

    @classmethod
    def listar_por_periodo(cls, data_inicio: date, data_fim: date) -> List['Movimentacao']:
        """Lista movimentações por período."""
        query = """
            SELECT * FROM movimentacoes 
            WHERE data_movimentacao BETWEEN ? AND ?
            ORDER BY data_movimentacao DESC, id DESC
        """
        with Database() as cursor:
            cursor.execute(query, (data_inicio.isoformat(), data_fim.isoformat()))
            movimentacoes = []
            for row in cursor.fetchall():
                mov = cls._row_para_objeto(row)
                mov.itens = cls._buscar_itens(mov.id)
                movimentacoes.append(mov)
            return movimentacoes

    def __str__(self) -> str:
        return f"Movimentacao {self.id} - {self.tipo} - {self.data_movimentacao}"