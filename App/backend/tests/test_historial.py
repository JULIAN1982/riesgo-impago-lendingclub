"""Historial: búsqueda, indicadores y exportación."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from openpyxl import load_workbook
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.servicios.texto import normalizar
from app.tablas import Solicitud

APROBAR, REVISAR, RECHAZAR = "CTRL-01", "CTRL-19", "CTRL-17"
COLOMBIA = timezone(timedelta(hours=-5))


@pytest.fixture
def crear(cliente, casos):
    def _crear(caso=APROBAR, nombre="Ana María Ñáñez", identificacion="CC1020304", modo="cliente_lc", **datos):
        cuerpo = {"modo": modo, **casos[caso]}
        cuerpo["datos"] = {**cuerpo["datos"], **datos}
        cuerpo["cliente"] = {"nombre": nombre, "identificacion": identificacion, "autorizacion_datos": True}
        r = cliente.post("/api/evaluar", json=cuerpo)
        assert r.status_code == 200, r.text
        return r.json()

    return _crear


@pytest.fixture
def buscar(cliente):
    def _buscar(**filtros):
        r = cliente.post("/api/solicitudes/buscar", json=filtros)
        assert r.status_code == 200, r.text
        return [s["id"] for s in r.json()["elementos"]]

    return _buscar


def exportar(cliente, **filtros):
    r = cliente.post("/api/solicitudes/exportar.xlsx", json=filtros)
    assert r.status_code == 200, r.text
    assert "historial_solicitudes.xlsx" in r.headers["content-disposition"]
    libro = load_workbook(BytesIO(r.content))
    assert libro.sheetnames == ["Historial", "Filtros"]
    return libro["Historial"], {f[0]: f[1] for f in libro["Filtros"].iter_rows(values_only=True) if f[0]}


def test_normalizar():
    assert normalizar("  José   ÑÁÑEZ ") == "jose nanez"


@pytest.mark.parametrize(
    "texto", ["Ana María Ñáñez", "ana maria", "NANEZ", "ñáñez", "  ana   ñañez ", "cc1020304", "CC1020", "1.020.304", "0203"]
)
def test_busca_por_nombre_e_identificacion(crear, buscar, texto):
    ana = crear()
    crear(nombre="José Pérez", identificacion="99887766")
    assert buscar(busqueda=texto) == [ana["id"]]


def test_busca_por_proposito_subgrado_y_numero(crear, buscar):
    a = crear(purpose="car", sub_grade="B3", identificacion="AAAAA")
    b = crear(purpose="moving", sub_grade="C1", identificacion="BBBBB")
    assert a["proposito"] == "Vehículo"
    assert buscar(busqueda="vehiculo") == [a["id"]]
    assert buscar(busqueda="b3") == [a["id"]]
    assert buscar(busqueda=str(b["id"])) == [b["id"]]
    assert buscar(busqueda="99999999999999999999") == []


@pytest.mark.parametrize("texto", ["%", "_", "[a-z]", "/", "'", "--", "."])
def test_los_comodines_se_buscan_como_texto(crear, buscar, texto):
    crear()
    assert buscar(busqueda=texto) == []
    con = crear(nombre=f"Ana {texto} Ruiz")
    assert buscar(busqueda=texto) == [con["id"]]


def test_busqueda_vacia_no_filtra(crear, buscar):
    s = crear()
    assert buscar(busqueda="   ") == [s["id"]]


def test_busqueda_se_combina_con_filtros(crear, buscar):
    crear(APROBAR)
    rechazada = crear(RECHAZAR)
    assert buscar(busqueda="ana", decision="Rechazar") == [rechazada["id"]]


def test_indicadores_siguen_los_filtros(cliente, crear):
    creadas = [crear(APROBAR), crear(APROBAR), crear(REVISAR), crear(RECHAZAR, nombre="José Pérez")]

    def indicadores(**filtros):
        return cliente.post("/api/solicitudes/buscar", json=filtros).json()["indicadores"]

    # Cuentan todo lo filtrado, no solo la página
    todas = indicadores(tamano=1)
    assert todas["pd_promedio"] == pytest.approx(sum(s["pd"] for s in creadas) / 4)
    assert {k: v for k, v in todas.items() if k != "pd_promedio"} == {
        "total": 4, "aprobadas": 0.5, "en_revision": 0.25, "rechazadas": 0.25,
    }
    jose = indicadores(busqueda="jose perez")
    assert (jose["total"], jose["rechazadas"], jose["aprobadas"]) == (1, 1, 0)
    assert jose["pd_promedio"] == pytest.approx(creadas[3]["pd"])
    assert indicadores(busqueda="nadie") == {
        "total": 0, "pd_promedio": None, "aprobadas": None, "en_revision": None, "rechazadas": None,
    }


def test_exportar_todas_las_filtradas(cliente, crear):
    creadas = [crear(APROBAR, purpose="car") for _ in range(22)]  # más de una página
    crear(RECHAZAR)
    hoja, _ = exportar(cliente, decision="Aprobar")
    titulos, *filas = hoja.iter_rows()
    assert [c.value for c in titulos] == [
        "Fecha", "Cliente", "Identificación", "Modo", "Propósito", "Monto", "PD", "Banda", "Decisión",
    ]
    assert len(filas) == 22
    s, f = creadas[-1], filas[0]  # la más reciente va primero
    esperada = datetime.fromisoformat(s["fecha"]).astimezone(COLOMBIA).replace(tzinfo=None)
    assert f[0].is_date and abs(f[0].value - esperada) < timedelta(seconds=1)
    assert [c.value for c in f[1:5]] == ["Ana María Ñáñez", "CC1020304", "Cliente LendingClub", "Vehículo"]
    assert (f[5].data_type, f[5].value, f[5].number_format) == ("n", s["monto"], "[$$-240A]#,##0.00")
    assert f[6].data_type == "n" and f[6].value == pytest.approx(s["pd"]) and f[6].number_format.endswith("%")
    assert [c.value for c in f[7:]] == [s["banda"], "Aprobar"]


def test_hoja_de_filtros(cliente, crear):
    crear()
    _, filtros = exportar(
        cliente, desde="2026-12-01T00:00:00-05:00", hasta="2026-12-16T00:00:00-05:00",
        modo="cliente_lc", decision="Aprobar", banda="A", busqueda="=1+1",
    )
    momento = filtros.pop("Fecha y hora de la exportación")
    assert abs(momento - datetime.now(COLOMBIA).replace(tzinfo=None)) < timedelta(minutes=1)
    filtros.pop("Fechas y horas de Colombia.")
    assert filtros == {
        "Desde": "01/12/2026", "Hasta": "15/12/2026", "Modo": "Cliente LendingClub", "Decisión": "Aprobar", "Banda": "A",
        "Texto de la búsqueda": "=1+1",
    }
    _, vacios = exportar(cliente)
    assert [vacios[k] for k in ("Desde", "Hasta", "Modo", "Decisión", "Banda", "Texto de la búsqueda")] == [
        "Sin límite", "Sin límite", "Todos", "Todas", "Todas", "Sin búsqueda",
    ]


def test_textos_no_son_formulas_en_el_excel(cliente, crear):
    crear(nombre="=1+1 Ruiz")
    hoja, _ = exportar(cliente, busqueda="=1+1")
    assert (hoja["B2"].value, hoja["B2"].data_type) == ("=1+1 Ruiz", "s")


def test_solicitud_anterior_sin_datos_del_cliente(cliente, crear, buscar, motor):
    s = crear()
    with Session(motor) as sesion:
        fila = sesion.get(Solicitud, s["id"])
        fila.cliente_nombre = fila.cliente_identificacion = fila.autorizacion_datos = fila.fecha_autorizacion = None
        sesion.commit()
    assert buscar() == [s["id"]]
    assert buscar(busqueda="ana") == []
    hoja, _ = exportar(cliente)
    assert (hoja["B2"].value, hoja["C2"].value) == ("No registrado", "No registrado")


@pytest.mark.parametrize(
    ("filtro", "valor"),
    [("busqueda", "a" * 101), ("desde", "2026-12-01"), ("hasta", "0001-01-01T00:00:00+14:00"), ("banda", "F")],
)
@pytest.mark.parametrize("ruta", ["buscar", "exportar.xlsx"])
def test_filtros_invalidos(cliente, ruta, filtro, valor):
    r = cliente.post(f"/api/solicitudes/{ruta}", json={filtro: valor})
    assert r.status_code == 422
    assert r.json()["detail"][0]["campo"] == filtro


def test_la_migracion_llena_el_nombre_para_buscar():
    """Las solicitudes creadas antes de la migración 0003 también se encuentran por nombre."""
    motor = create_engine("sqlite://", poolclass=StaticPool)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    with motor.connect() as conexion:
        config.attributes["connection"] = conexion
        command.upgrade(config, "0002")
        for id_, nombre in ((1, "José Ñáñez"), (2, None)):
            conexion.execute(
                text(
                    "INSERT INTO solicitudes (id, fecha, modo, entrada, monto, tasa, cuota, pd, banda, grado, decision,"
                    " ganancia_esperada, version_modelo, cliente_nombre)"
                    " VALUES (:id, '2026-12-15', 'cliente_lc', '{}', 1, 1, 1, 0.1, 'B', 'A', 'Aprobar', 0, 'v', :nombre)"
                ),
                {"id": id_, "nombre": nombre},
            )
        command.upgrade(config, "head")
        filas = conexion.execute(text("SELECT cliente_nombre_busqueda FROM solicitudes ORDER BY id")).scalars().all()
    motor.dispose()
    assert filas == ["jose nanez", None]
