from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

# 1. Configuração da Página
st.set_page_config(
    page_title="Control Desk Analytics | Operação de TI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# 2. Carregamento dos Dados com Cache (para performance)
@st.cache_data
def load_processed_data() -> pd.DataFrame:
    base_dir = Path(__file__).resolve().parent.parent
    csv_path = base_dir / "data" / "processed" / "chamados_tratados.csv"

    if not csv_path.exists():
        st.error(
            f"Arquivo tratado não encontrado em: {csv_path}. Execute o pipeline ETL primeiro."
        )
        st.stop()

    df = pd.read_csv(csv_path)
    df["reportdate"] = pd.to_datetime(df["reportdate"])
    df["actualfinish"] = pd.to_datetime(df["actualfinish"])
    return df


df = load_processed_data()

# 3. Barra Lateral (Filtros Interativos)
st.sidebar.header("🔍 Filtros da Operação")

min_date = df["reportdate"].min().date()
max_date = df["reportdate"].max().date()

periodo = st.sidebar.date_input(
    "Período de Abertura",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

status_disponiveis = sorted(df["status"].unique())
status_selecionados = st.sidebar.multiselect(
    "Status do Chamado", options=status_disponiveis, default=status_disponiveis
)

grupos_disponiveis = sorted(df["grupo_atendimento"].unique())
grupos_selecionados = st.sidebar.multiselect(
    "Grupo Solucionador", options=grupos_disponiveis, default=[]
)

categorias_disponiveis = sorted(df["categoria"].unique())
categorias_selecionadas = st.sidebar.multiselect(
    "Categoria de Serviço", options=categorias_disponiveis, default=[]
)

# Aplicação dos filtros
df_filtered = df[df["status"].isin(status_selecionados)].copy()

if isinstance(periodo, tuple) and len(periodo) == 2:
    df_filtered = df_filtered[
        (df_filtered["reportdate"].dt.date >= periodo[0])
        & (df_filtered["reportdate"].dt.date <= periodo[1])
    ]

if grupos_selecionados:
    df_filtered = df_filtered[
        df_filtered["grupo_atendimento"].isin(grupos_selecionados)
    ]

if categorias_selecionadas:
    df_filtered = df_filtered[df_filtered["categoria"].isin(categorias_selecionadas)]

if df_filtered.empty:
    st.warning("Nenhum chamado encontrado com os filtros selecionados.")
    st.stop()

# 4. Cabeçalho e Resumo Executivo (KPIs Principais)
st.title("📊 Painel Executivo — Operação Control Desk")
st.markdown(
    "Monitoramento de volume, tempo de resolução, produtividade e gargalos operacionais de ITSM."
)
st.divider()

total_chamados = len(df_filtered)
fechados = df_filtered[
    df_filtered["status"].isin(["FECHADO", "CLOSED", "RESOLVED", "RESOLVIDO"])
]
em_aberto = df_filtered[
    ~df_filtered["status"].isin(
        ["FECHADO", "CLOSED", "RESOLVED", "RESOLVIDO", "CANCELADA", "CANCELLED"]
    )
]
cancelados = df_filtered[df_filtered["status"].isin(["CANCELADA", "CANCELLED"])]

tma_horas = df_filtered["tempo_resolucao_horas"].mean()
mediana_horas = df_filtered["tempo_resolucao_horas"].median()
taxa_resolucao = (len(fechados) / total_chamados * 100) if total_chamados > 0 else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total de Chamados", f"{total_chamados:,}".replace(",", "."))
col2.metric(
    "Encerrados",
    f"{len(fechados):,}".replace(",", "."),
    f"{taxa_resolucao:.1f}% do total",
)
col3.metric("Backlog (Em Aberto)", f"{len(em_aberto):,}".replace(",", "."))
col4.metric("Tempo Médio (TMA)", f"{tma_horas:.1f} h" if pd.notna(tma_horas) else "N/A")
col5.metric(
    "Mediana de Resolução",
    f"{mediana_horas:.1f} h" if pd.notna(mediana_horas) else "N/A",
)

st.divider()

# 5. Volume por Status & Categorias de Serviço
c1, c2 = st.columns([1, 1.4])

with c1:
    st.subheader("📌 Volume por Status")
    status_counts = df_filtered["status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Quantidade"]
    fig_status = px.pie(
        status_counts,
        names="Status",
        values="Quantidade",
        hole=0.45,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig_status.update_traces(textposition="inside", textinfo="percent+label")
    fig_status.update_layout(showlegend=False, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_status, use_container_width=True)

with c2:
    st.subheader("🗂️ Top Categorias de Serviço")
    cat_counts = df_filtered["categoria"].value_counts().head(10).reset_index()
    cat_counts.columns = ["Categoria", "Chamados"]
    fig_cat = px.bar(
        cat_counts.sort_values("Chamados", ascending=True),
        x="Chamados",
        y="Categoria",
        orientation="h",
        text="Chamados",
        color="Chamados",
        color_continuous_scale="Blues",
    )
    fig_cat.update_layout(
        coloraxis_showscale=False, margin=dict(t=20, b=20, l=20, r=20)
    )
    st.plotly_chart(fig_cat, use_container_width=True)

st.divider()

# 6. Desempenho x Gargalos por Grupo Solucionador
st.subheader("🏢 Distribuição e Tempo Médio por Grupo (Desempenho x Gargalos)")
g1, g2 = st.columns(2)

grupo_stats = (
    df_filtered.groupby("grupo_atendimento")
    .agg(
        total_chamados=("ticketid", "count"),
        tempo_medio_horas=("tempo_resolucao_horas", "mean"),
    )
    .reset_index()
)

with g1:
    top_grupos_vol = grupo_stats.sort_values("total_chamados", ascending=False).head(12)
    fig_grp_vol = px.bar(
        top_grupos_vol.sort_values("total_chamados", ascending=True),
        x="total_chamados",
        y="grupo_atendimento",
        orientation="h",
        title="Volume de Chamados por Grupo (Top 12)",
        labels={"total_chamados": "Qtd. Chamados", "grupo_atendimento": "Grupo"},
        text="total_chamados",
        color_discrete_sequence=["#2E86AB"],
    )
    fig_grp_vol.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig_grp_vol, use_container_width=True)

with g2:
    # Filtra grupos com pelo menos 5 chamados encerrados para evitar distorção estatística
    grupos_validos = grupo_stats[grupo_stats["total_chamados"] >= 5].dropna(
        subset=["tempo_medio_horas"]
    )
    gargalos = grupos_validos.sort_values("tempo_medio_horas", ascending=False).head(12)
    fig_grp_tma = px.bar(
        gargalos.sort_values("tempo_medio_horas", ascending=True),
        x="tempo_medio_horas",
        y="grupo_atendimento",
        orientation="h",
        title="Maior Tempo Médio de Resolução em Horas (Gargalos - mín. 5 chamados)",
        labels={"tempo_medio_horas": "Tempo Médio (h)", "grupo_atendimento": "Grupo"},
        text=gargalos.sort_values("tempo_medio_horas", ascending=True)[
            "tempo_medio_horas"
        ].round(1),
        color="tempo_medio_horas",
        color_continuous_scale="OrRd",
    )
    fig_grp_tma.update_layout(coloraxis_showscale=False, margin=dict(t=40, b=20))
    st.plotly_chart(fig_grp_tma, use_container_width=True)

st.divider()

# 7. Produtividade por Executor & Solicitantes Mais Demandantes
st.subheader("👥 Produtividade por Executor e Maiores Solicitantes")
p1, p2 = st.columns(2)

with p1:
    df_exec = df_filtered[df_filtered["executor"] != "Sem Executor"]
    exec_counts = df_exec["executor"].value_counts().head(12).reset_index()
    exec_counts.columns = ["Executor", "Chamados"]
    fig_exec = px.bar(
        exec_counts.sort_values("Chamados", ascending=True),
        x="Chamados",
        y="Executor",
        orientation="h",
        title="Top 12 Executores por Volume Atendido",
        text="Chamados",
        color_discrete_sequence=["#1B998B"],
    )
    fig_exec.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig_exec, use_container_width=True)

with p2:
    df_sol = df_filtered[df_filtered["solicitante"] != "Não Informado"]
    sol_counts = df_sol["solicitante"].value_counts().head(12).reset_index()
    sol_counts.columns = ["Solicitante", "Chamados"]
    fig_sol = px.bar(
        sol_counts.sort_values("Chamados", ascending=True),
        x="Chamados",
        y="Solicitante",
        orientation="h",
        title="Top 12 Solicitantes Mais Demandantes",
        text="Chamados",
        color_discrete_sequence=["#ED217C"],
    )
    fig_sol.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig_sol, use_container_width=True)

st.divider()

# 8. Análise Temporal (Dia da Semana e Horário de Pico)
st.subheader("⏰ Análise Temporal — Sazonalidade Semanal e Horário de Pico")
t1, t2 = st.columns(2)

with t1:
    dias_df = (
        df_filtered.groupby(["dia_semana_num", "dia_semana"])
        .size()
        .reset_index(name="Chamados")
        .sort_values("dia_semana_num")
    )
    fig_dia = px.bar(
        dias_df,
        x="dia_semana",
        y="Chamados",
        title="Volume de Chamados por Dia da Semana",
        labels={"dia_semana": "Dia da Semana", "Chamados": "Qtd. Chamados"},
        text="Chamados",
        color_discrete_sequence=["#5C4D7D"],
    )
    fig_dia.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig_dia, use_container_width=True)

with t2:
    horas_df = (
        df_filtered.groupby("hora_abertura")
        .size()
        .reset_index(name="Chamados")
        .sort_values("hora_abertura")
    )
    fig_hora = px.area(
        horas_df,
        x="hora_abertura",
        y="Chamados",
        title="Curva de Abertura por Hora do Dia (Horário de Pico)",
        labels={"hora_abertura": "Hora do Dia (0h - 23h)", "Chamados": "Qtd. Chamados"},
        markers=True,
        color_discrete_sequence=["#FF9F1C"],
    )
    fig_hora.update_xaxes(dtick=1)
    fig_hora.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig_hora, use_container_width=True)

st.divider()

# 9. Principais Insights Executivos (Gerados Dinamicamente sobre os Dados Filtrados)
st.subheader("💡 Principais Insights Executivos")

top_grupo = grupo_stats.sort_values("total_chamados", ascending=False).iloc[0]
pct_top_grupo = (top_grupo["total_chamados"] / total_chamados) * 100

gargalo_principal = (
    grupos_validos.sort_values("tempo_medio_horas", ascending=False).iloc[0]
    if not grupos_validos.empty
    else None
)
top_categoria = cat_counts.iloc[0] if not cat_counts.empty else None
hora_pico = (
    horas_df.sort_values("Chamados", ascending=False).iloc[0]
    if not horas_df.empty
    else None
)
dia_pico = (
    dias_df.sort_values("Chamados", ascending=False).iloc[0]
    if not dias_df.empty
    else None
)
top_executor = exec_counts.iloc[0] if not exec_counts.empty else None

insight_col1, insight_col2 = st.columns(2)

with insight_col1:
    st.info(
        f"**1. Concentração Operacional:** O grupo **{top_grupo['grupo_atendimento']}** absorve "
        f"**{top_grupo['total_chamados']} chamados** (**{pct_top_grupo:.1f}%** de toda a demanda filtrada), "
        f"sendo a principal linha de frente da operação."
    )
    if gargalo_principal is not None:
        st.warning(
            f"**2. Ponto de Atenção (Gargalo):** Entre os grupos com volume relevante, "
            f"**{gargalo_principal['grupo_atendimento']}** apresenta o maior tempo médio de resolução "
            f"(**{gargalo_principal['tempo_medio_horas']:.1f} horas**), indicando necessidade de revisão de fila ou complexidade técnica."
        )
    if top_categoria is not None:
        st.success(
            f"**3. Principal Ofensor de Demanda:** A categoria **{top_categoria['Categoria']}** lidera as solicitações "
            f"com **{top_categoria['Chamados']} registros**, representando uma oportunidade clara para automação ou base de conhecimento."
        )

with insight_col2:
    if dia_pico is not None and hora_pico is not None:
        st.info(
            f"**4. Janela Crítica de Atendimento:** O pico de abertura ocorre às **{int(hora_pico['hora_abertura'])}:00h** "
            f"({hora_pico['Chamados']} chamados), e o dia mais demandante da semana é **{dia_pico['dia_semana']}** "
            f"({dia_pico['Chamados']} chamados). Recomenda-se reforço de escala nessa janela."
        )
    if top_executor is not None:
        st.success(
            f"**5. Destaque de Produtividade:** O executor **{top_executor['Executor']}** lidera o volume de atendimentos "
            f"com **{top_executor['Chamados']} chamados** sob sua responsabilidade no período analisado."
        )
    if (
        pd.notna(tma_horas)
        and pd.notna(mediana_horas)
        and tma_horas > (mediana_horas * 2)
    ):
        st.warning(
            f"**6. Assimetria de Tempo (Outliers):** A média de resolução (**{tma_horas:.1f}h**) está muito acima da mediana "
            f"(**{mediana_horas:.1f}h**), evidenciando que poucos chamados muito antigos estão puxando a média geral para cima."
        )
