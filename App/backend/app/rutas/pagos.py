"""Plan de pagos y simulación de abonos."""
from fastapi import APIRouter

from app.esquemas import FilaAbono, FilaPlan, Monto, PeticionAbono, PlanPagos, Plazo, SimulacionAbono, Tasa
from app.servicios.modelo import PLAZO_MESES
from app.servicios.pagos import calcular_plan

router = APIRouter(tags=["pagos"])


@router.get("/plan-pagos")
def plan_pagos(monto: Monto, tasa: Tasa, plazo: Plazo = PLAZO_MESES) -> PlanPagos:
    plan = calcular_plan(monto, tasa, plazo)
    return PlanPagos(
        monto=monto,
        tasa=tasa,
        plazo=plazo,
        cuota=plan.cuota,
        total_intereses=plan.total_intereses,
        total_pagado=plan.total_pagado,
        cuotas=[FilaPlan.model_validate(c) for c in plan.cuotas],
    )


@router.post("/simular-abono")
def simular_abono(peticion: PeticionAbono) -> SimulacionAbono:
    """La cuota se mantiene y el plazo se acorta."""
    original = calcular_plan(peticion.monto, peticion.tasa, PLAZO_MESES)
    nuevo = calcular_plan(peticion.monto, peticion.tasa, PLAZO_MESES, peticion.abono, peticion.cuota_numero)
    return SimulacionAbono(
        cuota=nuevo.cuota,
        abono_aplicado=sum(c.abono_extra for c in nuevo.cuotas),
        cuota_final=nuevo.cuotas[-1].numero,
        total_intereses=nuevo.total_intereses,
        intereses_ahorrados=original.total_intereses - nuevo.total_intereses,
        total_pagado=nuevo.total_pagado,
        cuotas=[FilaAbono.model_validate(c) for c in nuevo.cuotas],
    )
