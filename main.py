# main.py (na pasta raiz)
import sys
from pathlib import Path

# Adiciona a pasta src ao path
sys.path.append(str(Path(__file__).parent / 'src'))

from src.utils.inicializacao import criar_usuario_admin_padrao
from src.database.database import criar_tabelas

def main():
    """Função principal do sistema."""
    print("🚀 Inicializando Sistema de Estoque PetShop")
    
    # 1. Criar tabelas se não existirem
    print("📦 Verificando/Criando tabelas do banco...")
    criar_tabelas()
    
    # 2. Criar usuário admin padrão
    print("👤 Verificando usuário admin padrão...")
    criar_usuario_admin_padrao()
    
    print("✅ Sistema inicializado com sucesso!")
    print("\n📋 Próximos passos:")
    print("   1. Execute o sistema: python -m src.main")
    print("   2. Faça login com: usuário 'admin', senha 'admin123'")

if __name__ == "__main__":
    main()