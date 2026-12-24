import logging
import re
from datetime import datetime
import pandas as pd
import numpy as np

DIAS_SEMANA_PT = {
    0: "Segunda-feira",
    1: "Terça-feira",
    2: "Quarta-feira",
    3: "Quinta-feira",
    4: "Sexta-feira",
    5: "Sábado",
    6: "Domingo",
}

MESES_PT = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}

MAPA_CORRECAO_UTF8 = {
    "Ã‡": "Ç",
    "Ãƒ": "Ã",
    "Ã•": "Õ",
    "Ã“": "Ó",
    "Ã”": "Ô",
    "Ã‰": "É",
    "ÃŠ": "Ê",
    "Ãš": "Ú",
    "Ã\x81": "Á",
    "Ã€": "À",
    "Ã\x8d": "Í",
    "Ã§": "ç",
    "Ã£": "ã",
    "Ãµ": "õ",
    "Ã³": "ó",
    "Ã´": "ô",
    "Ã©": "é",
    "Ãª": "ê",
    "Ãº": "ú",
    "Ã¡": "á",
    "Ã\xad": "í",
}

REGEX_DATA_PT = re.compile(
    r"^(\d{1,2})\s+de\s+([a-zç]{3})\s+de\s+(\d{4})\s+(\d{1,2}):(\d{2})$", re.IGNORECASE
)


def parse_data_controldesk(valor: str):
    """Converte datas do Control Desk tanto em PT ('2 de jan de 2025 07:11') quanto em EN ('Sep 1, 2025 7:04 AM')."""
    if not valor or valor in ("nan", "<NA>", "None", "NaT"):
        return pd.NaT

    # 1. Tenta formato PT-BR ('2 de jan de 2025 07:11')
    match_pt = REGEX_DATA_PT.match(valor)
    if match_pt:
        dia, mes_str, ano, hora, minuto = match_pt.groups()
        mes = MESES_PT.get(mes_str.lower())
        if mes:
            try:
                return datetime(int(ano), mes, int(dia), int(hora), int(minuto))
            except ValueError:
                return pd.NaT

    # 2. Tenta formato EN-US ('Sep 1, 2025 7:04 AM')
    try:
        return datetime.strptime(valor, "%b %d, %Y %I:%M %p")
    except ValueError:
        return pd.NaT


def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """Limpa, trata e enriquece os dados do Control Desk."""
    logging.info("Iniciando etapa de transformação...")
    initial_rows = len(df)

    # 1. Remover duplicatas exatas de ticketid
    df = (
        df.dropna(subset=["ticketid"])
        .drop_duplicates(subset=["ticketid"])
        .reset_index(drop=True)
    )

    # 2. Filtrar expurgos
    expurgo_mask = (
        df["ext_expurgo_text"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
        .isin(["SIM", "S", "YES", "Y", "1", "TRUE"])
    )
    df = df.loc[~expurgo_mask].reset_index(drop=True)
    logging.info(f"Registros removidos por expurgo: {expurgo_mask.sum()}")

    # 3. Tratamento de textos e dimensões
    logging.info("Tratando categorias e dimensões...")
    desc = df["description"].fillna("").astype(str)
    for errado, certo in MAPA_CORRECAO_UTF8.items():
        desc = desc.str.replace(errado, certo, regex=False)

    partes = desc.str.split(",", n=2, expand=True)
    if 1 in partes.columns:
        categoria_macro = partes[1].fillna(partes[0]).str.strip()
    elif 0 in partes.columns:
        categoria_macro = partes[0].str.strip()
    else:
        categoria_macro = pd.Series(["Não Classificado"] * len(df))
    categoria_macro = categoria_macro.replace(
        {"": "Não Classificado", "nan": "Não Classificado"}
    )

    grupo = (
        df["assignedownergroup"]
        .fillna(df["ownergroup"])
        .fillna("Não Atribuído")
        .astype(str)
        .str.strip()
    )
    grupo = grupo.replace(
        {"": "Não Atribuído", "nan": "Não Atribuído", "<NA>": "Não Atribuído"}
    )

    # Se 'class' vier vazio, extrai as letras iniciais do ticketid (ex: 'SS2024100972' -> 'SS')
    tipo_fallback = (
        df["ticketid"].astype(str).str.extract(r"^([A-Za-z]+)")[0].fillna("SS")
    )
    tipo_ticket = (
        df["class"]
        .fillna(tipo_fallback)
        .astype(str)
        .str.strip()
        .replace({"": "SS", "nan": "SS", "<NA>": "SS"})
    )

    df = df.assign(
        grupo_atendimento=grupo,
        executor=df["owner"]
        .fillna("Sem Executor")
        .astype(str)
        .str.strip()
        .replace({"": "Sem Executor", "nan": "Sem Executor", "<NA>": "Sem Executor"}),
        solicitante=df["affectedperson"]
        .fillna("Não Informado")
        .astype(str)
        .str.strip()
        .replace(
            {"": "Não Informado", "nan": "Não Informado", "<NA>": "Não Informado"}
        ),
        categoria=categoria_macro,
        canal=df["source"]
        .fillna("Não Informado")
        .astype(str)
        .str.strip()
        .replace(
            {"": "Não Informado", "nan": "Não Informado", "<NA>": "Não Informado"}
        ),
        status=df["status"].fillna("DESCONHECIDO").astype(str).str.strip().str.upper(),
        prioridade=df["internalpriority"]
        .fillna("Não Definida")
        .astype(str)
        .str.strip()
        .replace({"": "Não Definida", "nan": "Não Definida", "<NA>": "Não Definida"}),
        tipo_ticket=tipo_ticket,
    )

    # 4. Conversão rápida de datas
    logging.info("Convertendo colunas de data...")
    colunas_data = ["reportdate", "actualstart", "actualfinish", "targetfinish"]
    for col in colunas_data:
        valores = df[col].fillna("").astype(str).str.strip().tolist()
        df[col] = pd.Series(
            [parse_data_controldesk(v) for v in valores], dtype="datetime64[ns]"
        )

    df = df.dropna(subset=["reportdate"]).reset_index(drop=True)

    # 5. Cálculo de Tempo de Resolução (em horas)
    logging.info("Calculando métricas de tempo e SLA...")
    tempo_horas = (df["actualfinish"] - df["reportdate"]).dt.total_seconds() / 3600
    tempo_horas = tempo_horas.where(tempo_horas >= 0, np.nan)

    # 6. Indicador de Cumprimento de SLA
    sla_status = np.where(
        df["actualfinish"].isna() | df["targetfinish"].isna(),
        "Sem Prazo / Em Aberto",
        np.where(df["actualfinish"] <= df["targetfinish"], "No Prazo", "Estourado"),
    )

    # 7. Enriquecimento Temporal
    dia_num = df["reportdate"].dt.dayofweek
    df = df.assign(
        tempo_resolucao_horas=tempo_horas,
        sla_cumprido=sla_status,
        data_abertura=df["reportdate"].dt.date,
        ano_mes=df["reportdate"].dt.to_period("M").astype(str),
        dia_semana_num=dia_num,
        dia_semana=dia_num.map(DIAS_SEMANA_PT),
        hora_abertura=df["reportdate"].dt.hour,
    )

    # 8. Seleção final das colunas limpas
    colunas_finais = [
        "ticketid",
        "tipo_ticket",
        "status",
        "prioridade",
        "canal",
        "categoria",
        "grupo_atendimento",
        "executor",
        "solicitante",
        "reportdate",
        "actualfinish",
        "targetfinish",
        "data_abertura",
        "ano_mes",
        "dia_semana_num",
        "dia_semana",
        "hora_abertura",
        "tempo_resolucao_horas",
        "sla_cumprido",
    ]

    df_clean = df[colunas_finais].copy()
    logging.info(
        f"Transformação concluída: {initial_rows} -> {len(df_clean)} registros válidos."
    )
    return df_clean
