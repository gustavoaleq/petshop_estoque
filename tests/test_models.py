# tests/test_models.py
from datetime import date, timedelta
import sys
import os
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.models.grupo import Grupo
from src.models.fornecedor import Fornecedor
from src.models.produto import Produto
from src.models.usuario import Usuario
from src.models.movimentacao import Movimentacao    

def teste_grupo():
    """Teste básico do grupo"""
    print("🧪 Testando Grupo...")
    try:
        grupo = Grupo(nome="Rações", descricao="Alimentos para pets")
        grupo.salvar()
        print(f"✅ Grupo criado com ID: {grupo.id}")
        return grupo.id
    except Exception as e:
        print(f"❌ Erro no grupo: {e}")
        return None

def teste_fornecedor():
    """Teste básico do fornecedor"""
    print("🧪 Testando Fornecedor...")
    try:
        fornecedor = Fornecedor(
            razao_social="Teste Fornecedor LTDA",
            tipo_inscricao="CNPJ",
            inscricao="00.000.000/0001-00"
        )
        fornecedor.salvar()
        print(f"✅ Fornecedor criado com ID: {fornecedor.id}")
        return fornecedor.id
    except Exception as e:
        print(f"❌ Erro no fornecedor: {e}")
        return None

def teste_usuario():
    """Teste básico do usuário"""
    print("🧪 Testando Usuario...")
    try:
        # Teste de criação
        usuario = Usuario(
            nome="Administrador",
            usuario="admin",
            nivel_acesso="admin"
        )
        usuario.definir_senha("admin123")
        usuario.salvar()
        print(f"✅ Usuário criado com ID: {usuario.id}")
        
        # Teste de autenticação
        usuario_autenticado = Usuario.autenticar("admin", "admin123")
        if usuario_autenticado:
            print(f"✅ Autenticação bem-sucedida: {usuario_autenticado.nome}")
        else:
            print("❌ Falha na autenticação")
        
        # Teste de autenticação falha
        usuario_falso = Usuario.autenticar("admin", "senhaerrada")
        if not usuario_falso:
            print("✅ Autenticação falhou corretamente com senha errada")
        
        return usuario.id
    except Exception as e:
        print(f"❌ Erro no usuário: {e}")
        return None

def teste_produto():
    """Teste básico do produto"""
    print("🧪 Testando Produto...")
    
    # Teste de validação
    try:
        produto_invalido = Produto(descricao="", preco_custo=-10)
        produto_invalido.salvar()
        print("❌ Validação falhou!")
    except ValueError as e:
        print(f"✅ Validação funcionando: {e}")
    
    print("✅ Teste de produto concluído!")

def teste_movimentacao_basico():
    """Teste básico do módulo de movimentação."""
    print("🧪 Testando Movimentacao...")
    
    try:
        # 1. Criar dados de teste
        grupo = Grupo(nome="Teste Movimentacao")
        grupo.salvar()
        
        fornecedor = Fornecedor(
            razao_social="Fornecedor Teste Mov",
            tipo_inscricao="CNPJ", 
            inscricao="11.111.111/0001-11"
        )
        fornecedor.salvar()
        
        produto = Produto(
            descricao="Produto Teste Mov",
            grupo_id=grupo.id,
            fornecedor_id=fornecedor.id,
            preco_custo=10.0,
            preco_venda=20.0
        )
        produto.salvar()
        
        usuario = Usuario.buscar_por_usuario("admin")
        
        # 2. Testar entrada
        mov_entrada = Movimentacao(
            tipo="entrada",
            data_movimentacao=date.today(),
            numero_documento="NF001",
            entidade_id=fornecedor.id,
            usuario_id=usuario.id,
            itens=[{"produto_id": produto.id, "quantidade": 10.0, "preco_unitario": 10.0}]
        )
        mov_entrada.salvar()
        print(f"✅ Entrada criada: {mov_entrada.id}")
        
        # 3. Verificar estoque após entrada
        estoque = mov_entrada._get_estoque_atual(produto.id)
        print(f"✅ Estoque após entrada: {estoque}")
        
        # 4. Testar saída
        mov_saida = Movimentacao(
            tipo="saida",
            data_movimentacao=date.today(),
            numero_documento="Venda001",
            usuario_id=usuario.id,
            itens=[{"produto_id": produto.id, "quantidade": 3.0, "preco_unitario": 20.0}]
        )
        mov_saida.salvar()
        print(f"✅ Saída criada: {mov_saida.id}")
        
        # 5. Verificar estoque após saída
        estoque_final = mov_saida._get_estoque_atual(produto.id)
        print(f"✅ Estoque após saída: {estoque_final}")
        
        # 6. Testar listagem
        movimentacoes = Movimentacao.listar_por_periodo(
            date.today() - timedelta(days=1),
            date.today() + timedelta(days=1)
        )
        print(f"✅ Total de movimentações: {len(movimentacoes)}")
        
        print("✅ Teste de movimentação concluído com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro no teste de movimentação: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Executando testes...")
    grupo_id = teste_grupo()
    fornecedor_id = teste_fornecedor()
    usuario_id = teste_usuario()
    teste_produto()
    teste_movimentacao_basico()