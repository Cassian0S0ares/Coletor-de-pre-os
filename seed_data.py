"""
seed_data.py — Gera dados de demonstração para testar o dashboard.

Cria registros simulados de preços ao longo dos últimos 30 dias
para que o dashboard tenha dados para exibir imediatamente,
sem depender de scraping real.
"""

import random
from datetime import datetime, timedelta

from database import init_db, insert_precos_batch, insert_alerta
from config import PRODUCTS, DEFAULT_ALERT_LIMITS

# Preços base para simulação (valores realistas em BRL)
PRECOS_BASE: dict[str, float] = {
    "SSD Kingston A400 480GB": 249.90,
    "Monitor LG UltraGear 27GN750": 1799.00,
    "RTX 4060 Ti 16GB": 3499.00,
    "Memória RAM Corsair Vengeance 16GB DDR5": 479.90,
}


def gerar_dados_demo(dias: int = 30) -> list[dict]:
    """Gera registros de preços simulados para os últimos N dias.

    Para cada produto, gera uma coleta por dia com variação
    aleatória de +/-5% em relação ao preço base.

    Args:
        dias: Quantidade de dias de histórico a gerar.

    Returns:
        Lista de dicionários prontos para insert_precos_batch.
    """
    registros = []
    agora = datetime.now()

    for produto in PRODUCTS:
        nome = produto["nome"]
        base = PRECOS_BASE.get(nome, 100.0)
        preco_corrente = base

        for i in range(dias, 0, -1):
            data = agora - timedelta(days=i, hours=random.randint(0, 23))

            # Variação diária de -3% a +3%
            variacao = random.uniform(-0.03, 0.03)
            preco_corrente = max(base * 0.80, min(base * 1.20, preco_corrente * (1 + variacao)))
            preco_corrente = round(preco_corrente, 2)

            registros.append({
                "nome": nome,
                "preco": preco_corrente,
                "url": produto["url"],
                "site": produto["site"],
                "categoria": produto.get("categoria", "Geral"),
                "data_coleta": data.isoformat(),
            })

    return registros


def seed() -> None:
    """Popula o banco com dados de demonstração e alertas padrão."""
    init_db()

    # Dados de preço
    registros = gerar_dados_demo(dias=30)
    ids = insert_precos_batch(registros)
    print(f"Inseridos {len(ids)} registros de preços simulados.")

    # Alertas padrão
    for nome, limite in DEFAULT_ALERT_LIMITS.items():
        insert_alerta(nome, limite)
    print(f"Inseridos {len(DEFAULT_ALERT_LIMITS)} alertas padrão.")

    print("Banco populado com sucesso!")


if __name__ == "__main__":
    seed()
