"""
alerts.py — Sistema de alertas de preço via WhatsApp.

Verifica se algum produto atingiu o limite configurado e
envia notificação via WhatsApp usando pywhatkit.
Inclui mecanismo anti-spam (cooldown por produto).
"""

import logging
import time

import pywhatkit

from config import WHATSAPP_PHONE, WHATSAPP_ENABLED
from database import get_alertas, get_ultimo_preco, get_preco_anterior

logger = logging.getLogger(__name__)

# Cooldown de 6 horas (em segundos) entre alertas do mesmo produto
COOLDOWN_SEGUNDOS: int = 6 * 3600

# Controle de último envio por produto: {nome: timestamp}
_ultimo_envio: dict[str, float] = {}


def _pode_enviar(nome: str) -> bool:
    """Verifica se já passou o cooldown desde o último alerta para este produto.

    Args:
        nome: Nome do produto.

    Returns:
        True se pode enviar, False se ainda está em cooldown.
    """
    agora = time.time()
    ultimo = _ultimo_envio.get(nome, 0)
    if agora - ultimo < COOLDOWN_SEGUNDOS:
        return False
    return True


def _registrar_envio(nome: str) -> None:
    """Registra o timestamp do envio de alerta para controle de cooldown."""
    _ultimo_envio[nome] = time.time()


def _formatar_mensagem(nome: str, preco_novo: float, preco_anterior: float | None, url: str) -> str:
    """Formata a mensagem de alerta WhatsApp.

    Args:
        nome: Nome do produto.
        preco_novo: Preço atual detectado.
        preco_anterior: Preço anterior (pode ser None).
        url: Link do produto.

    Returns:
        String formatada com todas as informações.
    """
    preco_ant_txt = f"R$ {preco_anterior:.2f}" if preco_anterior else "N/A"
    linhas = [
        "🚨 *ALERTA DE PREÇO!* 🚨",
        "",
        f"📦 *Produto:* {nome}",
        f"💰 *Preço anterior:* {preco_ant_txt}",
        f"🔥 *Preço atual:* R$ {preco_novo:.2f}",
        f"🔗 *Link:* {url}",
        "",
        "O preço atingiu o limite configurado!",
    ]
    return "\n".join(linhas)


def enviar_whatsapp(numero: str, mensagem: str) -> bool:
    """Envia mensagem via WhatsApp usando pywhatkit.

    O pywhatkit abre o WhatsApp Web no navegador e envia a mensagem
    após um delay. Requer que o WhatsApp Web esteja ativo no navegador.

    Args:
        numero: Número com código do país (ex: 5511999999999).
        mensagem: Texto da mensagem.

    Returns:
        True se o envio foi iniciado com sucesso, False caso contrário.
    """
    if not WHATSAPP_ENABLED:
        logger.info("WhatsApp desabilitado — alerta seria enviado para %s", numero)
        return False

    try:
        # pywhatkit envia após 15 segundos (tempo para carregar WA Web)
        pywhatkit.sendwhatmsg_instantly(
            f"+{numero}",
            mensagem,
            wait_time=15,
            tab_close=True,
        )
        logger.info("Mensagem WhatsApp enviada para %s", numero)
        return True
    except Exception as exc:
        logger.error("Erro ao enviar WhatsApp: %s", exc)
        return False


def enviar_preco_manual(nome: str, preco: float, url: str, site: str) -> dict:
    """Envia notificação manual via WhatsApp com o preço atual de um produto.

    Diferente de verificar_alertas, esta função não depende de limites
    nem de cooldown — é uma ação direta do usuário pelo dashboard.

    Args:
        nome: Nome do produto.
        preco: Preço atual do produto.
        url: Link do produto.
        site: Nome do site de origem.

    Returns:
        Dicionário com nome, enviado (bool) e mensagem.
    """
    mensagem = (
        "📊 *PREÇO SOB DEMANDA*\n\n"
        f"📦 *Produto:* {nome}\n"
        f"💰 *Preço atual:* R$ {preco:.2f}\n"
        f"🏪 *Loja:* {site}\n"
        f"🔗 *Link:* {url}\n\n"
        f"⏰ _Consultado agora_"
    )

    enviado = enviar_whatsapp(WHATSAPP_PHONE, mensagem)

    return {
        "nome": nome,
        "enviado": enviado,
        "mensagem": mensagem,
    }


def verificar_alertas() -> list[dict]:
    """Verifica todos os alertas ativos e envia notificação se o limite foi atingido.

    Retorna:
        Lista de dicionários com detalhes dos alertas disparados.
    """
    alertas_ativos = get_alertas(ativos_apenas=True)
    disparados = []

    for alerta in alertas_ativos:
        nome = alerta["nome"]
        limite = alerta["limite"]

        registro = get_ultimo_preco(nome)
        if not registro or registro["preco"] is None:
            continue

        preco_atual = registro["preco"]

        # Verifica se o preço caiu abaixo do limite
        if preco_atual <= limite:
            if not _pode_enviar(nome):
                logger.debug("Alerta para '%s' em cooldown — pulando", nome)
                continue

            # Busca preço anterior para comparar
            anterior = get_preco_anterior(nome)
            preco_ant = anterior["preco"] if anterior else None

            mensagem = _formatar_mensagem(
                nome=nome,
                preco_novo=preco_atual,
                preco_anterior=preco_ant,
                url=registro.get("url", ""),
            )

            enviado = enviar_whatsapp(WHATSAPP_PHONE, mensagem)

            if enviado:
                _registrar_envio(nome)

            disparados.append({
                "nome": nome,
                "limite": limite,
                "preco_atual": preco_atual,
                "preco_anterior": preco_ant,
                "mensagem_enviada": enviado,
            })

            logger.info(
                "Alerta %s para '%s': preço R$%.2f <= limite R$%.2f",
                "enviado" if enviado else "detectado",
                nome,
                preco_atual,
                limite,
            )

    return disparados
