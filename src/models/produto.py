# src/models/produto.py
from dataclasses import dataclass
from typing import List, Optional, TYPE_CHECKING
from datetime import date
from pathlib import Path
import sqlite3

# Import circular - usamos string para evitar import no tipo de hint
if TYPE_CHECKING:
    from .fornecedor import Fornecedor
    from .grupo import Grupo

from src.database.database import Database

@dataclass
class Produto:
    """Classe que representa a entidade Produto."""
    id: Optional[int] = None
    descricao: str = ""
    codigo_barras: str = ""
    grupo_id: Optional[int] = None
    fornecedor_id: Optional[int] = None
    peso_kg: float = 0.0
    peso_liq_kg: float = 0.0
    estoque_minimo: float = 0.0
    quantidade_de_compra: float = 0.0
    preco_custo: float = 0.0
    preco_venda: float = 0.0
    porc_venda: float = 0.0
    marca_produto: str = ""
    data_validade: Optional[date] = None
    caminho_foto: str = ""

    # Propriedades para relacionamentos (serão carregadas sob demanda)
    _grupo: Optional['Grupo'] = None
    _fornecedor: Optional['Fornecedor'] = None

    def salvar(self) -> None:
        """Salva o produto no banco de dados com validações."""
        self._validar()
        
        if self.id is None:
            query = """
                INSERT INTO produtos 
                (descricao, codigo_barras, grupo_id, fornecedor_id, peso_kg, peso_liq_kg,
                 estoque_minimo, quantidade_de_compra, preco_custo, preco_venda, porc_venda,
                 marca_produto, data_validade, caminho_foto)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.descricao, self.codigo_barras, self.grupo_id, self.fornecedor_id,
                self.peso_kg, self.peso_liq_kg, self.estoque_minimo, self.quantidade_de_compra,
                self.preco_custo, self.preco_venda, self.porc_venda, self.marca_produto,
                self.data_validade.isoformat() if self.data_validade else None,
                self.caminho_foto
            )
        else:
            query = """
                UPDATE produtos SET
                descricao=?, codigo_barras=?, grupo_id=?, fornecedor_id=?, peso_kg=?, peso_liq_kg=?,
                estoque_minimo=?, quantidade_de_compra=?, preco_custo=?, preco_venda=?, porc_venda=?,
                marca_produto=?, data_validade=?, caminho_foto=?
                WHERE id=?
            """
            params = (
                self.descricao, self.codigo_barras, self.grupo_id, self.fornecedor_id,
                self.peso_kg, self.peso_liq_kg, self.estoque_minimo, self.quantidade_de_compra,
                self.preco_custo, self.preco_venda, self.porc_venda, self.marca_produto,
                self.data_validade.isoformat() if self.data_validade else None,
                self.caminho_foto, self.id
            )
        
        try:
            with Database() as cursor:
                cursor.execute(query, params)
                if self.id is None:
                    self.id = cursor.lastrowid
        except sqlite3.IntegrityError as e:
            if "FOREIGN KEY" in str(e):
                raise ValueError("Grupo ou fornecedor inválido!")
            elif "UNIQUE" in str(e):
                raise ValueError("Já existe um produto com este código de barras!")
            else:
                raise ValueError(f"Erro ao salvar produto: {e}")

    def _validar(self) -> None:
        """Valida os dados do produto antes de salvar."""
        if not self.descricao.strip():
            raise ValueError("Descrição do produto é obrigatória!")
        
        if self.grupo_id is None:
            raise ValueError("Grupo do produto é obrigatório!")
        
        if self.preco_custo < 0:
            raise ValueError("Preço de custo não pode ser negativo!")
        
        if self.preco_venda < 0:
            raise ValueError("Preço de venda não pode ser negativo!")
        
        if self.preco_venda < self.preco_custo:
            raise ValueError("Preço de venda não pode ser menor que o preço de custo!")
        
        # Calcula porcentagem de venda se não informada
        if self.porc_venda == 0 and self.preco_custo > 0:
            self.porc_venda = ((self.preco_venda - self.preco_custo) / self.preco_custo) * 100

    @property
    def grupo(self) -> Optional['Grupo']:
        """Carrega o grupo do produto sob demanda."""
        if self.grupo_id and not self._grupo:
            from .grupo import Grupo
            self._grupo = Grupo.buscar_por_id(self.grupo_id)
        return self._grupo

    @property
    def fornecedor(self) -> Optional['Fornecedor']:
        """Carrega o fornecedor do produto sob demanda."""
        if self.fornecedor_id and not self._fornecedor:
            from .fornecedor import Fornecedor
            self._fornecedor = Fornecedor.buscar_por_id(self.fornecedor_id)
        return self._fornecedor

    @property
    def estoque_atual(self) -> float:
        """Calcula o estoque atual baseado nas movimentações."""
        from .movimentacao import Movimentacao
        return Movimentacao.calcular_estoque_atual(self.id)

    @classmethod
    def buscar_por_id(cls, id: int) -> Optional['Produto']:
        """Busca um produto pelo ID."""
        query = "SELECT * FROM produtos WHERE id = ?"
        with Database() as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def buscar_por_codigo_barras(cls, codigo_barras: str) -> Optional['Produto']:
        """Busca um produto pelo código de barras."""
        query = "SELECT * FROM produtos WHERE codigo_barras = ?"
        with Database() as cursor:
            cursor.execute(query, (codigo_barras,))
            row = cursor.fetchone()
            return cls._row_para_objeto(row) if row else None

    @classmethod
    def listar_todos(cls, filtro: str = "") -> List['Produto']:
        """Lista todos os produtos, com filtro opcional."""
        query = "SELECT * FROM produtos"
        params = ()
        
        if filtro:
            query += " WHERE descricao LIKE ? OR codigo_barras LIKE ? OR marca_produto LIKE ?"
            params = (f"%{filtro}%", f"%{filtro}%", f"%{filtro}%")
        
        query += " ORDER BY descricao"
        
        with Database() as cursor:
            cursor.execute(query, params)
            return [cls._row_para_objeto(row) for row in cursor.fetchall()]

    @classmethod
    def listar_estoque_baixo(cls) -> List['Produto']:
        """Lista produtos com estoque abaixo do mínimo."""
        query = """
            SELECT p.* 
            FROM produtos p
            WHERE p.estoque_minimo > 0 
            AND p.estoque_minimo > (SELECT COALESCE(SUM(
                CASE WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN mi.quantidade
                     WHEN m.tipo IN ('saida', 'devolucao_entrada') THEN -mi.quantidade
                     ELSE 0 END
            ), 0) FROM movimentacao_itens mi
            JOIN movimentacoes m ON mi.movimentacao_id = m.id
            WHERE mi.produto_id = p.id)
        """
        with Database() as cursor:
            cursor.execute(query)
            return [cls._row_para_objeto(row) for row in cursor.fetchall()]

    @classmethod
    def _row_para_objeto(cls, row) -> 'Produto':
        """Converte uma linha do banco em um objeto Produto."""
        from datetime import datetime
        
        data_validade = None
        if row['data_validade']:
            try:
                data_validade = datetime.strptime(row['data_validade'], '%Y-%m-%d').date()
            except (ValueError, TypeError):
                data_validade = None
        
        return cls(
            id=row['id'],
            descricao=row['descricao'],
            codigo_barras=row['codigo_barras'],
            grupo_id=row['grupo_id'],
            fornecedor_id=row['fornecedor_id'],
            peso_kg=row['peso_kg'],
            peso_liq_kg=row['peso_liq_kg'],
            estoque_minimo=row['estoque_minimo'],
            quantidade_de_compra=row['quantidade_de_compra'],
            preco_custo=row['preco_custo'],
            preco_venda=row['preco_venda'],
            porc_venda=row['porc_venda'],
            marca_produto=row['marca_produto'],
            data_validade=data_validade,
            caminho_foto=row['caminho_foto'] or ""
        )

    def __str__(self) -> str:
        return f"{self.descricao} ({self.marca_produto or 'Sem marca'})"