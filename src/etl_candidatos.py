import logging
import sqlite3
import pandas as pd

# Configura el log: hora, nivel y mensaje
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

RUTA_CSV = "data/raw/candidatos.csv"
RUTA_DB = "data/warehouse.db"


def extract(ruta):
    df = pd.read_csv(ruta)
    log.info("Extract: leídas %s filas de %s", len(df), ruta)
    return df


def transform(df):
    df = df.copy()  # trabajamos sobre una copia para no tocar el original

    # TODO 1: quita los espacios de la columna nombre
    df["nombre"] = df["nombre"].str.strip()
    # TODO 2: pon email sin espacios y en minúsculas
    df["email"] = df["email"].str.strip().str.lower()
    # TODO 3: pon ciudad sin espacios y con la primera en mayúscula
    df["ciudad"] = df["ciudad"].str.strip().str.capitalize()

    antes = len(df)
    # TODO 4: quita las filas que no tienen email
    df = df.dropna(subset=["email"])
    log.warning("Transform: descartadas %s filas sin email", antes - len(df))

    # TODO 5: quita duplicados por email, quedándote con el primero
    df = df.drop_duplicates(subset="email", keep="first").reset_index(drop=True)
    log.info("Transform: salen %s filas", len(df))
    return df


def load(df, ruta_db):
    con = sqlite3.connect(ruta_db)
    try:
        df.to_sql("candidatos", con, if_exists="replace", index=False)
        con.commit()
    finally:
        con.close()
    log.info("Load: escritas %s filas en %s", len(df), ruta_db)


def main():
    df = extract(RUTA_CSV)
    df = transform(df)
    load(df, RUTA_DB)


if __name__ == "__main__":
    main()