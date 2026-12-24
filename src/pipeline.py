import logging
from pathlib import Path

try:
    from .extract import extract_data
    from .transform import transform_data
    from .load import load_data
except ImportError:
    from extract import extract_data
    from transform import transform_data
    from load import load_data

# Configuração profissional de Logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def run_pipeline():
    base_dir = Path(__file__).resolve().parent.parent
    raw_dir = base_dir / "data" / "raw"
    processed_file = base_dir / "data" / "processed" / "chamados_tratados.csv"

    # Encontra o primeiro arquivo .csv dentro de data/raw
    csv_files = list(raw_dir.glob("*.csv"))
    if not csv_files:
        logging.error(f"Nenhum arquivo CSV encontrado na pasta {raw_dir}")
        return

    raw_file = csv_files[0]

    try:
        df_raw = extract_data(raw_file)
        df_clean = transform_data(df_raw)
        load_data(df_clean, processed_file)
        logging.info("Pipeline ETL finalizado com sucesso!")
    except Exception as e:
        logging.exception(f"Falha na execução do pipeline ETL: {e}")

if __name__ == "__main__":
    run_pipeline()
