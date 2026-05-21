"""
database.py — Gerenciamento do banco de dados SQLite.

Cria o schema, insere registros, consulta dados e gerencia
o histórico completo de preços coletados.
"""

import sqlite3
import logging
from datetime import datetime
from contextlib import contextmanager

from config import DB_NAME

logger = logging.getLogger(__name__)


@contextmanager
def get_connection():
    """Context manager que abre e fecha a conexão com o SQLite.

    Yields:
        sqlite3.Connection: Conexão ativa com o banco.

    Raises:
        sqlite3.Error: Se houver falha na conexão.
    """
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except sqlite3.Error as exc:
        conn.rollback()
        logger.error("Erro no banco de dados: %s", exc)
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Cria as tabelas do banco se não existirem.

    Tabelas criadas:
        - precos: histórico de coletas de preços
        - alertas: limites de alerta configurados por produto
    """
    with get_connection() as conn:
        cursor = conn.cursor()

        # Tabela principal de histórico de preços
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS precos (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                nome        TEXT    NOT NULL,
                preco       REAL,
                url         TEXT,
                site        TEXT,
                categoria   TEXT    DEFAULT 'Geral',
                data_coleta TEXT    NOT NULL
            )
        """)

        # Índice para buscas rápidas por nome de produto
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_precos_nome
            ON precos(nome)
        """)

        # Índice para buscas por período
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_precos_data
            ON precos(data_coleta)
        """)

        # Tabela de configuração de alertas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alertas (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                nome        TEXT    NOT NULL UNIQUE,
                limite      REAL    NOT NULL,
                ativo       INTEGER DEFAULT 1,
                criado_em   TEXT    DEFAULT (datetime('now', 'localtime'))
            )
        """)

    logger.info("Banco de dados inicializado com sucesso")


def insert_preco(dado: dict) -> int | None:
    """Insere um registro de preço no banco.

    Args:
        dado: Dicionário com chaves nome, preco, url, site, categoria, data_coleta.

    Returns:
        ID do registro inserido ou None em caso de falha.
    """
    sql = """
        INSERT INTO precos (nome, preco, url, site, categoria, data_coleta)
        VALUES (:nome, :preco, :url, :site, :categoria, :data_coleta)
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, dado)
            return cursor.lastrowid
    except sqlite3.Error as exc:
        logger.error("Erro ao inserir preço: %s", exc)
        return None


def insert_precos_batch(dados: list[dict]) -> list[int]:
    """Insere múltiplos registros de uma vez.

    Args:
        dados: Lista de dicionários com dados de coleta.

    Returns:
        Lista de IDs inseridos (sem None).
    """
    ids = []
    for dado in dados:
        row_id = insert_preco(dado)
        if row_id:
            ids.append(row_id)
    return ids


def get_historico(nome: str | None = None, dias: int = 30) -> list[dict]:
    """Consulta o histórico de preços, opcionalmente filtrado.

    Args:
        nome: Filtra por nome de produto (busca parcial). None = todos.
        dias: Quantos dias de histórico retornar.

    Returns:
        Lista de dicionários com os registros encontrados.
    """
    sql = """
        SELECT id, nome, preco, url, site, categoria, data_coleta
        FROM precos
        WHERE data_coleta >= datetime('now', 'localtime', ?)
    """
    params: list = [f"-{dias} days"]

    if nome:
        sql += " AND nome LIKE ?"
        params.append(f"%{nome}%")

    sql += " ORDER BY data_coleta DESC"

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as exc:
        logger.error("Erro ao consultar histórico: %s", exc)
        return []


def get_ultimo_preco(nome: str) -> dict | None:
    """Retorna o preço mais recente de um produto.

    Args:
        nome: Nome exato ou parcial do produto.

    Returns:
        Dicionário com o registro mais recente ou None.
    """
    sql = """
        SELECT id, nome, preco, url, site, categoria, data_coleta
        FROM precos
        WHERE nome LIKE ?
        ORDER BY data_coleta DESC
        LIMIT 1
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (f"%{nome}%",))
            row = cursor.fetchone()
            return dict(row) if row else None
    except sqlite3.Error as exc:
        logger.error("Erro ao buscar último preço: %s", exc)
        return None


def get_produtos_monitorados() -> list[dict]:
    """Retorna a lista de produtos distintos já coletados, com último preço.

    Returns:
        Lista de dicionários com nome, ultimo_preco, url, site, categoria, ultima_coleta.
    """
    sql = """
        SELECT
            p1.nome,
            p1.preco   AS ultimo_preco,
            p1.url,
            p1.site,
            p1.categoria,
            p1.data_coleta AS ultima_coleta
        FROM precos p1
        INNER JOIN (
            SELECT nome, MAX(data_coleta) AS max_data
            FROM precos
            WHERE preco IS NOT NULL
            GROUP BY nome
        ) p2 ON p1.nome = p2.nome AND p1.data_coleta = p2.max_data
        ORDER BY p1.nome
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as exc:
        logger.error("Erro ao listar produtos monitorados: %s", exc)
        return []


def get_preco_anterior(nome: str) -> dict | None:
    """Retorna o segundo preço mais recente (penúltima coleta) de um produto.

    Útil para comparar com o preço atual e detectar variações.

    Args:
        nome: Nome do produto.

    Returns:
        Dicionário com o registro anterior ou None.
    """
    sql = """
        SELECT id, nome, preco, data_coleta
        FROM precos
        WHERE nome LIKE ? AND preco IS NOT NULL
        ORDER BY data_coleta DESC
        LIMIT 1 OFFSET 1
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (f"%{nome}%",))
            row = cursor.fetchone()
            return dict(row) if row else None
    except sqlite3.Error as exc:
        logger.error("Erro ao buscar preço anterior: %s", exc)
        return None


# ---- CRUD de alertas ----

def insert_alerta(nome: str, limite: float, ativo: bool = True) -> int | None:
    """Insere ou atualiza um limite de alerta para um produto.

    Se já existir um alerta para o mesmo nome, atualiza o limite.

    Args:
        nome: Nome do produto.
        limite: Preço mínimo desejado.
        ativo: Se o alerta está ativo.

    Returns:
        ID do registro ou None em caso de falha.
    """
    sql = """
        INSERT INTO alertas (nome, limite, ativo)
        VALUES (?, ?, ?)
        ON CONFLICT(nome) DO UPDATE SET
            limite = excluded.limite,
            ativo  = excluded.ativo
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (nome, limite, int(ativo)))
            return cursor.lastrowid
    except sqlite3.Error as exc:
        logger.error("Erro ao inserir alerta: %s", exc)
        return None


def get_alertas(ativos_apenas: bool = False) -> list[dict]:
    """Retorna todos os alertas configurados.

    Args:
        ativos_apenas: Se True, retorna apenas alertas ativos.

    Returns:
        Lista de dicionários com dados dos alertas.
    """
    sql = "SELECT id, nome, limite, ativo, criado_em FROM alertas"
    if ativos_apenas:
        sql += " WHERE ativo = 1"
    sql += " ORDER BY nome"

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as exc:
        logger.error("Erro ao consultar alertas: %s", exc)
        return []


def delete_alerta(alerta_id: int) -> bool:
    """Remove um alerta pelo ID.

    Args:
        alerta_id: ID do alerta a ser removido.

    Returns:
        True se removeu, False caso contrário.
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM alertas WHERE id = ?", (alerta_id,))
            return cursor.rowcount > 0
    except sqlite3.Error as exc:
        logger.error("Erro ao deletar alerta: %s", exc)
        return False


def toggle_alerta(alerta_id: int) -> bool:
    """Alterna o status ativo/inativo de um alerta.

    Args:
        alerta_id: ID do alerta.

    Returns:
        True se a operação foi bem-sucedida.
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE alertas SET ativo = CASE WHEN ativo = 1 THEN 0 ELSE 1 END WHERE id = ?",
                (alerta_id,),
            )
            return cursor.rowcount > 0
    except sqlite3.Error as exc:
        logger.error("Erro ao togglear alerta: %s", exc)
        return False
