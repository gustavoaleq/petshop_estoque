from src.models.usuario import Usuario

def criar_usuario_admin_padrao():
    """Cria um usuário admin padrão se não existir nenhum usuário."""
    usuarios = Usuario.listar_todos()
    
    if not usuarios:
        admin = Usuario(
            nome="Administrador",
            usuario="admin",
            nivel_acesso="admin"
        )
        admin.definir_senha("admin123")
        admin.salvar()
        print("✅ Usuário admin padrão criado (usuário: admin, senha: admin123)")
        return True
    return False

if __name__ == "__main__":
    criar_usuario_admin_padrao()