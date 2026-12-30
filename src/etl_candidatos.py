import logging
import sqlite3
import sys
import os
import pandas as pd
import boto3
import time
from boto3.exceptions import Boto3Error
from botocore.exceptions import BotoCoreError, ClientError
# Configura el log: hora, nivel y mensaje
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

RUTA_CSV = "data/raw/candidatos.csv"
RUTA_DB = "data/warehouse.db"
UMBRAL_RECHAZOS = 0.2
BUCKET = "th-datalake-325467"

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
    # TODO 3: pon ciudad sin espacios y con la primera en mayúscula de cada palabra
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


def load_upsert(df, ruta_db, fecha_carga):
    df = df.copy()
    df["fecha_carga"] = fecha_carga
    con = sqlite3.connect(ruta_db)
    try:
        existe_tabla = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='candidatos'").fetchone()
        antiguos = []
        if existe_tabla:
            for email in df["email"].dropna().unique():
                fila = con.execute(
                    "SELECT MAX(fecha_carga) FROM candidatos WHERE email = ?",
                    (email,),
                ).fetchone()
                fecha_existente = fila[0]
                if fecha_existente is not None and pd.Timestamp(fecha_existente) > pd.Timestamp(fecha_carga):
                    antiguos.append(email)
                else:
                    con.execute("DELETE FROM candidatos WHERE email = ?", (email,))
        if antiguos:
            df = df[~df["email"].isin(antiguos)]
        df.to_sql("candidatos", con, if_exists="append", index=False)
        filas_en_tabla = con.execute("SELECT COUNT(*) FROM candidatos").fetchone()[0]
        con.commit()
    finally:
        con.close()
    if antiguos:
        log.info("Load: ignorados %s registros con una fecha de carga más antigua", len(antiguos))
    log.info("Load: escritas %s filas en %s, la tabla tiene %s filas", len(df), ruta_db, filas_en_tabla)


def load_parquet(df, ruta_base, fecha_carga):
    carpeta = os.path.join(ruta_base, f"fecha_carga={fecha_carga}")
    os.makedirs(carpeta, exist_ok=True)

    ruta_fichero = os.path.join(carpeta, "datos.parquet")
    df.to_parquet(ruta_fichero, index=False)
    log.info("Load: escritas %s filas en %s", len(df), ruta_fichero)
    return ruta_fichero


def subir_a_s3(ruta_local, bucket, clave):
    s3 = boto3.client("s3")
    s3.upload_file(ruta_local, bucket, clave)   # qué fichero, a qué bucket, con qué clave
    log.info("S3: subido s3://%s/%s", bucket, clave)

def registrar_particion(bucket, fecha_carga):
    athena = boto3.client("athena")
    sql = f"ALTER TABLE candidatos ADD IF NOT EXISTS PARTITION (fecha_carga='{fecha_carga}')"

    # 1) Envía la consulta. Athena responde con un número de ticket, no con el resultado
    respuesta = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": "talenthackers"},
        ResultConfiguration={"OutputLocation": f"s3://{bucket}/athena-resultados/"},
    )
    id_consulta = respuesta["QueryExecutionId"]

    # 2) Pregunta cada segundo hasta que termine
    estado = "QUEUED"
    while estado in ("QUEUED", "RUNNING"):
        time.sleep(1)
        info = athena.get_query_execution(QueryExecutionId=id_consulta)
        estado = info["QueryExecution"]["Status"]["State"]

    # 3) Si no ha ido bien, lanza un error
    if estado != "SUCCEEDED":
        raise RuntimeError(f"Athena no ha registrado la partición {fecha_carga}: {estado}")
    log.info("Glue: registrada la partición %s", fecha_carga)


def validar(df, ruta_rechazados, fecha_carga):
    email_ok = df["email"].str.contains("@")       # True si el email tiene @
    fecha_ok = df["fecha_alta"] <= pd.Timestamp.today()  # True si la fecha no es futura
    filas_ok = email_ok & fecha_ok                 # &  = las dos a la vez
    df_ok = df[filas_ok]                           # me quedo con las True
    df_rechazados = df[~filas_ok]                  # ~  = le da la vuelta: las que NO cumplen

    # 2) Si hay rechazados, guárdalos en su carpeta del día y avisa en el log
    if len(df_rechazados) > 0:
        carpeta = os.path.join(ruta_rechazados, f"fecha_carga={fecha_carga}")    # igual que en load_parquet, pero con ruta_rechazados
        os.makedirs(carpeta, exist_ok=True)  # crear la carpeta (igual que en load_parquet)
        
        df_rechazados.to_csv(os.path.join(carpeta, "rechazados.csv"), index=False)
        log.warning("Validar: rechazadas %s filas, guardadas en %s", len(df_rechazados), carpeta)

    # 3) Si el porcentaje de rechazados supera UMBRAL_RECHAZOS, lanza un ValueError
    porcentaje = len(df_rechazados) / len(df)         # rechazados entre total. Pista: len(df_rechazados) / len(df)
    if porcentaje > UMBRAL_RECHAZOS:                   # si el porcentaje supera UMBRAL_RECHAZOS
        raise ValueError(f"Rechazado el {porcentaje:.0%} de las filas, por encima del umbral del {UMBRAL_RECHAZOS:.0%}")

    # 4) Log de las que pasan y devolver solo las buenas
    log.info("Validar: pasan %s filas", len(df_ok))
    return df_ok


def main():
    # 1) Si no le pasan los 2 datos, explica cómo se usa y sale con error
    if len(sys.argv) != 3:
        log.error("Uso: python src/etl_candidatos.py <fichero.csv> <AAAA-MM-DD>")
        sys.exit(1)

    ruta = sys.argv[1]
    fecha_carga = sys.argv[2]

    # 2) Intenta todo el ETL; si algo falla, salta al except que toque
    try:
        df = extract(ruta)
        df = transform(df)
        df = validar(df, "data/rechazados", fecha_carga)
        load_upsert(df, RUTA_DB, fecha_carga)
        ruta_parquet = load_parquet(df, "data/lake/candidatos", fecha_carga)
        subir_a_s3(ruta_parquet, BUCKET, f"candidatos/fecha_carga={fecha_carga}/datos.parquet")
        registrar_particion(BUCKET, fecha_carga)
    except FileNotFoundError:
        log.error("Fichero no encontrado: %s", ruta)
        sys.exit(1)
    except ValueError as error:
        log.error("Carga parada: %s. No se ha cargado nada.", error)
        sys.exit(1)
    except (Boto3Error, BotoCoreError, ClientError, RuntimeError) as error:
        log.error("Error al subir a AWS: %s", error)
        sys.exit(1)
        

    log.info("ETL terminado sin errores")

if __name__ == "__main__":
    main()