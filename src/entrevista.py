from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVOS_CSV = [DATA_DIR / "fuente_b.csv", DATA_DIR / "fuente_a.csv"]


def cargar_fuentes() -> pd.DataFrame:
    dataframes = [pd.read_csv(archivo) for archivo in ARCHIVOS_CSV]
    return pd.concat(dataframes, ignore_index=True)


def perfiles_por_ciudad(df):
    df_limpio_ciudad = df.copy()
    df_limpio_ciudad["ciudad"] = df_limpio_ciudad["ciudad"].str.strip().str.lower()
    return df_limpio_ciudad["ciudad"].value_counts()