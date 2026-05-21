# Coletor de Preços — Monitoramento Automatizado de E-commerce

Sistema modular de monitoramento de preços que coleta automaticamente dados de sites de e-commerce, armazena histórico em SQLite, exibe dashboard interativo e envia alertas via WhatsApp.

## Estrutura do Projeto

```
Coletor-de-pre-os/
├── .gitignore
├── .env.example          # Template de variáveis de ambiente
├── requirements.txt      # Dependências Python
├── README.md             # Este arquivo
├── config.py             # Configurações globais (URLs, tokens, limites)
├── scraper.py            # Coleta de dados (Requests + BeautifulSoup)
├── database.py           # Gerenciamento do SQLite (schema, CRUD)
├── alerts.py             # Lógica de alertas + integração WhatsApp
├── scheduler.py          # Automação com Schedule (thread separada)
├── app.py                # Interface Streamlit (dashboard)
├── main.py               # Entry point (scheduler + Streamlit)
└── seed_data.py          # Dados de demonstração para testar o dashboard
```

## Funcionalidades

| Funcionalidade | Descrição |
|---|---|
| **Coleta automática** | Scraping periódico de produtos em 2 sites (Kabum, Terabyte) |
| **Histórico SQLite** | Armazenamento completo com data/hora, preço, URL, site, categoria |
| **Dashboard Streamlit** | Tabela de produtos, gráficos interativos, filtros, download CSV |
| **Alertas WhatsApp** | Notificação automática quando preço cai abaixo do limite |
| **Agendamento** | Coleta a cada N minutos (configurável) via Schedule |

## Instalação

### 1. Clone o repositório

```bash
cd Coletor-de-pre-os
```

### 2. Crie e ative um ambiente virtual

```bash
python3 -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com seus valores:

| Variável | Descrição | Padrão |
|---|---|---|
| `WHATSAPP_PHONE` | Número WhatsApp com código do país | `5511999999999` |
| `WHATSAPP_ENABLED` | Habilitar envio de alertas WA | `false` |
| `SCRAPE_INTERVAL_MINUTES` | Intervalo de coleta em minutos | `60` |
| `DB_NAME` | Nome do arquivo SQLite | `precos.db` |

## Execução

### Modo 1: Sistema completo (scheduler + dashboard)

```bash
python main.py
```

Isso inicia:
- **Thread daemon**: scheduler de coleta automática em background
- **Thread principal**: interface Streamlit em `http://localhost:8501`

### Modo 2: Apenas o dashboard

```bash
streamlit run app.py
```

### Modo 3: Popular o banco com dados de demo

Antes de rodar o dashboard pela primeira vez, você pode gerar dados simulados:

```bash
python seed_data.py
```

Isso cria 30 dias de histórico para todos os produtos + alertas padrão.

## Dashboard

O dashboard tem 3 seções acessíveis pela sidebar:

### 📊 Dashboard
- Cards com métricas resumo
- Tabela de produtos monitorados com preço atual
- Gráfico de barras comparativo de preços

### 📈 Histórico
- Gráfico de linha com evolução de preços ao longo do tempo
- Filtro por nome do produto
- Filtro por período (1 a 365 dias)
- Tabela detalhada de registros
- Botão de download em CSV

### 🔔 Alertas
- Formulário para criar/editar alertas de preço
- Botão para carregar limites padrão do `config.py`
- Lista de alertas com toggle ativo/inativo e delete

## Alertas WhatsApp

O sistema usa `pywhatkit` para enviar mensagens via WhatsApp Web.

**Pré-requisitos:**
1. WhatsApp Web logado no navegador padrão
2. `WHATSAPP_ENABLED=true` no `.env`
3. `WHATSAPP_PHONE` com número válido (com código do país)

**Funcionamento:**
- Após cada coleta, o sistema verifica se algum preço caiu abaixo do limite
- Se sim, envia mensagem com: nome do produto, preço anterior, preço atual e link
- Cooldown de 6 horas entre alertas do mesmo produto (anti-spam)

**Exemplo de mensagem:**
```
🚨 *ALERTA DE PREÇO!* 🚨

📦 *Produto:* SSD Kingston A400 480GB
💰 *Preço anterior:* R$ 259,90
🔥 *Preço atual:* R$ 199,90
🔗 *Link:* https://www.kabum.com.br/...

O preço atingiu o limite configurado!
```

## Adicionar Novos Produtos

Edite a lista `PRODUCTS` em `config.py`:

```python
{
    "nome": "Nome do Produto",
    "url": "https://www.site.com.br/produto/123",
    "site": "kabum",           # ou "terabyte"
    "seletor_preco": "h3.finalPrice",
    "seletor_nome": "h1.productName",
    "categoria": "Categoria",
}
```

Para adicionar suporte a um novo site, crie uma função `_scrape_novosite()` em `scraper.py` e registre no dicionário `SCRAPERS`.

## Personalização

- **Intervalo de coleta**: altere `SCRAPE_INTERVAL_MINUTES` no `.env`
- **Limites de alerta**: configure via dashboard ou edite `DEFAULT_ALERT_LIMITS` em `config.py`
- **Cooldown de alertas**: altere `COOLDOWN_SEGUNDOS` em `alerts.py`
- **User-Agent**: altere `USER_AGENT` no `.env` se os sites bloquearem requisições

## Tecnologias

- **Python 3.11+**
- **Requests** — requisições HTTP
- **BeautifulSoup4 + lxml** — parsing de HTML
- **SQLite3** — banco de dados embutido
- **Schedule** — agendamento de tarefas
- **Streamlit** — dashboard interativo
- **Plotly** — gráficos interativos
- **Pandas** — manipulação de dados
- **pywhatkit** — envio de WhatsApp
- **python-dotenv** — variáveis de ambiente
