"""
app.py — Dashboard interativo com Streamlit.

Exibe produtos monitorados, gráficos de variação de preços,
filtro por produto/período e configuração de alertas.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from database import (
    init_db,
    get_produtos_monitorados,
    get_historico,
    get_alertas,
    insert_alerta,
    delete_alerta,
    toggle_alerta,
)
from alerts import enviar_preco_manual
from config import DEFAULT_ALERT_LIMITS, WHATSAPP_ENABLED

st.set_page_config(
    page_title="Coletor de Preços",
    page_icon="📊",
    layout="wide",
)


def _garantir_db() -> None:
    """Garante que o banco foi inicializado (chamado uma vez por sessão)."""
    if "db_init" not in st.session_state:
        init_db()
        st.session_state["db_init"] = True


def _formatar_preco(valor: float | None) -> str:
    """Formata valor float como string de preço BRL."""
    if valor is None:
        return "—"
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


# ---------- Sidebar ----------
_garantir_db()

st.sidebar.title("⚙️ Configurações")
pagina = st.sidebar.radio(
    "Navegação",
    ["📊 Dashboard", "📈 Histórico", "🔔 Alertas"],
    label_visibility="collapsed",
)

# ---------- Dashboard ----------
if pagina == "📊 Dashboard":
    st.title("📊 Dashboard — Produtos Monitorados")
    st.markdown("Visão geral dos produtos com o preço mais recente coletado.")

    produtos = get_produtos_monitorados()

    if not produtos:
        st.info("Nenhum dado coletado ainda. Aguarde o primeiro ciclo do scheduler ou execute `seed_data.py`.")
    else:
        df = pd.DataFrame(produtos)
        df["ultimo_preco_fmt"] = df["ultimo_preco"].apply(_formatar_preco)
        df["ultima_coleta_fmt"] = pd.to_datetime(df["ultima_coleta"], format="mixed").dt.strftime("%d/%m/%Y %H:%M")

        # Métricas resumo
        col1, col2, col3 = st.columns(3)
        col1.metric("Produtos monitorados", len(df))
        col2.metric("Sites rastreados", df["site"].nunique())
        col3.metric("Categorias", df["categoria"].nunique())

        st.divider()

        # Tabela de produtos
        st.subheader("Produtos")
        st.dataframe(
            df[["nome", "ultimo_preco_fmt", "site", "categoria", "ultima_coleta_fmt"]]
            .rename(columns={
                "nome": "Produto",
                "ultimo_preco_fmt": "Preço Atual",
                "site": "Site",
                "categoria": "Categoria",
                "ultima_coleta_fmt": "Última Coleta",
            }),
            use_container_width=True,
            hide_index=True,
        )

        # Cards com botão de envio WhatsApp por produto
        st.subheader("Enviar preço por WhatsApp")
        if not WHATSAPP_ENABLED:
            st.caption("WhatsApp desabilitado — ative WHATSAPP_ENABLED=true no .env para envio real. Abaixo você pode pré-visualizar as mensagens.")

        for idx, row in df.iterrows():
            with st.container(border=True):
                col_info, col_btn = st.columns([5, 2])
                with col_info:
                    st.markdown(
                        f"**{row['nome']}**  \n"
                        f"Preço: {row['ultimo_preco_fmt']}  ·  "
                        f"Site: {row['site']}  ·  "
                        f"Coleta: {row['ultima_coleta_fmt']}"
                    )
                with col_btn:
                    if st.button("📱 Enviar WhatsApp", key=f"wa_{idx}", type="primary", use_container_width=True):
                        if row["ultimo_preco"] is not None:
                            resultado = enviar_preco_manual(
                                nome=row["nome"],
                                preco=row["ultimo_preco"],
                                url=row["url"],
                                site=row["site"],
                            )
                            if resultado["enviado"]:
                                st.toast("Mensagem enviada pelo WhatsApp!", icon="✅")
                            else:
                                st.toast("WhatsApp desabilitado — mensagem gerada mas não enviada", icon="ℹ️")
                                with st.expander("Ver mensagem que seria enviada"):
                                    st.text(resultado["mensagem"])
                        else:
                            st.warning("Sem preço disponível para este produto.")

        # Gráfico de barras — preço por produto
        st.subheader("Comparativo de Preços")
        fig_bar = px.bar(
            df,
            x="nome",
            y="ultimo_preco",
            color="site",
            labels={"nome": "Produto", "ultimo_preco": "Preço (R$)", "site": "Site"},
            title="Preço atual por produto",
            text="ultimo_preco",
        )
        fig_bar.update_traces(texttemplate="R$ %{y:,.2f}", textposition="outside")
        fig_bar.update_layout(xaxis_tickangle=-30)
        st.plotly_chart(fig_bar, use_container_width=True)

# ---------- Histórico ----------
elif pagina == "📈 Histórico":
    st.title("📈 Histórico de Variação de Preços")

    col_filtro1, col_filtro2 = st.columns(2)
    with col_filtro1:
        nome_filtro = st.text_input("Filtrar por nome do produto", "")
    with col_filtro2:
        dias = st.slider("Período (dias)", min_value=1, max_value=365, value=30)

    registros = get_historico(nome=nome_filtro or None, dias=dias)

    if not registros:
        st.warning("Nenhum registro encontrado para os filtros selecionados.")
    else:
        df_hist = pd.DataFrame(registros)
        df_hist["data_coleta"] = pd.to_datetime(df_hist["data_coleta"], format="mixed")

        # Gráfico de linha — evolução de preços
        st.subheader("Evolução de Preços ao Longo do Tempo")
        fig_linha = px.line(
            df_hist,
            x="data_coleta",
            y="preco",
            color="nome",
            markers=True,
            labels={
                "data_coleta": "Data/Hora",
                "preco": "Preço (R$)",
                "nome": "Produto",
            },
            title="Variação de preços por produto",
        )
        st.plotly_chart(fig_linha, use_container_width=True)

        # Tabela de histórico
        st.subheader("Registros detalhados")
        df_hist["preco_fmt"] = df_hist["preco"].apply(_formatar_preco)
        df_hist["data_fmt"] = df_hist["data_coleta"].dt.strftime("%d/%m/%Y %H:%M")
        st.dataframe(
            df_hist[["nome", "preco_fmt", "site", "categoria", "data_fmt"]]
            .rename(columns={
                "nome": "Produto",
                "preco_fmt": "Preço",
                "site": "Site",
                "categoria": "Categoria",
                "data_fmt": "Data/Hora",
            }),
            use_container_width=True,
            hide_index=True,
        )

        # Download CSV
        csv = df_hist[["nome", "preco", "site", "categoria", "data_coleta"]].to_csv(index=False)
        st.download_button(
            "📥 Baixar dados em CSV",
            data=csv,
            file_name="historico_precos.csv",
            mime="text/csv",
        )

# ---------- Alertas ----------
elif pagina == "🔔 Alertas":
    st.title("🔔 Configuração de Alertas de Preço")
    st.markdown("Configure limites de preço para ser notificado via WhatsApp quando o preço cair abaixo do valor desejado.")

    # Formulário para novo alerta
    st.subheader("Adicionar / Atualizar Alerta")
    with st.form("form_alerta"):
        alerta_nome = st.text_input("Nome do produto", placeholder="Ex: SSD Kingston A400 480GB")
        alerta_limite = st.number_input("Preço limite (R$)", min_value=0.01, step=10.0, format="%.2f")
        alerta_ativo = st.checkbox("Ativo", value=True)
        submitted = st.form_submit_button("Salvar alerta")

        if submitted and alerta_nome:
            insert_alerta(alerta_nome, alerta_limite, alerta_ativo)
            st.success(f"Alerta salvo: '{alerta_nome}' — limite R$ {alerta_limite:,.2f}")
            st.rerun()

    # Botão para carregar limites padrão
    st.divider()
    if st.button("📥 Carregar limites padrão do config.py"):
        for nome, limite in DEFAULT_ALERT_LIMITS.items():
            insert_alerta(nome, limite)
        st.success(f"{len(DEFAULT_ALERT_LIMITS)} alertas padrão carregados!")
        st.rerun()

    # Lista de alertas existentes
    st.subheader("Alertas Configurados")
    alertas = get_alertas()

    if not alertas:
        st.info("Nenhum alerta configurado. Adicione acima ou carregue os padrões.")
    else:
        for alerta in alertas:
            col_a, col_b, col_c, col_d = st.columns([4, 2, 1, 1])
            with col_a:
                status = "🟢" if alerta["ativo"] else "🔴"
                st.markdown(f"{status} **{alerta['nome']}**")
            with col_b:
                st.markdown(f"Limite: R$ {alerta['limite']:,.2f}")
            with col_c:
                if st.button("🔄", key=f"toggle_{alerta['id']}"):
                    toggle_alerta(alerta["id"])
                    st.rerun()
            with col_d:
                if st.button("🗑️", key=f"delete_{alerta['id']}"):
                    delete_alerta(alerta["id"])
                    st.rerun()
