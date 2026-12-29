import sqlite3

import pandas as pd

from etl_candidatos import load_upsert


def test_load_upsert_conserva_fecha_mas_reciente_y_reemplaza_la_antigua(tmp_path):
    ruta_db = tmp_path / "warehouse.db"
    with sqlite3.connect(ruta_db) as con:
        con.execute(
            "CREATE TABLE candidatos (email TEXT, ciudad TEXT, fecha_carga TEXT)"
        )
        con.executemany(
            "INSERT INTO candidatos VALUES (?, ?, ?)",
            [
                ("ana@example.com", "Madrid", "2026-12-20"),
                ("luis@example.com", "Sevilla", "2026-12-18"),
            ],
        )

    df = pd.DataFrame(
        [
            ("ana@example.com", "Valencia"),
            ("luis@example.com", "Barcelona"),
        ],
        columns=["email", "ciudad"],
    )

    load_upsert(df, str(ruta_db), "2026-12-19")

    with sqlite3.connect(ruta_db) as con:
        filas = con.execute(
            "SELECT email, ciudad, fecha_carga FROM candidatos ORDER BY email"
        ).fetchall()

    assert filas == [
        ("ana@example.com", "Madrid", "2026-12-20"),
        ("luis@example.com", "Barcelona", "2026-12-19"),
    ]