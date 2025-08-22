# tests/test_movimentacao_controller.py
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.append(str(Path(__file__).parent.parent))

from src.controllers.movimentacao_controller import MovimentacaoController
from src.controllers.estoque_controller import EstoqueController
from src.models.usuario import Usuario

def test_movimentacao_controller():
    """Teste básico do MovimentacaoController."""
    print("🧪 Testando MovimentacaoController...")
    
    try:
        controller = MovimentacaoController()
        estoque_controller = EstoqueController()
        usuario = Usuario.buscar_por_usuario("admin")
        
        # 1. Criar produto de teste
        grupo = estoque_controller.criar_grupo("Teste Mov Controller")
        fornecedor = estoque_controller.criar_fornecedor({
            'razao_social': 'Fornecedor Mov Controller',
            'tipo_inscricao': 'CNPJ',
            'inscricao': '22.222.222/0001-22'
        })
        
        produto = estoque_controller.criar_produto({
            'descricao': 'Produto Teste Mov Controller',
            'grupo_id': grupo.id,
            'fornecedor_id': fornecedor.id,
            'preco_custo': 20.0,
            'preco_venda': 40.0,
            'estoque_minimo': 5.0
        })
        
        # 2. Testar criação de entrada
        dados_entrada = {
            'tipo': 'entrada',
            'numero_documento': 'NF_TEST_001',
            'entidade_id': fornecedor.id,
            'usuario_id': usuario.id,
            'itens': [{
                'produto_id': produto.id,
                'quantidade': 10.0,
                'preco_unitario': 20.0
            }]
        }
        
        mov_entrada = controller.criar_movimentacao(dados_entrada)
        print(f"✅ Entrada criada: {mov_entrada.id}")
        
        # 3. Testar saldo atual
        saldo = controller.obter_saldo_atual_produto(produto.id)
        print(f"✅ Saldo após entrada: {saldo}")
        
        # 4. Testar extrato do produto
        extrato = controller.obter_extrato_produto(produto.id)
        print(f"✅ Itens no extrato: {len(extrato)}")
        
        # 5. Testar listagem de movimentações
        movimentacoes = controller.listar_movimentacoes_periodo(
            date.today() - timedelta(days=1),
            date.today() + timedelta(days=1)
        )
        print(f"✅ Movimentações no período: {len(movimentacoes)}")
        
        # 6. Testar relatório
        relatorio = controller.obter_relatorio_movimentacoes(
            date.today() - timedelta(days=1),
            date.today() + timedelta(days=1)
        )
        print(f"✅ Relatório gerado: {relatorio['total_movimentacoes']} movimentações")
        
        print("✅ Teste do MovimentacaoController concluído com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro no teste do controller: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_movimentacao_controller()