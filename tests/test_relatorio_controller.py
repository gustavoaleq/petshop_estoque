# tests/test_auth_relatorio_controller.py
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.append(str(Path(__file__).parent.parent))

from src.controllers.relatorio_controller import RelatorioController

def test_relatorio_controller():
    """Teste básico do RelatorioController."""
    print("🧪 Testando RelatorioController...")
    
    try:
        controller = RelatorioController()
        
        # 1. Testar relatório de estoque
        estoque = controller.relatorio_estoque_geral()
        print(f"✅ Relatório estoque: {estoque['total_produtos']} produtos")
        
        # 2. Testar dashboard
        dashboard = controller.dashboard_resumo()
        print(f"✅ Dashboard: R$ {dashboard['resumo_estoque']['valor_total_estoque']:,.2f} em estoque")
        
        # 3. Testar relatório de movimentações
        movimentacoes = controller.relatorio_movimentacoes_periodo(
            date.today() - timedelta(days=7),
            date.today()
        )
        print(f"✅ Movimentações: {movimentacoes['total_movimentacoes']} registros")
        
        print("✅ Teste do RelatorioController concluído!")
        
    except Exception as e:
        print(f"❌ Erro no teste do RelatorioController: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_relatorio_controller()