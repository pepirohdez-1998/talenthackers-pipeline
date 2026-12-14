from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVOS_CSV = [DATA_DIR / "fuente_b.csv", DATA_DIR / "fuente_a.csv"]


def cargar_fuentes() -> pd.DataFrame:
    dataframes = [pd.read_csv(archivo) for archivo in ARCHIVOS_CSV]
    return pd.concat(dataframes, ignore_index=True)


def limpiar(df: pd.DataFrame) -> pd.DataFrame:
    df_limpio = df.copy()
    df_limpio["email"] = df_limpio["email"].str.strip().str.lower()
    df_limpio["actualizado"] = pd.to_datetime(df_limpio["actualizado"])
    return (
        df_limpio.sort_values("actualizado", kind="stable")
        .drop_duplicates(subset="email", keep="last")
        .reset_index(drop=True)
    )


def contar_coincidentes(df: pd.DataFrame, fecha_corte: pd.Timestamp) -> int:
    inicio_periodo = fecha_corte - pd.Timedelta(days=90)
    habilidades = df["skills"].str.lower().str.split(";")
    tiene_python_y_aws = habilidades.apply(
        lambda lista: {"python", "aws"}.issubset(
            {habilidad.strip() for habilidad in lista}
        )
    )
    esta_en_ubicacion = df["ciudad"].str.strip().str.casefold().isin(
        {"madrid", "remoto"}
    )
    esta_actualizado = df["actualizado"].between(inicio_periodo, fecha_corte)
    return int((tiene_python_y_aws & esta_en_ubicacion & esta_actualizado).sum())


if __name__ == "__main__":
    fecha_corte = pd.Timestamp("2026-12-13")
    df = limpiar(cargar_fuentes())
    print(f"Filas y columnas del dataframe: {df.shape}")
    print(df.head())
    print(f"Perfiles que cumplen los criterios: {contar_coincidentes(df, fecha_corte)}")