# tests/test_controllers.py
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.controllers.estoque_controller import EstoqueController
from src.models.grupo import Grupo

def test_estoque_controller():
    """Teste básico do EstoqueController."""
    print("🧪 Testando EstoqueController...")
    
    try:
        controller = EstoqueController()
        
        # 1. Testar criação de grupo
        grupo = controller.criar_grupo("Teste Controller", "Grupo de teste")
        print(f"✅ Grupo criado: {grupo.nome}")
        
        # 2. Testar criação de produto
        dados_produto = {
            'descricao': 'Produto Teste Controller',
            'grupo_id': grupo.id,
            'preco_custo': 15.0,
            'preco_venda': 30.0,
            'estoque_minimo': 5.0
        }
        
        produto = controller.criar_produto(dados_produto)
        print(f"✅ Produto criado: {produto.descricao}")
        
        # 3. Testar listagem
        produtos = controller.listar_produtos()
        print(f"✅ Total de produtos: {len(produtos)}")
        
        # 4. Testar estatísticas
        stats = controller.obter_estatisticas_estoque()
        print(f"✅ Estatísticas: {stats}")
        
        print("✅ Teste do controller concluído com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro no teste do controller: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_estoque_controller()