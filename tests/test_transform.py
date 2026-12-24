import pandas as pd
from src.transform import transform_data


def test_transform_data_quality():
    # Simula uma amostra bruta do Control Desk com duplicata, expurgo e datas reais
    dados_brutos = pd.DataFrame(
        {
            "ticketid": ["SS001", "SS001", "SS002", "SS003"],
            "class": ["SS", "SS", "SS", "INCIDENT"],
            "status": ["fechado", "fechado", "em andamento", "fechado"],
            "internalpriority": ["2", "2", "1", "3"],
            "description": [
                "SERVIÇOS DE TI,REDE CORPORATIVA,ACESSO,RESET SENHA",
                "SERVIÇOS DE TI,REDE CORPORATIVA,ACESSO,RESET SENHA",
                "SERVIÇOS DE TI,SISTEMAS,ERP,ERRO LOGIN",
                "SERVIÇOS DE TI,HARDWARE,NOTEBOOK,TROCA",
            ],
            "classificationid": ["101", "101", "102", "103"],
            "source": ["PHONECALL", "PHONECALL", "E-MAIL", "SERVICECATALOG"],
            "assignedownergroup": ["SUPORTE N1", "SUPORTE N1", None, "INFRA"],
            "ownergroup": ["SERVICE DESK", "SERVICE DESK", "SISTEMAS N2", "INFRA"],
            "owner": ["ANALISTA A", "ANALISTA A", None, "ANALISTA B"],
            "affectedperson": ["USER 1", "USER 1", "USER 2", "USER 3"],
            "reportdate": [
                "Sep 1, 2025 8:00 AM",
                "Sep 1, 2025 8:00 AM",
                "2 de jan de 2025 09:00",
                "Sep 2, 2025 10:00 AM",
            ],
            "actualstart": [None, None, None, None],
            "actualfinish": [
                "Sep 1, 2025 10:30 AM",
                "Sep 1, 2025 10:30 AM",
                None,
                "Sep 2, 2025 09:00 AM",
            ],  # SS003 tem fim antes da abertura (erro)
            "targetfinish": [
                "Sep 1, 2025 12:00 PM",
                "Sep 1, 2025 12:00 PM",
                "2 de jan de 2025 18:00",
                "Sep 2, 2025 04:00 PM",
            ],
            "ext_expurgo_text": ["NÃO", "NÃO", "NÃO", "NÃO"],
        }
    )

    df_limpo = transform_data(dados_brutos)

    # 1. Garante remoção de duplicata (4 -> 3 registros)
    assert len(df_limpo) == 3

    # 2. Garante cálculo correto de tempo (SS001: 8h00 -> 10h30 = 2.5 horas)
    assert (
        df_limpo.loc[df_limpo["ticketid"] == "SS001", "tempo_resolucao_horas"].iloc[0]
        == 2.5
    )

    # 3. Garante que tempo negativo virou NaN (SS003)
    assert pd.isna(
        df_limpo.loc[df_limpo["ticketid"] == "SS003", "tempo_resolucao_horas"].iloc[0]
    )

    # 4. Garante fallback de grupo quando assignedownergroup é nulo (SS002 -> SISTEMAS N2)
    assert (
        df_limpo.loc[df_limpo["ticketid"] == "SS002", "grupo_atendimento"].iloc[0]
        == "SISTEMAS N2"
    )
