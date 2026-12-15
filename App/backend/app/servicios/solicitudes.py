"""Crea una solicitud evaluada, con sus requisitos iniciales."""
from app.esquemas import PeticionEvaluar
from app.servicios.evaluacion import evaluar
from app.servicios.modelo import ServicioModelo
from app.servicios.pagos import a_centavos
from app.servicios.requisitos import REQUISITOS
from app.tablas import RequisitoSolicitud, Solicitud, ahora_utc


def crear_solicitud(peticion: PeticionEvaluar, servicio: ServicioModelo) -> Solicitud:
    """Sin guardar: quien la pide la agrega a la base."""
    e = evaluar(peticion.modo, peticion.datos.model_dump(), peticion.monto, peticion.tasa, servicio)
    return Solicitud(
        cliente_identificacion=peticion.cliente.identificacion,
        cliente_nombre=peticion.cliente.nombre,
        autorizacion_datos=peticion.cliente.autorizacion_datos,
        fecha_autorizacion=ahora_utc(),
        modo=peticion.modo.value,
        entrada=e.entrada,
        monto=peticion.monto,
        tasa=peticion.tasa,
        cuota=float(a_centavos(e.cuota)),
        pd=e.pd,
        banda=e.banda,
        grado=e.grado,
        decision=e.decision,
        ganancia_esperada=e.ganancia_esperada,
        version_modelo=servicio.version(peticion.modo),
        requisitos=[RequisitoSolicitud(nombre=n, estado=estado) for n, estado in REQUISITOS[e.decision]],
    )
