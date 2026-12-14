import pandas as pd

from analysis import cargar_fuentes, limpiar


def perfiles_por_ciudad(df: pd.DataFrame) -> pd.Series:
    """Cuenta perfiles por ciudad, de más a menos, ignorando mayúsculas y espacios."""
    df_limpio_ciudad = df.copy()
    df_limpio_ciudad["ciudad"] = df_limpio_ciudad["ciudad"].str.strip().str.lower()
    return df_limpio_ciudad["ciudad"].value_counts()

def perfiles_por_skill(df: pd.DataFrame) -> pd.Series:
    """Cuenta perfiles por skill, de más a menos, ignorando mayúsculas y espacios."""
    df_limpio_skill = df.copy()
    habilidades = df_limpio_skill["skills"].str.lower().str.split(";")
    habilidades_exploded = habilidades.explode().str.strip()
    return habilidades_exploded.value_counts()


if __name__ == "__main__":
    df = limpiar(cargar_fuentes())
    print(perfiles_por_ciudad(df))
    print(perfiles_por_skill(df))