"""
scraper.py — Módulo de coleta de preços via web scraping.

Utiliza Requests para acessar páginas de e-commerce e BeautifulSoup
para extrair nome, preço e demais informações dos produtos.
Inclui tratamento robusto de erros de conexão e parsing.
"""

import re
import logging
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import DEFAULT_HEADERS, REQUEST_TIMEOUT, REQUEST_RETRY

logger = logging.getLogger(__name__)


def _limpar_preco(texto: str) -> float | None:
    """Converte string de preço em float.

    Exemplos aceitos: 'R$ 1.299,90', '1299.90', 'R$ 1.299,90 à vista'

    Args:
        texto: String bruta contendo o preço.

    Returns:
        Float do preço ou None se não conseguir converter.
    """
    if not texto:
        return None
    # Remove tudo que não é dígito, vírgula ou ponto
    texto = texto.strip()
    # Remove "R$" e similares
    texto = re.sub(r"[Rr$€£]", "", texto)
    texto = texto.replace("à vista", "").strip()
    # Formato brasileiro: 1.299,90 → 1299.90
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")
    # Remove espaços e caracteres restantes
    texto = re.sub(r"[^\d.]", "", texto)
    try:
        return round(float(texto), 2)
    except ValueError:
        return None


def fetch_page(url: str, retries: int = REQUEST_RETRY) -> str | None:
    """Faz a requisição HTTP com retry automático.

    Args:
        url: URL da página a ser acessada.
        retries: Número de tentativas em caso de falha.

    Returns:
        HTML da página ou None se todas as tentativas falharem.
    """
    for tentativa in range(1, retries + 1):
        try:
            response = requests.get(
                url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            logger.warning(
                "Tentativa %d/%d falhou para %s: %s", tentativa, retries, url, exc
            )
    logger.error("Falha definitiva ao acessar %s após %d tentativas", url, retries)
    return None


def _scrape_kabum(produto: dict) -> dict | None:
    """Scraping específico para o site Kabum!.

    O Kabum! pode usar renderização dinâmica, então tentamos
    múltiplos seletores como fallback.

    Args:
        produto: Dicionário com chaves url, seletor_preco, seletor_nome, categoria.

    Returns:
        Dicionário com dados coletados ou None em caso de falha.
    """
    html = fetch_page(produto["url"])
    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")

    # Tenta múltiplos seletores para o preço
    preco_text = None
    seletores_preco = [
        produto.get("seletor_preco", ""),
        "h3.finalPrice",
        "span.regularPrice",
        "meta[itemprop='price']",
        "[data-price]",
    ]
    for seletor in seletores_preco:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            # meta tag usa atributo content
            if el.name == "meta":
                preco_text = el.get("content", "")
            else:
                preco_text = el.get_text(strip=True)
            if preco_text:
                break

    # Tenta múltiplos seletores para o nome
    nome_text = None
    seletores_nome = [
        produto.get("seletor_nome", ""),
        "h1.productName",
        "h1",
        "title",
    ]
    for seletor in seletores_nome:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            nome_text = el.get_text(strip=True)
            if nome_text:
                break

    preco = _limpar_preco(preco_text) if preco_text else None

    if not nome_text:
        nome_text = produto.get("nome", "Desconhecido")

    return {
        "nome": nome_text,
        "preco": preco,
        "url": produto["url"],
        "site": "kabum",
        "categoria": produto.get("categoria", "Geral"),
        "data_coleta": datetime.now().isoformat(),
    }


def _scrape_terabyte(produto: dict) -> dict | None:
    """Scraping específico para o site Terabyte Shop.

    Args:
        produto: Dicionário com chaves url, seletor_preco, seletor_nome, categoria.

    Returns:
        Dicionário com dados coletados ou None em caso de falha.
    """
    html = fetch_page(produto["url"])
    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")

    # Tenta múltiplos seletores para o preço
    preco_text = None
    seletores_preco = [
        produto.get("seletor_preco", ""),
        "span.price",
        "div.product-price span",
        "meta[itemprop='price']",
        "[data-price]",
    ]
    for seletor in seletores_preco:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            if el.name == "meta":
                preco_text = el.get("content", "")
            else:
                preco_text = el.get_text(strip=True)
            if preco_text:
                break

    # Tenta múltiplos seletores para o nome
    nome_text = None
    seletores_nome = [
        produto.get("seletor_nome", ""),
        "h1.product-title",
        "h1",
        "title",
    ]
    for seletor in seletores_nome:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            nome_text = el.get_text(strip=True)
            if nome_text:
                break

    preco = _limpar_preco(preco_text) if preco_text else None

    if not nome_text:
        nome_text = produto.get("nome", "Desconhecido")

    return {
        "nome": nome_text,
        "preco": preco,
        "url": produto["url"],
        "site": "terabyte",
        "categoria": produto.get("categoria", "Geral"),
        "data_coleta": datetime.now().isoformat(),
    }


def _scrape_amazon(produto: dict) -> dict | None:
    """Scraping específico para o site Amazon.com.br.

    A Amazon usa vários seletores dinâmicos para preço, então
    tentamos múltiplos patterns como fallback.

    Args:
        produto: Dicionário com chaves url, seletor_preco, seletor_nome, categoria.

    Returns:
        Dicionário com dados coletados ou None em caso de falha.
    """
    html = fetch_page(produto["url"])
    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")

    # Tenta múltiplos seletores para o preço (Amazon varia bastante)
    preco_text = None
    seletores_preco = [
        produto.get("seletor_preco", ""),
        "span.a-price-whole",
        "span.a-price span.a-offscreen",
        "span.a-price",
        "#priceblock_ourprice",
        "#priceblock_dealprice",
        ".a-color-price",
        "span[data-a-color='price'] span.a-offscreen",
        "meta[itemprop='price']",
    ]
    for seletor in seletores_preco:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            if el.name == "meta":
                preco_text = el.get("content", "")
            else:
                preco_text = el.get_text(strip=True)
            if preco_text:
                break

    # Tenta múltiplos seletores para o nome
    nome_text = None
    seletores_nome = [
        produto.get("seletor_nome", ""),
        "#productTitle",
        "h1.a-size-large",
        "h1",
        "title",
    ]
    for seletor in seletores_nome:
        if not seletor:
            continue
        el = soup.select_one(seletor)
        if el:
            nome_text = el.get_text(strip=True)
            if nome_text:
                break

    preco = _limpar_preco(preco_text) if preco_text else None

    if not nome_text:
        nome_text = produto.get("nome", "Desconhecido")

    return {
        "nome": nome_text,
        "preco": preco,
        "url": produto["url"],
        "site": "amazon",
        "categoria": produto.get("categoria", "Geral"),
        "data_coleta": datetime.now().isoformat(),
    }


# Mapeamento site → função de scraping
SCRAPERS: dict[str, callable] = {
    "kabum": _scrape_kabum,
    "terabyte": _scrape_terabyte,
    "amazon": _scrape_amazon,
}


def scrape_produto(produto: dict) -> dict | None:
    """Coleta dados de um único produto usando o scraper correspondente ao site.

    Args:
        produto: Dicionário de configuração do produto (deve conter 'site').

    Returns:
        Dicionário com dados coletados ou None se a coleta falhar.
    """
    site = produto.get("site", "").lower()
    scraper_fn = SCRAPERS.get(site)

    if not scraper_fn:
        logger.error("Nenhum scraper registrado para o site '%s'", site)
        return None

    try:
        resultado = scraper_fn(produto)
        if resultado:
            logger.info(
                "Coletado: %s — R$ %s (%s)",
                resultado["nome"],
                resultado["preco"],
                site,
            )
        return resultado
    except Exception as exc:
        logger.exception("Erro inesperado ao raspar %s: %s", produto.get("url"), exc)
        return None


def scrape_todos(produtos: list[dict]) -> list[dict]:
    """Coleta dados de todos os produtos da lista de configuração.

    Args:
        produtos: Lista de dicionários com configuração de produtos.

    Returns:
        Lista de resultados bem-sucedidos (sem None).
    """
    resultados = []
    for produto in produtos:
        resultado = scrape_produto(produto)
        if resultado:
            resultados.append(resultado)
    logger.info("Coleta concluída: %d/%d produtos com sucesso", len(resultados), len(produtos))
    return resultados
