# =============================================================================
# MONITORAMENTO DE DASHBOARDS - PADRÃO DA EMPRESA
# =============================================================================

# Objetivo:
# Monitorar disponibilidade dos dashboards publicados no Streamlit.

# Ferramenta:
# https://uptimerobot.com

# Processo:
# 1. Publicar dashboard no Streamlit Cloud
# 2. Copiar URL pública do dashboard
# 3. Criar monitor HTTP(s) no UptimeRobot
# 4. Intervalo de checagem: 5 minutos
# 5. Validar status "UP"

# Estrutura recomendada:
#
# Cliente A
#   MG001 -> Dashboard -> UptimeRobot
#   MG002 -> Dashboard -> UptimeRobot
#   MG003 -> Dashboard -> UptimeRobot
#
# Cliente B
#   MG010 -> Dashboard -> UptimeRobot
#   MG011 -> Dashboard -> UptimeRobot

# Convenção de nomes:
# Monitor = Nome do equipamento
#
# Exemplo:
# MG001
# MG002
# MG003

# Links importantes:
#
# Dashboard Streamlit:
# https://xxxx.streamlit.app
#
# Painel UptimeRobot:
# https://dashboard.uptimerobot.com

# Plano gratuito:
# Até 50 monitores por conta

# Benefícios:
# - Detectar queda de dashboard
# - Histórico de disponibilidade
# - Alertas automáticos
# - Gestão centralizada dos equipamentos

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from streamlit_autorefresh import st_autorefresh
from datetime import datetime

# ==================================
# CONFIGURAÇÃO
# ==================================

st.set_page_config(
    page_title="APP GÁS",
    page_icon="app_gas_icon.png",
    layout="wide"
)

st.markdown(""" 
<style>

#MainMenu {
    visibility: hidden;
}

header {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

.block-container {
    padding-top: 0.5rem;
    padding-bottom: 1rem;
}

[data-testid="stMetric"]{
    border-radius:15px;
    padding:15px;
    box-shadow:0 0 8px rgba(0,0,0,0.10);
}

</style>
""", unsafe_allow_html=True)

USERNAME = st.secrets["USERNAME"]
AIO_KEY = st.secrets["AIO_KEY"]

HEADERS = {
    "X-AIO-Key": AIO_KEY
}

LIMITE_HISTORICO = 500


# ==================================
# AUTENTICAÇÃO GOOGLE - APP GÁS
# ==================================

st.title("📡 APP GÁS")
st.subheader("Acesso restrito")

if not st.user.is_logged_in:

    st.write("Entre com sua conta Google.")

    st.button(
        "🔐 Entrar com Google",
        on_click=st.login
    )

    st.stop()

 


# ==================================
# AUTO REFRESH
# ==================================

st_autorefresh(
    interval=10000,
    key="refresh"
)

# ==================================
# FUNÇÕES
# ==================================


@st.cache_data(ttl=30)
def ler_feed(feed):

    url = (
        f"https://io.adafruit.com/api/v2/"
        f"{USERNAME}/feeds/{feed}/data?limit=1"
    )

    try:

        resposta = requests.get(
            url,
            headers=HEADERS,
            timeout=3
        )

        if resposta.status_code == 200:

            dados = resposta.json()

            if len(dados) > 0:

                valor = dados[0].get("value")

                if valor is not None and str(valor).strip():
                    return str(valor).strip()

                return "Aguardando dados"

            return "Aguardando dados"

        return f"Erro HTTP {resposta.status_code}"

    except Exception as e:

        return "Erro de conexão"




@st.cache_data(ttl=30)
def historico_feed(feed, limite=LIMITE_HISTORICO):

    url = (
        f"https://io.adafruit.com/api/v2/"
        f"{USERNAME}/feeds/{feed}/data?limit={limite}"
    )

    try:

        resposta = requests.get(
            url,
            headers=HEADERS,
            timeout=3
        )

        if resposta.status_code != 200:
            return pd.DataFrame()

        dados = resposta.json()

        df = pd.DataFrame(dados)

        if not df.empty:

            if feed != "alerta":
                df["value"] = pd.to_numeric(
                    df["value"],
                    errors="coerce"
                )

            df["created_at"] = (
                pd.to_datetime(
                    df["created_at"],
                    utc=True
                )
                .dt.tz_convert(
                    "America/Sao_Paulo"
                )
            )

            df = df.sort_values(
                "created_at"
            )

        return df

    except Exception:

        return pd.DataFrame()

# ==================================
# CADASTRO DE EQUIPAMENTOS
# ==================================

EQUIPAMENTOS = {
    "MG002": {
        "grupo": "mg002"
    },

    "Default": {
        "grupo": "default"
    },

    "MG004": {
        "grupo": "MG004"
    }
}


# ==================================
# CONTROLE DE ACESSO E EQUIPAMENTO
# ==================================

email_usuario = st.user.email.lower()

usuarios = {
    email.lower(): dados
    for email, dados in st.secrets["usuarios"].items()
}

# Verificar se o usuário está cadastrado
if email_usuario not in usuarios:
    st.error("Acesso não autorizado ao APP GÁS.")
    st.button("🚪 Sair", on_click=st.logout)
    st.stop()

# Dados do usuário
dados_usuario = usuarios[email_usuario]

CLIENTE = dados_usuario["cliente"]
EQUIPAMENTOS_PERMITIDOS = dados_usuario["equipamentos"]

# Filtrar equipamentos autorizados
opcoes = [
    equipamento
    for equipamento in EQUIPAMENTOS_PERMITIDOS
    if equipamento in EQUIPAMENTOS
]

if not opcoes:
    st.error("Nenhum equipamento autorizado encontrado.")
    st.stop()

# Seleção do equipamento
EQUIPAMENTO = st.sidebar.selectbox(
    "Selecione seu equipamento",
    opcoes
)

# Identificar grupo Adafruit IO
GRUPO = EQUIPAMENTOS[EQUIPAMENTO]["grupo"]
st.sidebar.caption(f"Grupo Adafruit: {GRUPO}")

# Identificação do usuário
st.sidebar.success(f"Usuário: {email_usuario}")
st.sidebar.caption(f"Cliente: {CLIENTE}")

st.sidebar.button(
    "🚪 Sair",
    on_click=st.logout
)

# ==================================
# LEITURA DOS FEEDS
# ==================================

peso = ler_feed(f"{GRUPO}.pesokg")
disponivel = ler_feed(f"{GRUPO}.utilizadopct")
alerta = ler_feed(f"{GRUPO}.alerta")

df_peso = historico_feed(f"{GRUPO}.pesokg")
df_disponivel = historico_feed(f"{GRUPO}.utilizadopct")
df_alerta = historico_feed(f"{GRUPO}.alerta")

st.write("DEBUG - Grupo:", GRUPO)
st.write("DEBUG - Feed peso:", f"{GRUPO}.pesokg")
st.write("DEBUG - Peso recebido:", peso)
st.write("DEBUG - Feed disponivel:", f"{GRUPO}.utilizadopct")
st.write("DEBUG - Disponível recebido:", disponivel)
st.write("DEBUG - Feed alerta:", f"{GRUPO}.alerta")
st.write("DEBUG - Alerta recebido:", alerta)

# ==================================
# CABEÇALHO
# ==================================

st.title("📡 APP GÁS")
st.caption(f"Cliente: {CLIENTE}")

st.subheader(f"📡 {EQUIPAMENTO}")

st.caption(
    "Monitoramento Inteligente de GLP"
)

# Heartbeat

st.caption(
    f"💓 Online: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
)

st.divider()


# ==================================
# STATUS
# ==================================

st.subheader("📊 Status Atual")

try:
    st.metric(
        "⚖️ Peso Atual",
        f"{float(peso):.2f} kg"
    )
except:
    st.metric(
        "⚖️ Peso Atual",
        peso
    )

try:
    st.metric(
        "🛢️ GLP Disponível",
        f"{float(disponivel):.2f}%"
    )
except:
    st.metric(
        "🛢️ GLP Disponível",
        disponivel
    )

# ALERTA - INDEPENDENTE DOS OUTROS CAMPOS
st.metric(
    "🚨 Alerta",
    alerta
)
st.success(
    "🟢 Sistema Online"
)


# ==================================
# STATUS DAS LEITURAS
# ==================================

if not df_peso.empty:

    minutos = (
        datetime.now(
            df_peso["created_at"].dt.tz
        ) -
        df_peso["created_at"].max()
    ).total_seconds() / 60

    if minutos < 5:

        st.success(
            f"🟢 Dados atualizados ({minutos:.0f} min)"
        )

    elif minutos < 30:

        st.warning(
            f"🟡 Dados atrasados ({minutos:.0f} min)"
        )

    else:

        st.error(
            f"🔴 Sem atualização há {minutos:.0f} min"
        )

# ==================================
# ULTIMA LEITURA
# ==================================

if not df_peso.empty:

    ultima = (
        df_peso["created_at"]
        .max()
        .strftime("%d/%m/%Y %H:%M:%S")
    )

    st.caption(
        f"🕒 Última leitura recebida: {ultima}"
    )

st.divider()

# ==================================
# HISTÓRICO DE PESO
# ==================================

with st.expander("📈 Histórico de Peso"):

    if not df_peso.empty:

        fig = px.line(
            df_peso,
            x="created_at",
            y="value"
        )

        fig.update_layout(
            height=350,
            xaxis_title="Horário",
            yaxis_title="Peso (kg)"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

# ==================================
# HISTÓRICO GLP
# ==================================

with st.expander("🛢️ Histórico de GLP"):

    if not df_disponivel.empty:

        fig = px.area(
            df_disponivel,
            x="created_at",
            y="value"
        )

        fig.update_layout(
            height=350,
            xaxis_title="Horário",
            yaxis_title="GLP (%)"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

# ==================================
# ALERTAS
# ==================================

with st.expander("🚨 Alertas e Eventos"):

    if not df_alerta.empty:

        mapa_cores = {
            "Normal": "#2ecc71",
            "Atenção": "#f1c40f",
            "Alerta": "#e74c3c"
        }

        fig = px.scatter(
            df_alerta,
            x="created_at",
            y=["Status"] * len(df_alerta),
            color="value",
            color_discrete_map=mapa_cores
        )

        fig.update_layout(
            height=220,
            yaxis_title=""
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        alertas_reais = df_alerta[
            df_alerta["value"] != "Normal"
        ]

        if not alertas_reais.empty:

            tabela = (
                alertas_reais[
                    ["created_at", "value"]
                ]
                .sort_values(
                    by="created_at",
                    ascending=False
                )
                .rename(
                    columns={
                        "created_at": "Horário",
                        "value": "Status"
                    }
                )
            )

            st.dataframe(
                tabela,
                width="stretch",
                hide_index=True
            )