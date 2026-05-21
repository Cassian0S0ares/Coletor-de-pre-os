"""
config.py — Configurações globais do Coletor de Preços.

Todas as configurações sensíveis são lidas de variáveis de ambiente
(arquivo .env na raiz do projeto). Este módulo fornece valores padrão
seguros para desenvolvimento local.
"""

import os
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env (se existir)
load_dotenv()


# ---------- Banco de dados ----------
DB_NAME: str = os.getenv("DB_NAME", "precos.db")

# ---------- Scheduler ----------
SCRAPE_INTERVAL_MINUTES: int = int(os.getenv("SCRAPE_INTERVAL_MINUTES", "60"))

# ---------- WhatsApp ----------
WHATSAPP_PHONE: str = os.getenv("WHATSAPP_PHONE", "5511999999999")
WHATSAPP_ENABLED: bool = os.getenv("WHATSAPP_ENABLED", "false").lower() == "true"

# ---------- Requisições HTTP ----------
USER_AGENT: str = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36",
)
REQUEST_TIMEOUT: int = 15  # segundos
REQUEST_RETRY: int = 3

# ---------- Headers padrão ----------
DEFAULT_HEADERS: dict = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

# ---------- Produtos monitorados ----------
# Cada entrada: {nome, url, site, seletor_css_preco, seletor_css_nome, categoria}
PRODUCTS: list[dict] = [
    # ---- Kabum! ----
    {
        "nome": "SSD Kingston A400 480GB",
        "url": "https://www.amazon.com.br/SSD-SATA3-240GB-Kingston-SA400S37/dp/B01N5IB20Q/ref=asc_df_B01N5IB20Q?mcid=d65bb75b898c3e8e82b64f84db3c96b8&hvadid=709884378232&hvpos=&hvnetw=g&hvrand=16273393723937686471&hvpone=&hvptwo=&hvqmt=&hvdev=c&hvdvcmdl=&hvlocint=&hvlocphy=9100193&hvtargid=pla-331198281812&hvocijid=16273393723937686471-B01N5IB20Q-&hvexpln=0&language=pt_BR",
        "site": "amazon",
        "seletor_preco": "h3[class*='finalPrice']",
        "seletor_nome": "h1[class*='productName']",
        "categoria": "Armazenamento",
    },
    {
        "nome": "Monitor LG UltraGear 27GN750",
        "url": "https://www.amazon.com.br/LG-UltraGear-27GS60F-B-FreeSyncTM-DisplayPort/dp/B0DB6DF87Y/ref=asc_df_B0DB6DF87Y?mcid=b1e91fc1ee463d38a06c11e02cdd4eae&hvadid=709884378187&hvpos=&hvnetw=g&hvrand=15225049823034917375&hvpone=&hvptwo=&hvqmt=&hvdev=c&hvdvcmdl=&hvlocint=&hvlocphy=9100193&hvtargid=pla-2424424970367&psc=1&hvocijid=15225049823034917375-B0DB6DF87Y-&hvexpln=0&language=pt_BR",
        "site": "amazon",
        "seletor_preco": "h3[class*='finalPrice']",
        "seletor_nome": "h1[class*='productName']",
        "categoria": "Monitores",
    },
    # ---- Terabyte Shop ----
    {
        "nome": "RTX 4060 Ti 16GB",
        "url": "https://www.kabum.com.br/produto/900231/placa-de-video-msi-geforce-rtx-5060-ti-16gb-shadow-2x-oc-plus-gddr7-912-v535-029",
        "site": "Kabum",
        "seletor_preco": "span[class*='price']",
        "seletor_nome": "h1[class*='product-title']",
        "categoria": "Placas de Vídeo",
    },
    {
        "nome": "Memória RAM Corsair Vengeance 16GB DDR5",
        "url": "https://www.amazon.com.br/Kingston-KF432C16BBK2-16-mem%C3%B3rias-aplic%C3%A1vel/dp/B097K2WBL3/ref=asc_df_B097K2WBL3?mcid=4fa60bd88f9c3bb8b787f79ada9c075f&hvadid=709884378160&hvpos=&hvnetw=g&hvrand=16224341059707363996&hvpone=&hvptwo=&hvqmt=&hvdev=c&hvdvcmdl=&hvlocint=&hvlocphy=1001778&hvtargid=pla-1422529499644&hvocijid=16224341059707363996-B097K2WBL3-&hvexpln=0&language=pt_BR",
        "site": "amazon",
        "seletor_preco": "span[class*='price']",
        "seletor_nome": "h1[class*='product-title']",
        "categoria": "Memórias",
    },
    
]

# ---------- Limites de alerta padrão ----------
# Chave = nome do produto, Valor = preço mínimo desejado
DEFAULT_ALERT_LIMITS: dict[str, float] = {
    "SSD Kingston A400 480GB": 200.00,
    "Monitor LG UltraGear 27GN750": 1500.00,
    "RTX 4060 Ti 16GB": 3200.00,
    "Memória RAM Corsair Vengeance 16GB DDR5": 400.00,
}
