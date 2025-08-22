# src/controllers/estoque_controller.py
from typing import List, Optional, Dict, Any
from datetime import date
from pathlib import Path
import shutil

from src.models.produto import Produto
from src.models.grupo import Grupo
from src.models.fornecedor import Fornecedor
from src.models.movimentacao import Movimentacao

class EstoqueController:
    """Controller responsável pela lógica de negócio do módulo de estoque."""
    
    def __init__(self):
        self.pasta_fotos = Path(__file__).parent.parent.parent / "data" / "images" / "produtos"
        self.pasta_fotos.mkdir(parents=True, exist_ok=True)
    
    # --- Gestão de Produtos ---
    
    def criar_produto(self, dados: Dict[str, Any]) -> Produto:
        """Cria um novo produto com validações de negócio."""
        # Validações específicas do controller
        if not dados.get('descricao'):
            raise ValueError("Descrição do produto é obrigatória")
        
        if dados.get('preco_venda', 0) < dados.get('preco_custo', 0):
            raise ValueError("Preço de venda não pode ser menor que o preço de custo")
        
        # Cria o produto
        produto = Produto(
            descricao=dados['descricao'],
            codigo_barras=dados.get('codigo_barras', ''),
            grupo_id=dados['grupo_id'],
            fornecedor_id=dados.get('fornecedor_id'),
            peso_kg=dados.get('peso_kg', 0),
            peso_liq_kg=dados.get('peso_liq_kg', 0),
            estoque_minimo=dados.get('estoque_minimo', 0),
            quantidade_de_compra=dados.get('quantidade_de_compra', 0),
            preco_custo=dados.get('preco_custo', 0),
            preco_venda=dados.get('preco_venda', 0),
            porc_venda=dados.get('porc_venda', 0),
            marca_produto=dados.get('marca_produto', ''),
            data_validade=dados.get('data_validade'),
            caminho_foto=dados.get('caminho_foto', '')
        )
        
        produto.salvar()
        return produto
    
    def atualizar_produto(self, produto_id: int, dados: Dict[str, Any]) -> Produto:
        """Atualiza um produto existente."""
        produto = Produto.buscar_por_id(produto_id)
        if not produto:
            raise ValueError("Produto não encontrado")
        
        # Atualiza apenas os campos fornecidos
        for campo, valor in dados.items():
            if hasattr(produto, campo):
                setattr(produto, campo, valor)
        
        produto.salvar()
        return produto
    
    def buscar_produto_por_id(self, produto_id: int) -> Optional[Produto]:
        """Busca um produto pelo ID com informações completas."""
        produto = Produto.buscar_por_id(produto_id)
        if produto:
            # Carrega informações relacionadas sob demanda
            produto.grupo  # Isso aciona a property que carrega o grupo
            produto.fornecedor  # Isso aciona a property que carrega o fornecedor
        return produto
    
    def listar_produtos(self, filtro: str = "") -> List[Produto]:
        """Lista produtos com filtro opcional."""
        return Produto.listar_todos(filtro)
    
    def listar_produtos_estoque_baixo(self) -> List[Produto]:
        """Lista produtos com estoque abaixo do mínimo."""
        return Produto.listar_estoque_baixo()
    
    def calcular_estoque_atual(self, produto_id: int) -> float:
        """Calcula o estoque atual de um produto."""
        return Movimentacao()._get_estoque_atual(produto_id)
    
    # --- Gestão de Grupos ---
    
    def criar_grupo(self, nome: str, descricao: str = "") -> Grupo:
        """Cria um novo grupo de produtos."""
        if not nome:
            raise ValueError("Nome do grupo é obrigatório")
        
        grupo = Grupo(nome=nome, descricao=descricao)
        grupo.salvar()
        return grupo
    
    def listar_grupos(self) -> List[Grupo]:
        """Lista todos os grupos."""
        return Grupo.listar_todos()
    
    # --- Gestão de Fornecedores ---
    
    def criar_fornecedor(self, dados: Dict[str, Any]) -> Fornecedor:
        """Cria um novo fornecedor."""
        if not dados.get('razao_social'):
            raise ValueError("Razão social é obrigatória")
        
        if not dados.get('inscricao'):
            raise ValueError("Inscrição é obrigatória")
        
        fornecedor = Fornecedor(
            razao_social=dados['razao_social'],
            nome_fantasia=dados.get('nome_fantasia', ''),
            tipo_inscricao=dados.get('tipo_inscricao', 'CNPJ'),
            inscricao=dados['inscricao'],
            cep=dados.get('cep', ''),
            endereco=dados.get('endereco', ''),
            bairro=dados.get('bairro', ''),
            cidade=dados.get('cidade', ''),
            uf=dados.get('uf', ''),
            telefone=dados.get('telefone', ''),
            email=dados.get('email', ''),
            contato=dados.get('contato', ''),
            observacao=dados.get('observacao', ''),
            metodo_pagamento=dados.get('metodo_pagamento', ''),
            dias_pagamento=dados.get('dias_pagamento', 0)
        )
        
        fornecedor.salvar()
        return fornecedor
    
    def listar_fornecedores(self, ativos: bool = True) -> List[Fornecedor]:
        """Lista fornecedores, filtrando por status."""
        return Fornecedor.listar_todos(ativos)
    
    # --- Gestão de Fotos ---
    
    def salvar_foto_produto(self, produto_id: int, caminho_origem: str) -> str:
        """Salva a foto de um produto e retorna o caminho relativo."""
        if not caminho_origem:
            return ""
        
        origem = Path(caminho_origem)
        if not origem.exists():
            raise ValueError("Arquivo de origem não encontrado")
        
        # Gera nome único para a foto
        extensao = origem.suffix.lower()
        novo_nome = f"produto_{produto_id}_{int(date.today().timestamp())}{extensao}"
        caminho_destino = self.pasta_fotos / novo_nome
        
        # Copia o arquivo
        shutil.copy2(origem, caminho_destino)
        
        # Retorna caminho relativo para armazenar no banco
        return f"images/produtos/{novo_nome}"
    
    def obter_caminho_foto_absoluto(self, caminho_relativo: str) -> Optional[Path]:
        """Retorna o caminho absoluto da foto."""
        if not caminho_relativo:
            return None
        
        caminho_absoluto = Path(__file__).parent.parent.parent / "data" / caminho_relativo
        return caminho_absoluto if caminho_absoluto.exists() else None
    
    # --- Relatórios e Estatísticas ---
    
    def obter_estatisticas_estoque(self) -> Dict[str, Any]:
        """Retorna estatísticas gerais do estoque."""
        produtos = self.listar_produtos()
        total_produtos = len(produtos)
        
        produtos_estoque_baixo = self.listar_produtos_estoque_baixo()
        total_estoque_baixo = len(produtos_estoque_baixo)
        
        valor_total_estoque = sum(
            produto.preco_custo * self.calcular_estoque_atual(produto.id) 
            for produto in produtos
        )
        
        return {
            'total_produtos': total_produtos,
            'total_estoque_baixo': total_estoque_baixo,
            'valor_total_estoque': round(valor_total_estoque, 2),
            'percentual_estoque_baixo': round((total_estoque_baixo / total_produtos * 100), 2) if total_produtos > 0 else 0
        }