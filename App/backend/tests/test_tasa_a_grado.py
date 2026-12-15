"""Regla tasa -> grado del modo solicitud_nueva (CLAUDE.md, secciones 6 y 12)."""
import pytest

from app.servicios.politica import deducir_grado

AVISO = (
    "La tasa ingresada está fuera del rango observado en los datos "
    "(6,03 % – 22,90 %); el resultado es menos confiable."
)


@pytest.mark.parametrize(
    ("tasa", "grado"),
    [(8.5, "A"), (9.03, "A"), (9.04, "B"), (14, "C"), (30, "G"), (5, "A"), (12, "B")],
)
def test_grado_segun_tasa(servicio, tasa, grado):
    assert deducir_grado(tasa, servicio.tasa_a_grado).grado == grado


@pytest.mark.parametrize("tasa", [5, 6.02, 22.91, 30])
def test_aviso_fuera_de_rango(servicio, tasa):
    assert deducir_grado(tasa, servicio.tasa_a_grado).aviso == AVISO


@pytest.mark.parametrize("tasa", [6.03, 8.5, 9.03, 9.04, 12, 14, 22.9])
def test_sin_aviso_dentro_del_rango(servicio, tasa):
    assert deducir_grado(tasa, servicio.tasa_a_grado).aviso is None


def test_tasa_igual_al_corte_queda_en_el_grado_inferior(servicio):
    regla = servicio.tasa_a_grado
    for corte, grado in zip(regla["cortes_tasa_pct"], regla["grados"]):
        assert deducir_grado(corte, regla).grado == grado
