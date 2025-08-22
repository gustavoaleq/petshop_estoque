# src/database/database.py
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "database" / "petshop_estoque.db"

# Garante que o diretório existe
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

class Database:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path

    def __enter__(self):
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        return self.conn.cursor()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.commit()
        self.conn.close()

# src/database/database.py (adicione esta função)
def atualizar_schema():
    """Atualiza o schema do banco para versões mais recentes."""
    try:
        with Database() as cursor:
            # Verifica se a coluna 'salt' já existe na tabela usuarios
            cursor.execute("PRAGMA table_info(usuarios)")
            colunas = [coluna['name'] for coluna in cursor.fetchall()]
            
            if 'salt' not in colunas:
                print("🔄 Adicionando coluna 'salt' na tabela usuarios...")
                cursor.execute("ALTER TABLE usuarios ADD COLUMN salt TEXT NOT NULL DEFAULT ''")
                print("✅ Coluna 'salt' adicionada com sucesso!")
                
                # Atualiza os usuários existentes com um salt padrão
                cursor.execute("UPDATE usuarios SET salt = 'temp_salt' WHERE salt = ''")
                print("✅ Usuários existentes atualizados com salt temporário.")
                
            # Você pode adicionar outras atualizações de schema aqui no futuro
            
        return True
    except sqlite3.Error as error:
        print(f"❌ Erro ao atualizar schema: {error}")
        return False

# src/database/database.py (atualize a função criar_tabelas)
def criar_tabelas():
    """Cria todas as tabelas do banco de dados e atualiza o schema."""
    sql_script = """
    CREATE TABLE IF NOT EXISTS grupos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL UNIQUE,
        descricao TEXT
    );

    CREATE TABLE IF NOT EXISTS fornecedores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        razao_social TEXT NOT NULL,
        nome_fantasia TEXT,
        tipo_inscricao TEXT NOT NULL,
        inscricao TEXT NOT NULL UNIQUE,
        ativo INTEGER DEFAULT 1,
        cep TEXT,
        endereco TEXT,
        bairro TEXT,
        cidade TEXT,
        uf TEXT,
        telefone TEXT,
        email TEXT,
        contato TEXT,
        observacao TEXT,
        metodo_pagamento TEXT,
        dias_pagamento INTEGER
    );

    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        descricao TEXT NOT NULL,
        codigo_barras TEXT UNIQUE,
        grupo_id INTEGER NOT NULL,
        fornecedor_id INTEGER,
        peso_kg REAL DEFAULT 0,
        peso_liq_kg REAL DEFAULT 0,
        estoque_minimo REAL DEFAULT 0,
        quantidade_de_compra REAL DEFAULT 0,
        preco_custo REAL DEFAULT 0.0,
        preco_venda REAL DEFAULT 0.0,
        porc_venda REAL DEFAULT 0.0,
        marca_produto TEXT,
        data_validade DATE,
        caminho_foto TEXT,
        FOREIGN KEY (grupo_id) REFERENCES grupos (id),
        FOREIGN KEY (fornecedor_id) REFERENCES fornecedores (id)
    );

    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        usuario TEXT NOT NULL UNIQUE,
        senha_hash TEXT NOT NULL,
        nivel_acesso TEXT DEFAULT 'usuario',
        salt TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS movimentacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT NOT NULL,
        data_movimentacao DATE NOT NULL,
        data_competencia DATE NOT NULL,
        nota_fiscal TEXT,
        valor_nota_fiscal REAL DEFAULT 0.0,
        entidade_id INTEGER,
        usuario_id INTEGER NOT NULL,
        observacoes TEXT,
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
    );

    CREATE TABLE IF NOT EXISTS movimentacao_itens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        movimentacao_id INTEGER NOT NULL,
        produto_id INTEGER NOT NULL,
        quantidade REAL NOT NULL,
        preco_unitario REAL NOT NULL,
        FOREIGN KEY (movimentacao_id) REFERENCES movimentacoes (id) ON DELETE CASCADE,
        FOREIGN KEY (produto_id) REFERENCES produtos (id)
    );
    """
    
    try:
        with Database() as cursor:
            cursor.executescript(sql_script)
        print("✅ Tabelas criadas/verificadas com sucesso!")
        
        # Atualiza o schema para versões mais recentes
        atualizar_schema()
        
        return True
    except sqlite3.Error as error:
        print(f"❌ Erro ao criar tabelas: {error}")
        return False