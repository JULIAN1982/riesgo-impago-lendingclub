"""Conversaciones con ÁNGEL: límites, historial y respuesta con herramientas."""
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.servicios.angel.configuracion import leer_configuracion
from app.servicios.angel.herramientas import Contexto, definiciones, ejecutar
from app.servicios.angel.instrucciones import mensaje_de_sistema
from app.servicios.angel.privacidad import ocultar_datos_personales
from app.servicios.angel.proveedor import ErrorAngel, transmitir
from app.servicios.documentos.contenido import en_colombia
from app.servicios.modelo import ServicioModelo
from app.tablas import MensajeAgente, Solicitud, ahora_utc

USUARIO, ANGEL = "usuario", "angel"
MAX_VUELTAS = 5  # consultas de herramientas por pregunta
CORTADA = "\n\n(La respuesta quedó incompleta por su extensión. Pídeme que continúe o pregunta por una parte.)"
NO_PUEDO = "No puedo responder eso. Puedo ayudarte con tu solicitud, tu plan de pagos y la política de crédito en general."


@dataclass(frozen=True)
class Charla:
    id: str
    solicitud: Solicitud | None
    mensajes: list[MensajeAgente]


def buscar_con_identificacion(
    sesion: Session, solicitud_id: int, identificacion: str | None, hay_sesion: bool
) -> Solicitud | None:
    """Sin sesión exige la identificación registrada. Con sesión basta el número: el asesor ya ve la solicitud.

    Las solicitudes antiguas no tienen identificación, así que solo se abren con sesión.
    """
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        return None
    escrita, registrada = (identificacion or "").strip(), solicitud.cliente_identificacion
    if not escrita:
        return solicitud if hay_sesion else None
    return solicitud if registrada and escrita.lower() == registrada.lower() else None


def _mensajes(sesion: Session, conversacion_id: str) -> list[MensajeAgente]:
    consulta = select(MensajeAgente).where(MensajeAgente.conversacion_id == conversacion_id)
    return list(sesion.scalars(consulta.order_by(MensajeAgente.id)))


def ultima_charla(sesion: Session, solicitud: Solicitud) -> Charla | None:
    conversacion_id = sesion.scalar(
        select(MensajeAgente.conversacion_id)
        .where(MensajeAgente.solicitud_id == solicitud.id)
        .order_by(MensajeAgente.id.desc())
        .limit(1)
    )
    return Charla(conversacion_id, solicitud, _mensajes(sesion, conversacion_id)) if conversacion_id else None


def nueva_charla(solicitud: Solicitud | None) -> Charla:
    return Charla(str(uuid4()), solicitud, [])


def retomar_charla(sesion: Session, conversacion_id: str) -> Charla:
    mensajes = _mensajes(sesion, conversacion_id)
    if not mensajes:
        raise HTTPException(404, "La conversación no existe. Inicia una nueva.")
    solicitud_id = mensajes[0].solicitud_id
    return Charla(conversacion_id, sesion.get(Solicitud, solicitud_id) if solicitud_id else None, mensajes)


def _preguntas_de_hoy(sesion: Session) -> int:
    """El día empieza a medianoche en Colombia."""
    inicio = en_colombia(ahora_utc()).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    return sesion.scalar(select(func.count()).where(MensajeAgente.rol == USUARIO, MensajeAgente.fecha >= inicio))


def registrar_pregunta(sesion: Session, charla: Charla, texto: str) -> MensajeAgente:
    """Revisa los límites y guarda la pregunta, sin los datos personales del cliente."""
    limites = leer_configuracion()
    texto = texto.replace("\x00", "").strip()
    if not texto:
        raise HTTPException(422, "Escribe una pregunta.")
    if len(texto) > limites.max_caracteres:
        raise HTTPException(422, f"El mensaje puede tener máximo {limites.max_caracteres} caracteres.")
    if sum(m.rol == USUARIO for m in charla.mensajes) >= limites.max_preguntas:
        raise HTTPException(
            429, f"Esta conversación llegó a {limites.max_preguntas} preguntas. Inicia una nueva para seguir."
        )
    if _preguntas_de_hoy(sesion) >= limites.max_diario:
        raise HTTPException(429, "ÁNGEL ya respondió todas las preguntas de hoy. Vuelve a intentarlo mañana.")
    pregunta = MensajeAgente(
        conversacion_id=charla.id,
        solicitud_id=charla.solicitud.id if charla.solicitud else None,
        rol=USUARIO,
        contenido=ocultar_datos_personales(texto, charla.solicitud),
    )
    sesion.add(pregunta)
    sesion.commit()
    return pregunta


def _generar(charla: Charla, pregunta: str, servicio: ServicioModelo) -> Iterator[str]:
    decision = charla.solicitud.decision if charla.solicitud else None
    herramientas = definiciones(decision)
    contexto = Contexto(charla.solicitud, servicio)
    mensajes = [
        {"role": "system", "content": mensaje_de_sistema(decision)},
        *({"role": "user" if m.rol == USUARIO else "assistant", "content": m.contenido} for m in charla.mensajes),
        {"role": "user", "content": pregunta},
    ]
    hay_texto = False
    for vuelta in range(MAX_VUELTAS + 1):
        turno = yield from transmitir(mensajes, herramientas, puede_llamar=vuelta < MAX_VUELTAS)
        hay_texto = hay_texto or bool(turno.texto.strip())
        if turno.fin == "tool_calls" and turno.llamadas:
            if turno.texto:
                yield "\n\n"
            mensajes.append(turno.como_mensaje())
            for llamada in turno.llamadas:
                funcion = llamada["function"]
                resultado = ejecutar(funcion["name"], funcion["arguments"], contexto)
                mensajes.append({"role": "tool", "tool_call_id": llamada["id"], "content": resultado})
            continue
        if turno.fin == "content_filter" and not hay_texto:
            yield NO_PUEDO
        elif not hay_texto:
            raise ErrorAngel("ÁNGEL no pudo completar la respuesta. Intenta con una pregunta más corta.")
        elif turno.fin == "length":
            yield CORTADA
        return


def responder(sesion: Session, charla: Charla, pregunta: MensajeAgente, servicio: ServicioModelo) -> Iterator[str]:
    """Entrega la respuesta por partes y la guarda al terminar. Si falla, la pregunta no queda guardada ni cuenta."""
    partes = []
    try:
        for parte in _generar(charla, pregunta.contenido, servicio):
            partes.append(parte)
            yield parte
    except Exception:
        sesion.delete(pregunta)
        sesion.commit()
        raise
    respuesta = MensajeAgente(
        conversacion_id=charla.id,
        solicitud_id=pregunta.solicitud_id,
        rol=ANGEL,
        contenido="".join(partes).strip(),
    )
    sesion.add(respuesta)
    sesion.commit()
