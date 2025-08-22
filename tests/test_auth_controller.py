# tests/test_auth_relatorio_controller.py
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.append(str(Path(__file__).parent.parent))

from src.controllers.auth_controller import AuthController

def test_auth_controller():
    """Teste básico do AuthController."""
    print("🧪 Testando AuthController...")
    
    try:
        controller = AuthController()
        
        # 1. Testar login
        resultado = controller.login("admin", "admin123")
        if resultado:
            print(f"✅ Login bem-sucedido: {resultado['usuario']['nome']}")
        else:
            print("❌ Login falhou")
            return
        
        # 2. Testar usuário logado
        usuario = controller.obter_usuario_logado()
        print(f"✅ Usuário logado: {usuario.nome if usuario else 'Nenhum'}")
        
        # 3. Testar permissões
        is_admin = controller.usuario_tem_permissao('admin')
        print(f"✅ É admin: {is_admin}")
        
        # 4. Testar logout
        controller.logout()
        usuario = controller.obter_usuario_logado()
        print(f"✅ Após logout: {usuario.nome if usuario else 'Nenhum'}")
        
        print("✅ Teste do AuthController concluído!")
        
    except Exception as e:
        print(f"❌ Erro no teste do AuthController: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_auth_controller()
