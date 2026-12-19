import sqlite3
from pathlib import Path

import pandas as pd

DB = Path(__file__).resolve().parent.parent / "data" / "practica.db"


def crear_bd() -> None:
    """Crea la base de datos de práctica con datos sintéticos."""
    con = sqlite3.connect(DB)
    con.executescript(
        """
        DROP TABLE IF EXISTS postulaciones;
        DROP TABLE IF EXISTS candidatos;
        CREATE TABLE candidatos (
            id INTEGER PRIMARY KEY, nombre TEXT, email TEXT, ciudad TEXT
        );
        CREATE TABLE postulaciones (
            id INTEGER PRIMARY KEY, candidato_id INTEGER, oferta TEXT, fecha TEXT
        );
        INSERT INTO candidatos VALUES
            (1, 'Lucia Gil', 'lucia@example.com', 'Madrid'),
            (2, 'Marcos Mora', 'marcos@example.com', 'Barcelona'),
            (3, 'Elena Ruiz', 'elena@example.com', 'Madrid'),
            (4, 'Pablo Vega', 'pablo@example.com', 'Remoto'),
            (5, 'Sara Sanz', 'sara@example.com', 'Valencia'),
            (6, 'Diego Leal', 'diego@example.com', 'Madrid'),
            (7, 'Irene Prieto', 'irene@example.com', 'Sevilla'),
            (8, 'Hugo Cano', 'hugo@example.com', 'Remoto');
        INSERT INTO postulaciones VALUES
            (1, 1, 'Data Lead', '2026-11-02'),
            (2, 1, 'Data Engineer', '2026-11-10'),
            (3, 2, 'Data Lead', '2026-11-05'),
            (4, 3, 'Analista BI', '2026-12-01'),
            (5, 3, 'Data Engineer', '2026-12-03'),
            (6, 3, 'Data Lead', '2026-12-05'),
            (7, 4, 'Data Engineer', '2026-10-20'),
            (8, 6, 'Analista BI', '2026-11-25'),
            (9, 6, 'Data Lead', '2026-11-28');
        """
    )
    con.commit()
    con.close()


def consulta(sql: str) -> pd.DataFrame:
    """Ejecuta una consulta SQL y devuelve el resultado como tabla."""
    con = sqlite3.connect(DB)
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.close()


if __name__ == "__main__":
    crear_bd()
    # Ejercicio 1: SELECT y WHERE
    print(consulta("SELECT * FROM candidatos"))
    print(consulta("SELECT * FROM postulaciones"))
    print(consulta("SELECT nombre, ciudad FROM candidatos WHERE ciudad = 'Madrid' ORDER BY nombre"))
    print(consulta("SELECT nombre, email FROM candidatos WHERE ciudad = 'Remoto'"))
    print(consulta("SELECT * FROM postulaciones WHERE oferta = 'Data Lead' ORDER BY fecha DESC"))
    print(consulta("SELECT * FROM candidatos WHERE ciudad IN ('Madrid', 'Remoto')"))
    # Ejercicio 2: GROUP BY, COUNT, SUM y HAVING
    print(consulta("SELECT ciudad, COUNT(*) as total FROM candidatos GROUP BY ciudad"))
    print(consulta("SELECT oferta, COUNT(*) as total FROM postulaciones GROUP BY oferta ORDER BY total DESC, oferta"))
    print(consulta("SELECT ciudad, COUNT(*) as total FROM candidatos GROUP BY ciudad HAVING COUNT(*) >= 2"))
    print(consulta("SELECT candidato_id, COUNT(candidato_id) as total FROM postulaciones WHERE candidato_id IS NOT NULL GROUP BY candidato_id ORDER BY total DESC, candidato_id"))
    # Ejercicio 3: JOIN
    print(consulta("SELECT c.nombre, p.oferta FROM candidatos c JOIN postulaciones p ON c.id = p.candidato_id"))
    print(consulta("SELECT c.nombre, COUNT(p.id) as total FROM candidatos c LEFT JOIN postulaciones p ON p.candidato_id = c.id GROUP BY c.id ORDER BY COUNT(p.id) DESC, c.nombre"))
    print(consulta("SELECT c.nombre, COUNT(p.id) as total FROM candidatos c LEFT JOIN postulaciones p ON p.candidato_id = c.id WHERE p.id IS NULL GROUP BY c.nombre"))
    print(consulta("SELECT c.ciudad, COUNT(p.id) as total FROM candidatos c JOIN postulaciones p ON c.id = p.candidato_id GROUP BY c.ciudad"))
    # Ejercicio 4: Funciones de ventana (subconsultas)
    print(consulta("SELECT candidato_id, oferta, fecha, ROW_NUMBER() OVER (PARTITION BY candidato_id ORDER BY fecha ASC) AS n FROM postulaciones ORDER BY candidato_id, n"))
    print(consulta("SELECT candidato_id, nombre, oferta, fecha FROM (SELECT c.id AS candidato_id, c.nombre, p.oferta, p.fecha, ROW_NUMBER() OVER (PARTITION BY c.id ORDER BY p.fecha DESC) AS n FROM candidatos c JOIN postulaciones p ON p.candidato_id = c.id) AS subconsulta WHERE n = 1 ORDER BY candidato_id"))
    print(consulta("SELECT c.id, c.nombre, COUNT(p.id) AS total, DENSE_RANK() OVER (ORDER BY COUNT(p.id) DESC) AS puesto FROM candidatos c LEFT JOIN postulaciones p ON p.candidato_id = c.id GROUP BY c.id, c.nombre ORDER BY total DESC, c.nombre"))
    # Examen prueba
    print(consulta("SELECT oferta, COUNT(*) as total_ciudades FROM (SELECT p.oferta, c.ciudad FROM postulaciones p LEFT JOIN candidatos c ON p.candidato_id = c.id GROUP BY p.oferta, c.ciudad) AS subconsulta GROUP BY oferta HAVING COUNT(*) >= 2 ORDER BY oferta DESC"))
    print(consulta("SELECT c.nombre, COUNT(*) AS total FROM candidatos c JOIN postulaciones p ON p.candidato_id = c.id GROUP BY c.id, c.nombre"))
    print(consulta("SELECT oferta, nombre, fecha FROM (SELECT p.oferta, c.nombre, p.fecha, ROW_NUMBER() OVER (PARTITION BY p.oferta ORDER BY p.fecha DESC) AS n FROM postulaciones p LEFT JOIN candidatos c ON p.candidato_id = c.id) AS subconsulta WHERE n = 1"))
    print(consulta("""
        SELECT candidato_id, oferta, fecha
        FROM (
            SELECT candidato_id, oferta, fecha,
                   ROW_NUMBER() OVER (
                       PARTITION BY candidato_id
                       ORDER BY fecha DESC
                   ) AS n
            FROM postulaciones
        ) AS subconsulta
        WHERE n = 1
        ORDER BY candidato_id
    """))
    # Examen 2:
        # 1) Postulaciones por ciudad, incluidas las que tienen 0
    print(consulta("""
        SELECT c.ciudad, COUNT(p.id) AS total
        FROM candidatos c
        LEFT JOIN postulaciones p ON p.candidato_id = c.id
        GROUP BY c.ciudad
        ORDER BY total DESC, c.ciudad
    """))

    # 2) El último en postularse de cada ciudad
    print(consulta("""
        SELECT ciudad, nombre, oferta, fecha
        FROM (
            SELECT c.ciudad, c.nombre, p.oferta, p.fecha,
                   ROW_NUMBER() OVER (PARTITION BY c.ciudad ORDER BY p.fecha DESC) AS n
            FROM postulaciones p
            JOIN candidatos c ON c.id = p.candidato_id
        ) AS t
        WHERE n = 1
        ORDER BY ciudad
    """))

    # 3c) Top 4 con RANK
    print(consulta("""
        SELECT nombre, total, puesto
        FROM (
            SELECT c.nombre,
                   COUNT(p.id) AS total,
                   RANK() OVER (ORDER BY COUNT(p.id) DESC) AS puesto
            FROM candidatos c
            LEFT JOIN postulaciones p ON p.candidato_id = c.id
            GROUP BY c.id, c.nombre
        ) AS t
        WHERE puesto <= 4
        ORDER BY puesto, nombre
    """))

    # 4) Postulaciones y candidatos distintos por ciudad
    print(consulta("""
        SELECT c.ciudad,
               COUNT(p.id) AS total_postulaciones,
               COUNT(DISTINCT p.candidato_id) AS total_candidatos
        FROM candidatos c
        JOIN postulaciones p ON p.candidato_id = c.id
        GROUP BY c.ciudad
        ORDER BY total_postulaciones DESC, c.ciudad
    """))
    print(consulta("""
        SELECT c.ciudad,
               COUNT(p.id) AS total_postulaciones,
               COUNT(DISTINCT p.candidato_id) AS total_candidatos
        FROM candidatos c
        LEFT JOIN postulaciones p ON p.candidato_id = c.id
        GROUP BY c.ciudad
        ORDER BY total_postulaciones DESC, c.ciudad
    """))