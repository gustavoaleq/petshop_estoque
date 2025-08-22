# src/controllers/relatorio_controller.py
from typing import List, Dict, Any
from datetime import date, datetime, timedelta
from decimal import Decimal

from src.models.movimentacao import Movimentacao
from src.models.produto import Produto
from src.models.fornecedor import Fornecedor
from src.database.database import Database

class RelatorioController:
    """Controller responsável pela geração de relatórios e analytics."""
    
    def __init__(self):
        pass
    
    def relatorio_estoque_geral(self) -> Dict[str, Any]:
        """Relatório completo do estoque."""
        query = """
            SELECT 
                p.id,
                p.descricao,
                p.marca_produto,
                g.nome as grupo,
                p.estoque_minimo,
                p.preco_custo,
                p.preco_venda,
                COALESCE((
                    SELECT SUM(
                        CASE WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN mi.quantidade
                             WHEN m.tipo = 'saida' THEN -mi.quantidade
                             ELSE 0 END
                    )
                    FROM movimentacao_itens mi
                    JOIN movimentacoes m ON mi.movimentacao_id = m.id
                    WHERE mi.produto_id = p.id
                ), 0) as estoque_atual,
                (p.preco_custo * COALESCE((
                    SELECT SUM(
                        CASE WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN mi.quantidade
                             WHEN m.tipo = 'saida' THEN -mi.quantidade
                             ELSE 0 END
                    )
                    FROM movimentacao_itens mi
                    JOIN movimentacoes m ON mi.movimentacao_id = m.id
                    WHERE mi.produto_id = p.id
                ), 0)) as valor_estoque
            FROM produtos p
            LEFT JOIN grupos g ON p.grupo_id = g.id
            ORDER BY p.descricao
        """
        
        with Database() as cursor:
            cursor.execute(query)
            produtos = []
            valor_total_estoque = Decimal('0.0')
            
            for row in cursor.fetchall():
                estoque_atual = row['estoque_atual']
                valor_estoque = row['valor_estoque'] or Decimal('0.0')
                valor_total_estoque += valor_estoque
                
                status = 'normal'
                if estoque_atual <= 0:
                    status = 'esgotado'
                elif estoque_atual < row['estoque_minimo']:
                    status = 'baixo'
                
                produtos.append({
                    'id': row['id'],
                    'descricao': row['descricao'],
                    'marca': row['marca_produto'],
                    'grupo': row['grupo'],
                    'estoque_minimo': float(row['estoque_minimo']),
                    'estoque_atual': float(estoque_atual),
                    'preco_custo': float(row['preco_custo']),
                    'preco_venda': float(row['preco_venda']),
                    'valor_estoque': float(valor_estoque),
                    'status': status,
                    'necessita_reposicao': estoque_atual < row['estoque_minimo']
                })
            
            return {
                'produtos': produtos,
                'total_produtos': len(produtos),
                'valor_total_estoque': float(valor_total_estoque),
                'produtos_estoque_baixo': len([p for p in produtos if p['status'] == 'baixo']),
                'produtos_esgotados': len([p for p in produtos if p['status'] == 'esgotado'])
            }
    
    def relatorio_movimentacoes_periodo(self, data_inicio: date, data_fim: date) -> Dict[str, Any]:
        """Relatório detalhado de movimentações por período."""
        query = """
            SELECT 
                m.tipo,
                m.data_movimentacao,
                m.numero_documento,
                f.razao_social as fornecedor,
                SUM(mi.quantidade) as quantidade_total,
                SUM(mi.quantidade * mi.preco_unitario) as valor_total,
                COUNT(mi.id) as total_itens
            FROM movimentacoes m
            LEFT JOIN movimentacao_itens mi ON m.id = mi.movimentacao_id
            LEFT JOIN fornecedores f ON m.entidade_id = f.id
            WHERE m.data_movimentacao BETWEEN ? AND ?
            GROUP BY m.id
            ORDER BY m.data_movimentacao DESC
        """
        
        with Database() as cursor:
            cursor.execute(query, (data_inicio.isoformat(), data_fim.isoformat()))
            movimentacoes = []
            
            for row in cursor.fetchall():
                movimentacoes.append({
                    'tipo': row['tipo'],
                    'data': datetime.strptime(row['data_movimentacao'], '%Y-%m-%d').date(),
                    'documento': row['numero_documento'],
                    'fornecedor': row['fornecedor'],
                    'quantidade': float(row['quantidade_total']),
                    'valor': float(row['valor_total']),
                    'total_itens': row['total_itens']
                })
            
            return {
                'periodo': f"{data_inicio} a {data_fim}",
                'total_movimentacoes': len(movimentacoes),
                'movimentacoes': movimentacoes
            }
    
    def relatorio_top_produtos(self, data_inicio: date, data_fim: date, limite: int = 10) -> List[Dict]:
        """Relatório dos produtos mais vendidos."""
        query = """
            SELECT 
                p.id,
                p.descricao,
                p.marca_produto,
                SUM(mi.quantidade) as quantidade_vendida,
                SUM(mi.quantidade * mi.preco_unitario) as valor_total_vendas
            FROM movimentacao_itens mi
            JOIN movimentacoes m ON mi.movimentacao_id = m.id
            JOIN produtos p ON mi.produto_id = p.id
            WHERE m.tipo = 'saida' 
            AND m.data_movimentacao BETWEEN ? AND ?
            GROUP BY p.id
            ORDER BY quantidade_vendida DESC
            LIMIT ?
        """
        
        with Database() as cursor:
            cursor.execute(query, (data_inicio.isoformat(), data_fim.isoformat(), limite))
            
            return [
                {
                    'id': row['id'],
                    'descricao': row['descricao'],
                    'marca': row['marca_produto'],
                    'quantidade_vendida': float(row['quantidade_vendida']),
                    'valor_total_vendas': float(row['valor_total_vendas']),
                    'ticket_medio': float(row['valor_total_vendas'] / row['quantidade_vendida']) if row['quantidade_vendida'] > 0 else 0
                }
                for row in cursor.fetchall()
            ]
    
    def relatorio_vendas_por_dia(self, data_inicio: date, data_fim: date) -> List[Dict]:
        """Relatório de vendas agregadas por dia."""
        query = """
            SELECT 
                m.data_movimentacao,
                COUNT(DISTINCT m.id) as total_vendas,
                SUM(mi.quantidade) as total_itens,
                SUM(mi.quantidade * mi.preco_unitario) as valor_total
            FROM movimentacoes m
            JOIN movimentacao_itens mi ON m.id = mi.movimentacao_id
            WHERE m.tipo = 'saida'
            AND m.data_movimentacao BETWEEN ? AND ?
            GROUP BY m.data_movimentacao
            ORDER BY m.data_movimentacao
        """
        
        with Database() as cursor:
            cursor.execute(query, (data_inicio.isoformat(), data_fim.isoformat()))
            
            return [
                {
                    'data': datetime.strptime(row['data_movimentacao'], '%Y-%m-%d').date(),
                    'total_vendas': row['total_vendas'],
                    'total_itens': float(row['total_itens']),
                    'valor_total': float(row['valor_total']),
                    'ticket_medio': float(row['valor_total'] / row['total_vendas']) if row['total_vendas'] > 0 else 0
                }
                for row in cursor.fetchall()
            ]
    
    def relatorio_performance_fornecedores(self) -> List[Dict]:
        """Relatório de performance dos fornecedores."""
        query = """
            SELECT 
                f.id,
                f.razao_social,
                f.nome_fantasia,
                COUNT(DISTINCT m.id) as total_compras,
                SUM(mi.quantidade) as total_itens_comprados,
                SUM(mi.quantidade * mi.preco_unitario) as valor_total_compras,
                COUNT(DISTINCT p.id) as total_produtos
            FROM fornecedores f
            LEFT JOIN produtos p ON f.id = p.fornecedor_id
            LEFT JOIN movimentacao_itens mi ON p.id = mi.produto_id
            LEFT JOIN movimentacoes m ON mi.movimentacao_id = m.id AND m.tipo = 'entrada'
            GROUP BY f.id
            ORDER BY valor_total_compras DESC
        """
        
        with Database() as cursor:
            cursor.execute(query)
            
            return [
                {
                    'id': row['id'],
                    'razao_social': row['razao_social'],
                    'nome_fantasia': row['nome_fantasia'],
                    'total_compras': row['total_compras'],
                    'total_itens_comprados': float(row['total_itens_comprados']),
                    'valor_total_compras': float(row['valor_total_compras']),
                    'total_produtos': row['total_produtos'],
                    'valor_medio_compra': float(row['valor_total_compras'] / row['total_compras']) if row['total_compras'] > 0 else 0
                }
                for row in cursor.fetchall()
            ]
    
    def dashboard_resumo(self) -> Dict[str, Any]:
        """Dashboard com resumo geral do sistema."""
        estoque = self.relatorio_estoque_geral()
        
        # Últimos 30 dias para métricas
        data_fim = date.today()
        data_inicio = data_fim - timedelta(days=30)
        
        query_vendas = """
            SELECT 
                COUNT(DISTINCT m.id) as total_vendas,
                SUM(mi.quantidade) as total_itens_vendidos,
                SUM(mi.quantidade * mi.preco_unitario) as valor_total_vendas
            FROM movimentacoes m
            JOIN movimentacao_itens mi ON m.id = mi.movimentacao_id
            WHERE m.tipo = 'saida'
            AND m.data_movimentacao BETWEEN ? AND ?
        """
        
        with Database() as cursor:
            cursor.execute(query_vendas, (data_inicio.isoformat(), data_fim.isoformat()))
            row_vendas = cursor.fetchone()
            
            return {
                'resumo_estoque': {
                    'total_produtos': estoque['total_produtos'],
                    'valor_total_estoque': estoque['valor_total_estoque'],
                    'produtos_estoque_baixo': estoque['produtos_estoque_baixo'],
                    'produtos_esgotados': estoque['produtos_esgotados']
                },
                'resumo_vendas': {
                    'total_vendas_30d': row_vendas['total_vendas'] if row_vendas else 0,
                    'total_itens_vendidos_30d': float(row_vendas['total_itens_vendidos']) if row_vendas else 0,
                    'valor_total_vendas_30d': float(row_vendas['valor_total_vendas']) if row_vendas else 0,
                    'ticket_medio_30d': float(row_vendas['valor_total_vendas'] / row_vendas['total_vendas']) if row_vendas and row_vendas['total_vendas'] > 0 else 0
                },
                'alertas_estoque': [p for p in estoque['produtos'] if p['necessita_reposicao']][:5],
                'ultima_atualizacao': datetime.now()
            }