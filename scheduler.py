"""
scheduler.py — Automação de coleta com Schedule.

Executa a coleta de preços em intervalos configuráveis e
verifica alertas automaticamente. Projetado para rodar
em uma thread separada, sem bloquear a interface Streamlit.
"""

import logging
import threading
import time

import schedule

from config import PRODUCTS, SCRAPE_INTERVAL_MINUTES
from scraper import scrape_todos
from database import insert_precos_batch
from alerts import verificar_alertas

logger = logging.getLogger(__name__)


def _job_coleta() -> None:
    """Job executado pelo scheduler: coleta preços, salva no banco e verifica alertas."""
    logger.info("Iniciando ciclo de coleta automática...")
    try:
        resultados = scrape_todos(PRODUCTS)
        if resultados:
            ids = insert_precos_batch(resultados)
            logger.info("%d registros salvos no banco", len(ids))
        else:
            logger.warning("Nenhum produto coletado neste ciclo")

        # Verifica alertas após cada coleta
        disparados = verificar_alertas()
        if disparados:
            logger.info("%d alerta(s) disparado(s)", len(disparados))

    except Exception as exc:
        logger.exception("Erro no ciclo de coleta automática: %s", exc)


def run_scheduler(intervalo_minutos: int = SCRAPE_INTERVAL_MINUTES) -> None:
    """Configura e roda o scheduler em loop contínuo.

    Executa a coleta imediatamente na primeira chamada e depois
    a cada intervalo_minutos.

    Args:
        intervalo_minutos: Intervalo entre coletas (padrão da config).
    """
    # Coleta imediata na inicialização
    logger.info("Executando coleta inicial...")
    _job_coleta()

    # Agenda coletas periódicas
    schedule.every(intervalo_minutos).minutes.do(_job_coleta)
    logger.info(
        "Scheduler configurado: coleta a cada %d minuto(s)",
        intervalo_minutos,
    )

    # Loop principal do scheduler
    while True:
        schedule.run_pending()
        time.sleep(1)


def start_scheduler_thread(intervalo_minutos: int = SCRAPE_INTERVAL_MINUTES) -> threading.Thread:
    """Inicia o scheduler em uma thread daemon separada.

    A thread daemon é encerrada automaticamente quando o processo
    principal termina, sem necessidade de join().

    Args:
        intervalo_minutos: Intervalo entre coletas em minutos.

    Returns:
        Thread do scheduler (já iniciada).
    """
    thread = threading.Thread(
        target=run_scheduler,
        args=(intervalo_minutos,),
        daemon=True,
        name="scheduler-coleta",
    )
    thread.start()
    logger.info("Thread do scheduler iniciada (daemon)")
    return thread
