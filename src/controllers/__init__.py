# src/controllers/__init__.py
from .estoque_controller import EstoqueController
from .movimentacao_controller import MovimentacaoController
from .auth_controller import AuthController
from .relatorio_controller import RelatorioController

__all__ = [
    'EstoqueController',
    'MovimentacaoController', 
    'AuthController',
    'RelatorioController'
]