"""
main.py — Entry point do Coletor de Preços.

Inicia o scheduler de coleta em uma thread daemon separada
e lança a interface Streamlit em paralelo.
"""

import logging
import subprocess
import sys

from database import init_db
from scheduler import start_scheduler_thread
from config import SCRAPE_INTERVAL_MINUTES

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Ponto de entrada principal do sistema.

    Fluxo:
    1. Inicializa o banco de dados SQLite
    2. Inicia o scheduler em thread daemon (coleta + alertas)
    3. Lança o Streamlit app na thread principal
    """
    logger.info("=" * 50)
    logger.info("Coletor de Preços — Inicializando")
    logger.info("=" * 50)

    # 1. Inicializa banco de dados
    init_db()
    logger.info("Banco de dados pronto")

    # 2. Inicia scheduler em background
    scheduler_thread = start_scheduler_thread(SCRAPE_INTERVAL_MINUTES)
    logger.info(
        "Scheduler rodando em background (intervalo: %d min)",
        SCRAPE_INTERVAL_MINUTES,
    )

    # 3. Lança Streamlit
    logger.info("Iniciando interface Streamlit...")
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true"],
            check=True,
        )
    except KeyboardInterrupt:
        logger.info("Encerrando por Ctrl+C...")
    except subprocess.CalledProcessError as exc:
        logger.error("Streamlit encerrou com erro: %s", exc)
    finally:
        logger.info("Sistema finalizado")


if __name__ == "__main__":
    main()
