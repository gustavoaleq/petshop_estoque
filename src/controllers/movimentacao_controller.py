# src/controllers/movimentacao_controller.py
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from src.models.movimentacao import Movimentacao
from src.models.produto import Produto
from src.models.fornecedor import Fornecedor
from src.models.usuario import Usuario

class MovimentacaoController:
    """Controller responsável pela lógica de negócio do módulo de movimentação."""
    
    def __init__(self):
        self.tipos_permitidos = ['entrada', 'saida', 'devolucao_saida']
    
    # --- Gestão de Movimentações ---
    
    def criar_movimentacao(self, dados: Dict[str, Any]) -> Movimentacao:
        """Cria uma nova movimentação com validações de negócio."""
        # Validações básicas
        if not dados.get('tipo') or dados['tipo'] not in self.tipos_permitidos:
            raise ValueError(f"Tipo de movimentação inválido. Use: {', '.join(self.tipos_permitidos)}")
        
        if not dados.get('itens') or len(dados['itens']) == 0:
            raise ValueError("Movimentação deve conter pelo menos um item")
        
        if not dados.get('usuario_id'):
            raise ValueError("Usuário é obrigatório")
        
        # Validações específicas por tipo
        tipo = dados['tipo']
        if tipo == 'entrada' and not dados.get('entidade_id'):
            raise ValueError("Fornecedor é obrigatório para entrada de mercadoria")
        
        # Valida estoque para saídas
        if tipo == 'saida':
            self._validar_estoque_saida(dados['itens'])
        
        # Prepara dados da movimentação
        movimentacao = Movimentacao(
            tipo=tipo,
            data_movimentacao=dados.get('data_movimentacao', date.today()),
            numero_documento=dados.get('numero_documento', ''),
            entidade_id=dados.get('entidade_id'),
            usuario_id=dados['usuario_id'],
            observacoes=dados.get('observacoes', ''),
            itens=dados['itens']
        )
        
        movimentacao.salvar()
        return movimentacao
    
    def _validar_estoque_saida(self, itens: List[Dict]) -> None:
        """Valida se há estoque suficiente para cada item da saída."""
        for item in itens:
            produto = Produto.buscar_por_id(item['produto_id'])
            if not produto:
                raise ValueError(f"Produto ID {item['produto_id']} não encontrado")
            
            estoque_atual = Movimentacao()._get_estoque_atual(item['produto_id'])
            if estoque_atual < item['quantidade']:
                raise ValueError(
                    f"Estoque insuficiente para {produto.descricao}. "
                    f"Disponível: {estoque_atual}, Solicitado: {item['quantidade']}"
                )
    
    def buscar_movimentacao_por_id(self, movimentacao_id: int) -> Optional[Movimentacao]:
        """Busca uma movimentação completa pelo ID."""
        movimentacao = Movimentacao.buscar_por_id(movimentacao_id)
        if movimentacao:
            # Enriquecer com informações dos relacionamentos
            self._enriquecer_movimentacao(movimentacao)
        return movimentacao
    
    def _enriquecer_movimentacao(self, movimentacao: Movimentacao) -> None:
        """Adiciona informações completas à movimentação."""
        # Carrega informações do usuário
        if movimentacao.usuario_id:
            movimentacao._usuario = Usuario.buscar_por_id(movimentacao.usuario_id)
        
        # Carrega informações da entidade (fornecedor/cliente)
        if movimentacao.entidade_id and movimentacao.tipo == 'entrada':
            movimentacao._entidade = Fornecedor.buscar_por_id(movimentacao.entidade_id)
        
        # Carrega informações completas dos produtos
        for item in movimentacao.itens:
            item['produto'] = Produto.buscar_por_id(item['produto_id'])
    
    def listar_movimentacoes_periodo(self, data_inicio: date, data_fim: date) -> List[Movimentacao]:
        """Lista movimentações de um período com informações completas."""
        movimentacoes = Movimentacao.listar_por_periodo(data_inicio, data_fim)
        
        for mov in movimentacoes:
            self._enriquecer_movimentacao(mov)
        
        return movimentacoes
    
    def obter_extrato_produto(self, produto_id: int, data_inicio: date = None, data_fim: date = None) -> List[Dict]:
        """Retorna o extrato completo de movimentações de um produto."""
        if not data_inicio:
            data_inicio = date(2020, 1, 1)  # Data bem antiga
        if not data_fim:
            data_fim = date.today()
        
        query = """
            SELECT 
                m.id as movimentacao_id,
                m.tipo,
                m.data_movimentacao,
                m.numero_documento,
                mi.quantidade,
                mi.preco_unitario,
                (CASE 
                    WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN mi.quantidade
                    WHEN m.tipo = 'saida' THEN -mi.quantidade
                    ELSE 0 
                END) as quantidade_sinal,
                (CASE 
                    WHEN m.tipo IN ('entrada', 'devolucao_saida') THEN 'Entrada'
                    WHEN m.tipo = 'saida' THEN 'Saída'
                    ELSE 'Outro'
                END) as tipo_descricao
            FROM movimentacao_itens mi
            JOIN movimentacoes m ON mi.movimentacao_id = m.id
            WHERE mi.produto_id = ? 
            AND m.data_movimentacao BETWEEN ? AND ?
            ORDER BY m.data_movimentacao DESC, m.id DESC
        """
        
        from src.database.database import Database
        
        with Database() as cursor:
            cursor.execute(query, (produto_id, data_inicio.isoformat(), data_fim.isoformat()))
            resultados = []
            saldo_acumulado = 0
            
            for row in cursor.fetchall():
                saldo_acumulado += row['quantidade_sinal']
                resultados.append({
                    'movimentacao_id': row['movimentacao_id'],
                    'tipo': row['tipo'],
                    'tipo_descricao': row['tipo_descricao'],
                    'data': datetime.strptime(row['data_movimentacao'], '%Y-%m-%d').date(),
                    'documento': row['numero_documento'],
                    'quantidade': row['quantidade'],
                    'preco_unitario': float(row['preco_unitario']),
                    'valor_total': float(row['quantidade'] * row['preco_unitario']),
                    'saldo_acumulado': saldo_acumulado
                })
            
            return resultados
    
    def obter_saldo_atual_produto(self, produto_id: int) -> float:
        """Retorna o saldo atual de um produto."""
        return Movimentacao()._get_estoque_atual(produto_id)
    
    def obter_relatorio_movimentacoes(self, data_inicio: date, data_fim: date) -> Dict[str, Any]:
        """Gera relatório consolidado de movimentações."""
        movimentacoes = self.listar_movimentacoes_periodo(data_inicio, data_fim)
        
        total_entradas = 0
        total_saidas = 0
        valor_total_entradas = 0.0
        valor_total_saidas = 0.0
        
        for mov in movimentacoes:
            for item in mov.itens:
                valor_item = item['quantidade'] * item['preco_unitario']
                
                if mov.tipo in ['entrada', 'devolucao_saida']:
                    total_entradas += item['quantidade']
                    valor_total_entradas += valor_item
                elif mov.tipo == 'saida':
                    total_saidas += item['quantidade']
                    valor_total_saidas += valor_item
        
        return {
            'periodo': f"{data_inicio} a {data_fim}",
            'total_movimentacoes': len(movimentacoes),
            'total_entradas': total_entradas,
            'total_saidas': total_saidas,
            'valor_total_entradas': round(valor_total_entradas, 2),
            'valor_total_saidas': round(valor_total_saidas, 2),
            'saldo_periodo': total_entradas - total_saidas,
            'valor_lucro_bruto': round(valor_total_saidas - valor_total_entradas, 2),
            'movimentacoes': movimentacoes
        }
    
    def obter_alertas_estoque(self) -> List[Dict]:
        """Retorna alertas de produtos com estoque baixo."""
        produtos_estoque_baixo = Produto.listar_estoque_baixo()
        alertas = []
        
        for produto in produtos_estoque_baixo:
            estoque_atual = self.obter_saldo_atual_produto(produto.id)
            alertas.append({
                'produto_id': produto.id,
                'descricao': produto.descricao,
                'estoque_atual': estoque_atual,
                'estoque_minimo': produto.estoque_minimo,
                'diferenca': estoque_atual - produto.estoque_minimo,
                'critico': estoque_atual <= 0
            })
        
        return alertas
    
    def sugerir_pedido_compra(self) -> List[Dict]:
        """Sugere produtos para pedido de compra baseado em estoque mínimo."""
        produtos = Produto.listar_todos()
        sugestoes = []
        
        for produto in produtos:
            if produto.estoque_minimo > 0:
                estoque_atual = self.obter_saldo_atual_produto(produto.id)
                if estoque_atual <= produto.estoque_minimo:
                    quantidade_sugerida = max(
                        produto.quantidade_de_compra,
                        produto.estoque_minimo - estoque_atual + 2  # Margem de segurança
                    )
                    
                    sugestoes.append({
                        'produto': produto,
                        'estoque_atual': estoque_atual,
                        'quantidade_sugerida': quantidade_sugerida,
                        'urgente': estoque_atual <= (produto.estoque_minimo * 0.3)
                    })
        
        return sugestoes