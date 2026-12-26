import logging
import sqlite3
import sys
import os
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
    df["ciudad"] = df["ciudad"].str.strip().str.title()
    # TODO 6: poner fecha_alta como datetime
    df["fecha_alta"] = pd.to_datetime(df["fecha_alta"])

    antes = len(df)
    # TODO 4: quita las filas que no tienen email
    df = df.dropna(subset=["email"])
    log.warning("Transform: descartadas %s filas sin email", antes - len(df))

    # TODO 5: quita duplicados por email, quedándote con el primero
    df = df.drop_duplicates(subset="email", keep="first").reset_index(drop=True)
    log.info("Transform: salen %s filas", len(df))
    return df


def load_upsert(df, ruta_db):
    con = sqlite3.connect(ruta_db)
    try:
        existe_tabla = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='candidatos'").fetchone()
        if existe_tabla:
            for email in df["email"]:
                con.execute("DELETE FROM candidatos WHERE email = ?", (email,))
        df.to_sql("candidatos", con, if_exists="append", index=False)
        filas_en_tabla = con.execute("SELECT COUNT(*) FROM candidatos").fetchone()[0]
        con.commit()
    finally:
        con.close()
    log.info("Load: escritas %s filas en %s, la tabla tiene %s filas", len(df), ruta_db, filas_en_tabla)


def load_parquet(df, ruta_base, fecha_carga):
    carpeta = os.path.join(ruta_base, f"fecha_carga={fecha_carga}")
    os.makedirs(carpeta, exist_ok=True)

    ruta_fichero = os.path.join(carpeta, "datos.parquet")
    df.to_parquet(ruta_fichero, index=False)
    log.info("Load: escritas %s filas en %s", len(df), ruta_fichero)


def main():
    ruta = sys.argv[1]
    fecha_carga = sys.argv[2]
    df = extract(ruta)
    df = transform(df)
    load_upsert(df, RUTA_DB)
    load_parquet(df, "data/lake/candidatos", fecha_carga)

if __name__ == "__main__":
    main()