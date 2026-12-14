import pandas as pd

from analysis import limpiar, contar_coincidentes


def test_limpiar_deja_el_perfil_mas_reciente_por_email():
    df = pd.DataFrame({
        "email": ["ana@example.com", "ANA@example.com"],
        "actualizado": ["2026-01-01", "2026-06-01"],
    })
    resultado = limpiar(df)
    assert len(resultado) == 1
    assert resultado["actualizado"].iloc[0] == pd.Timestamp("2026-06-01")


def test_contar_coincidentes_no_cuenta_a_alguien_de_barcelona():
    df = pd.DataFrame({
        "skills": ["python;aws"],
        "ciudad": ["Barcelona"],
        "actualizado": [pd.Timestamp("2026-12-01")],
    })
    assert contar_coincidentes(df, pd.Timestamp("2026-12-13")) == 0


def test_contar_coincidentes_cuenta_perfil_valido():
    df = pd.DataFrame({
        "skills": ["Python;aws"],
        "ciudad": ["MADRID"],
        "actualizado": [pd.Timestamp("2026-12-01")],
    })
    assert contar_coincidentes(df, pd.Timestamp("2026-12-13")) == 1