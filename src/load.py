import logging
from pathlib import Path
import pandas as pd

def load_data(df: pd.DataFrame, output_csv_path: Path) -> None:
    """Salva o DataFrame tratado em CSV e Parquet."""
    logging.info("Iniciando carga dos dados tratados...")
    
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Salva CSV tratado
    df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
    logging.info(f"Arquivo CSV salvo com sucesso em: {output_csv_path}")
    
    # Bônus Engenharia de Dados: salva também em Parquet (menor e mais rápido para leitura)
    parquet_path = output_csv_path.with_suffix(".parquet")
    df.to_parquet(parquet_path, index=False)
    logging.info(f"Arquivo Parquet salvo com sucesso em: {parquet_path}")
