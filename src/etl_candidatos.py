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
    # TODO 2: pon email sin espacios y en minúsculas
    # TODO 3: pon ciudad sin espacios y con la primera en mayúscula

    antes = len(df)
    # TODO 4: quita las filas que no tienen email
    log.warning("Transform: descartadas %s filas sin email", antes - len(df))

    # TODO 5: quita duplicados por email, quedándote con el primero
    log.info("Transform: salen %s filas", len(df))
    return df


def load(df, ruta_db):
    with sqlite3.connect(ruta_db) as con:
        pass  # TODO 6: guarda df en la tabla "candidatos" (pista: df.to_sql)
    log.info("Load: escritas %s filas en %s", len(df), ruta_db)


def main():
    df = extract(RUTA_CSV)
    df = transform(df)
    load(df, RUTA_DB)


if __name__ == "__main__":
    main()