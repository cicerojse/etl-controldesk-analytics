import logging
from pathlib import Path
import pandas as pd

COLUNAS_NECESSARIAS = [
    "ticketid",  # ID do chamado
    "class",  # Tipo (SS, INCIDENT, etc.)
    "status",  # Status atual
    "internalpriority",  # Prioridade
    "description",  # Descrição hierárquica da categoria de serviço
    "classificationid",  # Código da classificação
    "source",  # Canal de abertura
    "assignedownergroup",  # Grupo solucionador atual
    "ownergroup",  # Grupo proprietário (fallback)
    "owner",  # Executor / Analista responsável
    "affectedperson",  # Solicitante / Pessoa afetada
    "reportdate",  # Data/Hora de abertura
    "actualstart",  # Início do atendimento
    "actualfinish",  # Data/Hora de encerramento
    "targetfinish",  # Prazo alvo (SLA)
    "ext_expurgo_text",  # Flag de expurgo
]


def extract_data(file_path: Path) -> pd.DataFrame:
    """Lê qualquer exportação CSV do Control Desk (vírgula ou ponto-e-vírgula, com ou sem linha de tipos)."""
    logging.info(f"Iniciando extração do arquivo: {file_path}")

    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado em: {file_path}")

    # Detecta separador e encoding lendo as 2 primeiras linhas
    encoding_usado = "utf-8-sig"
    separador = ","
    pular_linha_tipos = False

    for enc in ["utf-8-sig", "utf-8", "cp1252", "latin1"]:
        try:
            with open(file_path, "r", encoding=enc) as f:
                linha1 = f.readline()
                linha2 = f.readline()
            if "ticketid" in linha1.lower():
                encoding_usado = enc
                separador = ";" if linha1.count(";") > linha1.count(",") else ","
                if linha2.lower().startswith("string"):
                    pular_linha_tipos = True
                break
        except UnicodeDecodeError:
            continue

    skiprows = [1] if pular_linha_tipos else None

    df = pd.read_csv(
        file_path,
        sep=separador,
        encoding=encoding_usado,
        skiprows=skiprows,
        usecols=lambda col: col.strip().lower() in COLUNAS_NECESSARIAS,
        low_memory=False,
    )

    df.columns = df.columns.str.strip().str.lower()

    for col in COLUNAS_NECESSARIAS:
        if col not in df.columns:
            df[col] = pd.NA

    logging.info(
        f"Extração concluída (sep={repr(separador)}, encoding={encoding_usado}, "
        f"linha_tipos_removida={pular_linha_tipos}): {len(df)} registros."
    )
    return df
