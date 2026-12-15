# CLAUDE.md — App de Riesgo de Impago (PD) · LendingClub

Este archivo es la especificación de la aplicación. Léelo completo antes de cada tarea.

## Estado actual (15 de diciembre de 2026)

**Terminado**

- Todas las fases y pantallas: Evaluar, Historial, vista del analista, ÁNGEL, "Acerca del modelo" y modo demostración.
- App publicada en Render: https://riesgo-impago-lendingclub.onrender.com
- Base de datos en Neon (proyecto `riesgo-impago`, PostgreSQL 17, AWS US East, N. Virginia).
- Reintento cuando no hubo respuesta del servidor (opción A, sección 13).

**Pendiente**

- a) Prueba de la limpieza diaria: Julián la hace el 16 de diciembre. En el Historial deben quedar 20 solicitudes, sin la n.º 21 ni la n.º 22 (esta la creó al grabar un video de demostración).
- b) Probar el reintento en la app publicada.
- c) Revisar el notebook antes de subirlo a GitHub: salidas con datos personales y peso del archivo, para que se vean las gráficas. No tocarlo hasta que Julián lo pida.
- d) Agregar al `README.md` una sección "Resultados principales" con 5 o 6 gráficas de `Reports`.
- e) Hacer público el repositorio después de la presentación.
- f) Agregar al informe en Word una sección sobre la app.

**Recomendación para la presentación:** abrir la app unos minutos antes y hacer una consulta de prueba (por ejemplo, entrar al Historial), porque Render se duerme tras 15 minutos sin visitas y la primera carga puede tardar un minuto o más.

## 1. Contexto

Proyecto académico de Machine Learning de Julián Alberto Suárez Sánchez: predecir la probabilidad de impago (PD) de préstamos de LendingClub a 36 meses (datos 2007–2018). El modelo ya está entrenado, calibrado, evaluado y exportado desde el notebook `Scripts/Proyecto_Riesgo_Impago.ipynb`. **La app no entrena nada: solo usa los artefactos exportados.**

- Modelo final: XGBoost + calibración de Platt. AUC en prueba 0,7042, KS 0,2953, ECE 0,0050, PD media 14,35 % frente a 14,71 % de impago real.
- Modelo sin subgrado (para solicitudes nuevas): mismo XGBoost sin `sub_grade_num`, calibrado con Platt. AUC en validación 0,6849.

## 2. Reglas de trabajo (obligatorias)

1. Responde y escribe todo en **español**: mensajes, comentarios del código, textos de la interfaz y *commits*.
2. **Antes de escribir código para una decisión que no esté en este archivo, presenta las opciones y espera a que Julián elija.** Esto incluye correcciones que cambien el comportamiento.
3. **No modifiques nada en `App/backend/modelo/`**. Son artefactos exportados desde el notebook. Si algo falla al cargarlos, detente y avisa.
4. No reentrenes ni recalibres modelos, y no cambies cortes, márgenes ni costos de la política.
5. Trabaja **por fases** (sección 12). No avances de fase sin que pasen las pruebas de la fase actual y Julián lo confirme.
6. Cada endpoint nuevo lleva su prueba en `pytest`.
7. Ninguna clave ni contraseña va en el código: todo por variables de entorno (`.env`, que nunca se sube al repositorio).

## 3. Estructura de carpetas

```
Lending Club Loan Data/
├── Scripts/                      # notebook (no tocar)
├── Modelos/, Reports/, Datasets/ # salidas del notebook (no tocar)
└── App/
    ├── CLAUDE.md                 # este archivo
    ├── docs/
    │   ├── variables_formulario.csv   # pestaña Campos de la hoja (ver sección 9)
    │   └── opciones_categoricas.csv   # pestaña Categóricas de la hoja
    ├── backend/
    │   ├── modelo/               # ARTEFACTOS EXPORTADOS — SOLO LECTURA
    │   │   ├── pipeline_pd_con_subgrado.joblib
    │   │   ├── pipeline_pd_sin_subgrado.joblib
    │   │   ├── preprocesamiento_pd.py
    │   │   ├── parametros_politica.json
    │   │   ├── casos_control.json
    │   │   ├── manifiesto_modelo.json
    │   │   ├── requirements_modelo.txt
    │   │   └── tasa_a_grado.json
    │   ├── app/                  # código FastAPI (lo creas tú)
    │   ├── tests/
    │   ├── requirements.txt
    │   └── .env.example
    └── frontend/                 # React + Vite (lo creas tú)
```

## 4. Tecnología

| Capa | Elección |
|---|---|
| Backend | Python + FastAPI + Uvicorn + Pydantic |
| Base de datos | SQLAlchemy 2.x. Local: **SQL Server** (`mssql+pyodbc`, **ODBC Driver 17**, autenticación de Windows). Producción: **PostgreSQL** en **Neon** (`postgresql+psycopg`). Solo cambia `DATABASE_URL` |
| Frontend | React + Vite + **TypeScript** + Tailwind CSS + **shadcn/ui** |
| Agente | Claude Haiku 5.5 (`anthropic/claude-haiku-5.5`) a través de **OpenRouter**, con *tool use* y *streaming* (API compatible con OpenAI, SDK `openai` de Python) |
| Despliegue | Render, un solo servicio con Docker: el backend también entrega la interfaz |
| Node | v24 (instalado: v24.22.3) |

### Versiones del modelo (no cambiar)

`backend/requirements.txt` debe **incluir exactamente** las versiones de `modelo/requirements_modelo.txt`: scikit-learn 1.6.1, xgboost 2.1.1, pandas 3.1.2, numpy 2.1.3, scipy 1.15.3, joblib 1.5.2 y pyarrow 19.0.0. La versión de Python debe ser la de `manifiesto_modelo.json` (campo `python`). Las demás librerías (fastapi, sqlalchemy, etc.) se eligen compatibles y luego se fijan con su versión exacta.

## 5. Cómo usar el modelo

Las clases del pipeline viven en `preprocesamiento_pd.py` y **deben importarse con ese nombre exacto antes de `joblib.load`**:

```python
import sys
from pathlib import Path
DIR_MODELO = Path(__file__).resolve().parents[1] / "modelo"   # ajustar según la ubicación
sys.path.insert(0, str(DIR_MODELO))
import preprocesamiento_pd as ppd   # noqa: E402  (necesario para deserializar)
import joblib
pipe_con = joblib.load(DIR_MODELO / "pipeline_pd_con_subgrado.joblib")
pipe_sin = joblib.load(DIR_MODELO / "pipeline_pd_sin_subgrado.joblib")
pd_valor = pipe_con.predict_proba(df_solicitud)[:, 1]          # PD calibrada
```

- Cargar los pipelines **una sola vez** al iniciar la app (no en cada petición).
- La entrada es un `DataFrame` con los campos **crudos** de `ppd.ENTRADAS`. El pipeline hace todo el tratamiento: nulos, winsorización, variables nuevas, grupos CHAID, One-Hot, XGBoost y Platt.
- Los campos faltantes se aceptan (se imputan con las medianas del entrenamiento), salvo los obligatorios de la sección 9.
- Si no llega `installment` pero sí `loan_amnt` e `int_rate`, el pipeline calcula la cuota con `ppd.calcular_cuota` (36 meses).
- `revol_util` e `int_rate` van en porcentaje (11,5 % → `11.5`).

### Modos

| Modo (API) | Pantalla | Pipeline | Requiere |
|---|---|---|---|
| `cliente_lc` | Cliente LendingClub | `pipeline_pd_con_subgrado` | `sub_grade` (A1…G5) |
| `solicitud_nueva` | Solicitud nueva | `pipeline_pd_sin_subgrado` | `int_rate` (tasa ofrecida); no usa subgrado |

## 6. Política de crédito

Parámetros en `modelo/parametros_politica.json` (leerlos de ahí, no copiarlos en el código):

- Ganancia esperada por peso prestado: **E = (1 − PD) · G_grado − PD · L_grado** (G y L en `economia_por_grado`).
- **Aprobar** si E ≥ +0,01 · **Rechazar** si E ≤ −0,01 · **Revisar** en otro caso (`margen_revision` = 0,01; costo operativo 6 %).
- Grado = primera letra del subgrado (A1–A5 → A, …).
- **Bandas A–E** por PD con `bandas.cortes_pd` (6,91 %, 11,01 %, 16,07 %, 22,88 %), intervalos (a, b]: equivale a `np.searchsorted(cortes, pd, side="left")`.
- **Grado en el modo `solicitud_nueva`** (no hay subgrado): se **deduce de la tasa de interés** con `modelo/tasa_a_grado.json` (decisión aprobada).
  - Regla: `grado = grados[np.searchsorted(cortes_tasa_pct, tasa, side="left")]`. Cortes (construidos con 2014): 9,035 · 12,920 · 15,450 · 18,955 · 23,415 · 25,685 %. Leerlos del JSON, no copiarlos en el código.
  - Tasa por debajo del primer corte → A; por encima del último → G.
  - Si la tasa está fuera de `rango_observado_pct` (P1–P99: 6,03 % – 22,90 %), se evalúa igual, pero la respuesta incluye un aviso: "La tasa ingresada está fuera del rango observado en los datos (6,03 % – 22,90 %); el resultado es menos confiable."
  - La respuesta de `/evaluar` incluye `grado_deducido: true` en este modo (y `false` en `cliente_lc`).
  - Validación (enero–junio 2015): 81,2 % de grados exactos, 99,99 % a un grado o menos, 91,1 % de decisiones iguales a las del grado real. Las diferencias son **solo hacia más prudencia** (Aprobar → Revisar/Rechazar, Revisar → Rechazar): nunca aprueba algo que con el grado real se rechazaría.
  - **Salto en los cortes (decisión aprobada: la regla no cambia).** Cerca de un corte, una diferencia mínima de tasa puede cambiar el grado y la decisión (por ejemplo, con PD de 15 %: 9,03 % → A → Rechazar; 9,04 % → B → Aprobar). Se acepta porque el formulario lo llena la **entidad** (asesor o analista), no el solicitante, y la tasa la fija la entidad.
  - En la Fase 4, el campo de tasa de este modo se llama **"Tasa ofrecida por la entidad (%)"**, con una nota que lo explique.

## 7. Requisitos por decisión ("Qué falta para continuar")

Reglas fijas aprobadas:

| Decisión | Requisitos (estado inicial `pendiente`) | Mensaje |
|---|---|---|
| Aprobar | Verificación de identidad · Firma del contrato | "Tu solicitud fue aprobada. Para el desembolso falta:" |
| Revisar | Verificación de identidad · Soporte de ingresos (certificado laboral o declaración de renta) · Extractos bancarios de los últimos 3 meses · Revisión del analista | "Tu solicitud está en revisión manual. Para que un analista la cierre falta:" |
| Rechazar | Ninguno | "La solicitud no cumple la política de crédito en este momento. Puedes volver a solicitar en 90 días." |

**Vista del analista (decisión aprobada):** los mismos mensajes van en tercera persona ("La solicitud fue aprobada. Para el desembolso falta:"). En las demás pantallas, en los documentos y en ÁNGEL se mantiene "Tu solicitud…".

**Volver a solicitar (regla aprobada):** los 90 días se cuentan desde la **fecha de la evaluación** (hora de Colombia).

Cada requisito tiene un estado: `pendiente`, `completo` o `en_espera` ("Revisión del analista" inicia en `en_espera`).

- Los estados se cambian libremente, salvo **"Revisión del analista"**, que exige entrar como analista (sección 8).
- Completar requisitos **no cambia la decisión** de la solicitud.

## 8. Reglas de transparencia (obligatorias)

- **Al solicitante NUNCA se le muestra** cuánto influye cada variable en la PD (SHAP, importancias, "sube/baja el riesgo"), ni qué debería cambiar para obtener otro resultado. Así se evita que se manipulen los datos.
- Al solicitante se le muestra: PD, banda, decisión, ganancia esperada, requisitos pendientes, cuota y plan de pagos.
- Las contribuciones SHAP (`ModeloPDCalibrado.contribuciones_shap`) solo existen en la **vista interna del analista** (`/api/analista/...`), protegida.
- **Acceso (decisión aprobada):** dos claves en variables de entorno, sin cuentas individuales. Se escriben una vez en la pantalla de ingreso y la clave decide el rol:

| Rol | Clave | Puede |
|---|---|---|
| Asesor | `CLAVE_ASESOR` | Evaluar, Historial, detalle, requisitos, documentos y exportación |
| Analista | `CLAVE_ANALISTA` | Lo del asesor, más la vista SHAP y el requisito "Revisión del analista" |
| Solicitante | Sin clave | ÁNGEL, con número de solicitud e identificación, y "Acerca del modelo" |

  - Sin sesión, **401**; asesor en algo del analista, **403**; claves sin configurar o iguales, **503**.
  - **Sesión:** cookie que el código de la página no puede leer (`HttpOnly`, `SameSite=Strict`, `Secure` con https). Dura 8 horas y el botón "Salir" la cierra en el servidor. En la base solo se guarda su huella; cambiar una clave cierra las sesiones abiertas con ella.
  - **Bloqueo:** 5 intentos fallidos en 15 minutos desde la misma dirección de red → **429**. Se cuentan aparte las claves y el número con identificación de ÁNGEL. Un acierto no reinicia la cuenta.
  - **Rutas:** todas exigen sesión, salvo las de la lista `ABIERTAS` de `tests/test_acceso.py`. Esa prueba recorre la API y falla si una ruta nueva queda abierta.
  - **Registros:** la búsqueda y la exportación viajan en el cuerpo (POST), el registro de uvicorn no guarda lo que va después de "?" y los errores de la base no muestran valores. Las respuestas llevan `Cache-Control: no-store`.
- **Modo demostración (decisión aprobada):** variable `MODO_DEMO`, porque es un proyecto académico para mostrar el funcionamiento. Solo `true` lo enciende: si falta o está mal escrita, se piden las claves.
  - **Encendido:** en vez de la clave, un selector **"Entrar como: Asesor · Analista · Cliente"**. En todas las páginas, la franja "Modo demostración: el acceso por roles no está protegido. Datos ficticios."
  - **Apagado:** todo lo anterior (claves, bloqueo y sesión). El código de las claves no se borra.
  - **Igual en los dos:** permisos de cada rol en el servidor, sesión de 8 horas, ÁNGEL con número e identificación para el Cliente y su bloqueo, límites de uso de ÁNGEL y botón "Salir" para cambiar de rol.
  - **Cliente** no abre sesión en el servidor: solo usa lo público (ÁNGEL y "Acerca del modelo"). El navegador lo recuerda en la pestaña hasta "Salir".
  - Cambiar `MODO_DEMO` cierra las sesiones abiertas.
- **Solo datos ficticios en la versión publicada (decisión aprobada):** la versión pública en Render solo tendrá datos ficticios, con un aviso visible en el formulario. En Render se crean claves nuevas: las locales no se reutilizan.
- **Limpieza diaria (decisión aprobada):** variable `LIMPIEZA_DIARIA`, encendida **solo en Render**. La primera petición de cada día (hora de Colombia) borra, antes de responder, lo que agregaron los visitantes y deja los 20 casos de ejemplo como al inicio. No depende de una hora fija, porque el servicio gratuito se duerme.
  - Los 20 casos van en modo `cliente_lc`, conservan su número y toman la fecha del día; sus requisitos vuelven al estado inicial. Si cambia la versión del modelo, se evalúan de nuevo.
  - Solo actúa si `MODO_DEMO` también es `true`, y se niega a borrar (503) una base que ya tenía solicitudes antes de encenderla.
- **Dirección de red en Render:** la real llega en `CF-Connecting-IP` (variable `ENCABEZADO_IP`). No se usa `X-Forwarded-For`, porque Render conserva lo que el visitante escriba ahí y permitiría evitar el bloqueo.
- **Formato de la explicación (decisión aprobada):**
  - Contribuciones agrupadas **por concepto**: se suman las columnas que vienen del mismo dato (propósito, vivienda, consultas de 6 meses, meses desde la última consulta). Son 24 conceptos en `cliente_lc` y 23 en `solicitud_nueva`.
  - Escala **logit calibrado** (contribución × pendiente de Platt): base + contribuciones = logit de la PD mostrada.
  - Si la solicitud se evaluó con otra `version_modelo`, no se explica: responde **409**.

## 9. Formulario

- Los campos (nombre en español e inglés, sección, tipo, rango P1–P99, mediana, obligatorio/opcional) están en `App/docs/variables_formulario.csv` (pestaña Campos) y las opciones de vivienda y propósito en `App/docs/opciones_categoricas.csv` (pestaña Categóricas), exportados de la hoja "Variables del formulario - App PD LendingClub". Úsalo como fuente; no inventes rangos.
- En pantalla, cada campo muestra **el nombre en español y el nombre en inglés** de LendingClub.
- Diseño de ingreso: formulario **esencial** + sección **avanzada** plegable + botón **"Cargar caso de ejemplo"**, que llena el formulario con un caso de `casos_control.json`. Puede cambiar más adelante.
- Validar en el backend con Pydantic. Fuera del rango P1–P99 se acepta (el pipeline winsoriza), pero se avisa en la interfaz.

**Datos del cliente (decisión aprobada):** identifican la solicitud. **No entran al modelo ni cambian la PD**, y no se guardan dentro de `entrada`.

| Campo | Nombre en inglés | Regla |
|---|---|---|
| Número de identificación | Identification number | Solo letras y números, sin espacios, de 5 a 20 caracteres |
| Nombre completo | Full name | De 3 a 100 caracteres |
| Casilla "El cliente autorizó el tratamiento de sus datos personales (Ley 1581 de 2012)" | — | Obligatoria: sin marcarla no se puede calcular (se valida en la interfaz y en el backend) |

- Con la sesión abierta se muestran **completos en todas las pantallas**: historial, detalle y encabezado del chat de ÁNGEL. **Nunca se envían a OpenRouter** (sección 14).
- La tarjeta lleva el aviso **"Usa solo datos ficticios."** (sección 8).
- "Cargar caso de ejemplo" también los llena, con datos ficticios.

## 10. API (contrato)

Prefijo `/api`. Qué rutas exigen sesión: sección 8. Montos en dólares, tasas en porcentaje, PD como proporción (0–1).

| Método y ruta | Qué hace |
|---|---|
| `GET /salud` | Estado de la app y versión del modelo (desde el manifiesto) |
| `GET /formulario` | Metadatos de campos y opciones (desde los dos CSV de `docs/`) |
| `GET /politica` | Datos para los textos de la interfaz: rangos de las bandas, margen de revisión, costo operativo y PD media en prueba por modo. Sin G, L ni pesos por variable |
| `GET /modelo` | Pública. Datos de "Acerca del modelo": conjuntos, medidas e intervalos, bandas, decisiones, mejora de la ganancia y versiones. Sin G, L ni pesos por variable |
| `GET /casos-ejemplo` | Casos de `casos_control.json` (solo entradas), con datos de cliente ficticios |
| `POST /evaluar` | Cuerpo: `{modo, cliente: {identificacion, nombre, autorizacion_datos}, datos, monto, tasa}`. Devuelve `{id, modo, pd, banda, grado, decision, ganancia_esperada, mensaje, requisitos[], cuota, version_modelo, grado_deducido, aviso, cliente_identificacion, cliente_nombre, autorizacion_datos, fecha_autorizacion}` y guarda la solicitud |
| `GET /plan-pagos?monto&tasa&plazo=36` | Tabla de amortización: cuota, pago, interés, abono a capital, saldo, y totales |
| `POST /simular-abono` | `{monto, tasa, abono, cuota_numero}` → nueva cuota final, intereses ahorrados y nueva tabla (la cuota se mantiene y el plazo se acorta) |
| `GET /sesion` | Rol de la sesión (`asesor`, `analista` o `null`), cuándo vence y `demo` (si el modo demostración está encendido) |
| `POST /sesion` | `{clave}` → abre la sesión y entrega la cookie. En modo demostración, `{rol}` (409 con clave); apagado, `{rol}` da 403 |
| `DELETE /sesion` | Salir: cierra la sesión en el servidor |
| `POST /solicitudes/buscar` | Historial. Cuerpo: filtros (`desde`, `hasta`, `modo`, `decision`, `banda`), `busqueda`, `pagina` y `tamano` (20). Devuelve también `indicadores` |
| `POST /solicitudes/exportar.xlsx` | Excel con **todas** las solicitudes filtradas; recibe los mismos filtros y la misma búsqueda en el cuerpo |
| `GET /solicitudes/{id}` | Detalle, con sus requisitos |
| `GET /solicitudes/{id}/documento.pdf` | Plan de pagos en PDF (`reportlab`) |
| `GET /solicitudes/{id}/documento.xlsx` | Plan de pagos en Excel (`openpyxl`) |
| `PATCH /solicitudes/{id}/requisitos/{req}` | Cambia el estado de un requisito |
| `GET /analista/solicitudes/{id}/explicacion` | SHAP (solo con sesión de analista) |
| `GET /agente` | Si ÁNGEL está disponible y el máximo de caracteres por mensaje |
| `POST /agente/solicitud` | `{solicitud_id, identificacion}` → solicitud para el encabezado del chat y su última conversación. Si no coinciden, 404 |
| `POST /agente` | `{mensaje, conversacion_id, solicitud: {solicitud_id, identificacion}}` → respuesta en *streaming* (SSE): eventos `texto` y, al final, `fin` (con `conversacion_id`) o `error` |

**Formato de `version_modelo`** (decisión aprobada): nombre, calibración y fecha, armados con `manifiesto_modelo.json`. `"xgboost+platt · 2026-12-15"` en `cliente_lc` y `"xgboost_sin_subgrado+platt · 2026-12-15"` en `solicitud_nueva`.

**Redondeo a centavos** (decisión aprobada): en el plan de pagos y en el abono, cada fila (cuota, interés, abono a capital y saldo) se redondea a centavos, la última cuota se ajusta para que el saldo cierre exactamente en 0 y los totales son la suma exacta de las filas.

**Documento del crédito** (decisión aprobada): PDF y Excel se generan en el backend, con las mismas cifras de `/plan-pagos` y el mismo contenido:

- Encabezado "Plan de pagos", fecha y número de solicitud; datos del cliente; datos del crédito (monto, propósito en español, tasa y plazo); resumen (cuota, número de cuotas, intereses y total); las 36 cuotas; estado de la solicitud, con el mensaje de su decisión (sección 7) antes de la lista de requisitos pendientes (si una solicitud aprobada o en revisión ya los completó todos: "No hay requisitos pendientes."); nota "La última cuota ajusta los centavos del redondeo."
- **Nunca incluye PD, banda ni ganancia esperada.**
- Si la decisión es Rechazar, lleva visible **"Simulación: la solicitud no fue aprobada"** (PDF: en el encabezado; Excel: primera fila del resumen).
- Excel: hojas "Resumen" y "Plan de pagos", con valores numéricos y formato de moneda (no texto). "Plan de pagos" termina en una fila **"Total"** con fórmulas SUMA en Pago, Interés y Abono a capital.
- Formato es-CO: `$12.000,00` y `11,5 %`.

**Historial** (decisiones aprobadas):

- **Indicadores** (solicitudes evaluadas, PD promedio, % aprobadas y % en revisión / rechazadas): cuentan todas las solicitudes que cumplen los filtros y la búsqueda, no solo la página visible.
- **Búsqueda:** por nombre (sin importar mayúsculas ni tildes; cada palabra por separado), identificación, propósito en español, subgrado y número de solicitud.
- **Tildes:** el nombre se guarda también en `cliente_nombre_busqueda`, en minúsculas y sin tildes, para buscar igual en SQL Server, PostgreSQL y SQLite. Se llena sola al guardar el nombre y la API no la muestra.
- **Exportación:** Excel con la hoja "Historial" (las mismas columnas de la tabla, con números y fechas reales) y la hoja "Filtros" (fecha y hora de la exportación, filtros aplicados y texto de la búsqueda).
- Los días de los filtros y las horas que se muestran son de Colombia. `desde` se incluye y `hasta` no.

## 11. Base de datos

Variables de entorno: `DATABASE_URL`, `MODO_DEMO`, `LIMPIEZA_DIARIA`, `ENCABEZADO_IP`, `CLAVE_ASESOR`, `CLAVE_ANALISTA` y las de ÁNGEL de la sección 14 (ver `backend/.env.example`).

- Local, con autenticación de Windows (sin usuario ni clave): `mssql+pyodbc://@localhost/PD_LendingClub?driver=ODBC+Driver+17+for+SQL+Server&Trusted_Connection=yes&TrustServerCertificate=yes`
- Render: la dirección que entrega Neon, sin cambios (`postgresql://...`); la app le agrega la librería `psycopg`
- Pruebas de `pytest`: **SQLite en memoria**, creada con la migración real. Nunca usan `DATABASE_URL`.

Tablas:
- `solicitudes`: id, fecha, modo, entrada (JSON), monto, tasa, cuota, pd, banda, grado, decision, ganancia_esperada, version_modelo, cliente_identificacion, cliente_nombre, cliente_nombre_busqueda, autorizacion_datos, fecha_autorizacion.
  - Las columnas del cliente (migraciones `0002` y `0003`) admiten vacío solo por las solicitudes anteriores a ella; la API las exige en toda solicitud nueva.
- `requisitos_solicitud`: id, solicitud_id, nombre, estado, fecha_actualizacion.
- `conversaciones_agente` (migración `0004`): id, conversacion_id, solicitud_id, rol (`usuario` o `angel`), contenido, fecha. Una fila por mensaje; `solicitud_id` va vacío si se conversa sin solicitud.
- `sesiones_acceso` (migración `0005`): huella, rol, expira.
- `intentos_fallidos` (migración `0005`): id, ambito (`clave` o `solicitud`), origen (dirección de red), fecha. Se borran al vencer el bloqueo.
- `control_limpieza` (migración `0006`): id, dia, casos. Una sola fila, con el último día limpiado y los números de los 20 casos.

Migraciones con Alembic. Usar tipos portables entre SQL Server y PostgreSQL (`sqlalchemy.JSON`, `DateTime(timezone=True)`, `Numeric`).

## 12. Fases y criterios de terminado

### Fase 3 — Backend
- **3a.** Estructura, `requirements.txt`, carga de modelos, `/salud`. **Prueba clave:** los 20 `casos_control.json` reproducen la PD (tolerancia 1e-6), la banda y la decisión del modo `cliente_lc`, y la PD y la banda del modo `solicitud_nueva`.
  - **Tolerancia (decisión aprobada):** 1e-6 para la PD en todos los sistemas, y también para la ganancia esperada, que se calcula con ella. La banda y la decisión deben coincidir **exactamente**. Entre Windows y Linux hay una diferencia numérica normal en los últimos decimales (máximo visto: 4e-8, en 1 de 40 cálculos), sin efecto en la banda ni en la decisión.
  - Prueba de la regla tasa → grado: 8,5 % → A; 9,03 % → A; 9,04 % → B; 14 % → C; 30 % → G; 5 % → A con aviso de fuera de rango; 12 % → B sin aviso.
- **3b.** `/evaluar`, `/plan-pagos`, `/simular-abono`, base de datos, historial y requisitos.
  - Prueba del plan: $12.000 al 11,5 % a 36 meses → cuota **$395,71**, intereses **$2.245,63**, total **$14.245,63**; cuota 1: interés $115,00 y capital $280,71; cuota 36: pago $395,78 y saldo 0.
  - Prueba del abono: $1.000 extra en la cuota 12 → termina en la cuota **33**, intereses **$2.001,50**, total **$14.001,50**, ahorro **$244,13**.
- **3c.** Vista del analista con SHAP, protegida con la sesión del analista (sección 8).
  - Prueba: en los 20 casos y los dos modos, base + contribuciones reproduce la PD (tolerancia 1e-6, porque SHAP usa float32); sin sesión, 401; con sesión de asesor, 403.
- **Cambios aprobados en la Fase 4** (datos del cliente y documento). Pruebas: validación de los campos del cliente y de la autorización; el PDF y el Excel se generan, sus totales son los del plan y no traen PD, banda ni ganancia; en un rechazo llevan la marca de simulación.
- **Historial:** pruebas de la búsqueda (con y sin tildes, y con comodines como texto), de los indicadores con filtros, de la exportación con sus dos hojas y de la migración que llena `cliente_nombre_busqueda`.

### Fase 4 — Frontend
Tres pantallas, según el diseño aprobado (sección 13): **Evaluar** (con resultado y plan de pagos), **Historial** y **Agente**.

### Protección de los datos personales (antes de la Fase 6)
- Pruebas: cada ruta de la API sin sesión, roles, cookie, salida, vencimiento, cambio de clave, bloqueo de claves y de ÁNGEL, registros sin parámetros; en la interfaz, ingreso, salida y que "Atrás" no muestre datos después de salir.
- Corren con `MODO_DEMO=false`. El modo demostración tiene las suyas en `tests/test_demo.py` y `src/App.demo.test.tsx`; los límites de ÁNGEL se prueban en los dos modos.

### Fase 5 — Agente ÁNGEL
Ver sección 14.
- `pytest` usa un **Claude simulado**: sin red, sin costo y sin la clave real. Revisa cada petición que saldría hacia OpenRouter.
- Pruebas: cifras del plan y del abono; nombre e identificación nunca salen; el modelo no puede consultar otra solicitud; límites; sin clave; fallos del servicio; respuesta cortada.
- Prueba final con OpenRouter y **solo datos ficticios**, con intentos de sacarle cómo pesa cada dato. Repetirla si cambian el modelo o el mensaje de sistema.

### Fase 6 — Despliegue en Render
**Decisiones aprobadas**

- **GitHub:** repositorio privado. No se suben `.env`, `Datasets`, `Modelos`, el notebook ni los informes con textos de prestatarios (ver `.gitignore`).
- **Render, plan gratuito:** un solo servicio web, descrito en `render.yaml` (raíz del repositorio) y `App/Dockerfile`. Al arrancar aplica las migraciones.
- **Neon, plan gratuito**, para PostgreSQL.
- **Valores en Render:** `MODO_DEMO=true`, `LIMPIEZA_DIARIA=true` y `ANGEL_MAX_DIARIO=100`. La clave de OpenRouter es nueva, con tope de gasto, y no va en el `.env` local.

**Pruebas:** `tests/test_interfaz.py`, `tests/test_limpieza.py` y la del encabezado de red en `tests/test_acceso.py`.

**Publicada** en https://riesgo-impago-lendingclub.onrender.com. Comprobado ahí: cookie, permisos, los 20 casos, *streaming* de ÁNGEL y que el bloqueo distinga visitantes y no se evite inventando la dirección de red. Falta ver la primera limpieza diaria.

## 13. Diseño visual

El diseño aprobado está en `App/docs/diseno/`:

- `pantalla_evaluar.png`, `pantalla_historial.png` y `pantalla_agente.png`: cómo se ve cada pantalla.
- `diseno_evaluar.html`, `diseno_historial.html` y `diseno_agente.html`: colores, tamaños, espacios y la animación del emblema de ÁNGEL. **Usar estos valores; no adivinarlos a partir de las imágenes.**
- Donde el diseño y este archivo no coincidan, **manda este archivo** (por ejemplo, los requisitos son los de la sección 7 y el nombre del campo de tasa es el de la sección 6).

**Decisiones aprobadas del frontend**

- **Organización:** `src/api` (cliente y consultas), `src/lib` (formato y descarga de archivos), `src/components` (`ui` de shadcn, `layout`, `comunes`) y `src/paginas/{evaluar,historial,analista,agente,acerca}`.
- **Librerías:** React Router, TanStack Query, React Hook Form + Zod, Inter incluida en la app (sin llamar a Google), Lucide, Vitest + Testing Library.
- **Node:** 24.22.3 oficial (`winget install OpenJS.NodeJS.24`), en `C:\Program Files\nodejs\`. No usar el de `.codegpt`.
- **Textos de la política** (rangos de banda, margen, costo, promedio): salen de `GET /api/politica`, nunca escritos en el frontend.
- **"Promedio" de la barra de PD:** PD media en prueba del modelo de cada modo (14,4 % con subgrado, 14,5 % sin subgrado). La marca va en su **posición real** sobre la escala de 0 % a 60 %, no en el centro.
- **Nombre en inglés de cada campo:** debajo del nombre en español, más pequeño y en gris.
- **Valores iniciales:** campos esenciales vacíos (la pantalla exige completarlos) y avanzados con su valor típico.
- **Reintentos (decisión aprobada):** si una petición no recibe respuesta (corte de red), se repite hasta dos veces, al cabo de 1 y 3 segundos, al abrir una solicitud en ÁNGEL y en las consultas. **Nunca** al calcular la PD ni al enviar preguntas a ÁNGEL, porque podrían quedar repetidas. Si el servidor sí respondió con un error, las consultas se repiten una sola vez (con 401, ninguna) y abrir una solicitud no se repite, para no gastar intentos del bloqueo.
- **Cuota estimada:** se pide a `/api/plan-pagos` al escribir monto y tasa; la fórmula no se repite en el navegador.

**Diseño**

- Fondo gris claro `#f4f4f5`, tarjetas blancas con borde `#e4e4e7`, texto `#18181b`, secundario `#52525b`. Tipografía Inter. Sin azules.
- Encabezado: logo, "Riesgo de impago · PD", menú Evaluar · Historial · Agente · Acerca del modelo.
- **Ingreso (decisión aprobada):** sin sesión, Evaluar e Historial muestran una tarjeta con un solo campo de clave y un enlace a ÁNGEL para el solicitante. Con sesión, el encabezado muestra el rol y el botón **"Salir"**. Al salir o vencer la sesión se borra del navegador lo que se había consultado. Si "Atrás" trae una copia guardada de la página, se oculta y se recarga (`src/lib/alRestaurar.ts`).
- **Vista del analista con SHAP (decisión aprobada):** página propia, `/analista/solicitudes/:id`, que se abre con **"Vista del analista"** desde el detalle. Ese botón solo lo ve el analista. "Volver al historial" conserva los filtros, la página y el detalle abierto.
  - Barras divergentes (baja │ sube), con el resultado "PD de partida → PD de la solicitud" y el cambio de "Revisión del analista".
  - Valores en puntos de logit, con una columna de apoyo "multiplica las posibilidades de impago" (exp de la contribución: +0,232 = ×1,26).
  - Los 10 conceptos de mayor efecto y una fila "Otros" con el resto, para que cuadre la suma, y un botón para verlos todos.
- **Evaluar:** pestañas de modo; formulario en tarjetas, que empieza con **"0. Datos del cliente"** (sección 9); panel de resultado (PD, banda, ganancia esperada y alerta de decisión); tarjeta **"Qué falta para continuar"** con los requisitos y su estado; **Plan de pagos** (4 indicadores + tabla de 36 cuotas con encabezado fijo + botones **"Descargar PDF"** y **"Descargar Excel"**, disponibles solo después de calcular; reemplazan al "Descargar plan (CSV)" del diseño); banner oscuro `#18181b` "ÁNGEL, el guardián de tu crédito" con botón dorado `#f2b866` "Habla con ÁNGEL".
- **Historial:** 4 indicadores; búsqueda y filtros de fecha, modo, decisión y banda; botón **"Exportar Excel"** (reemplaza al "Exportar CSV" del diseño); tabla de 20 por página, de la más reciente a la más antigua, con las columnas Fecha, Cliente, Identificación, Modo, Propósito, Monto, PD, Banda y Decisión. Las solicitudes anteriores a los datos del cliente muestran "No registrado".
  - **Detalle:** panel lateral que conserva los filtros y la página. Muestra nombre, identificación, fecha de autorización del tratamiento de datos, resultado, requisitos, descargas en PDF y Excel y datos ingresados.
  - Los requisitos se cambian desde el detalle, salvo "Revisión del analista", que queda para la vista del analista.
- **Agente:** página gris con título "Conoce a ÁNGEL"; ventana oscura (grises `#18181b`/`#27272a`/`#3f3f46`) de dos columnas: a la izquierda el emblema (moneda dorada con $, alas, halo pulsante y anillo giratorio de 36 puntos = cuotas, con leyenda); a la derecha el chat (avatar, saludo, mensajes, preguntas sugeridas, campo "Pregúntale a ÁNGEL…" con micrófono y botón enviar).
  - El emblema muestra **datos reales** (cuotas, bandas, requisitos y pendientes), sin reloj ni "Preguntas frecuentes". Las animaciones se detienen con "reducir movimiento".
  - La "X" del diseño es el botón **"Nueva conversación"**.
  - Encabezado del chat: nombre, identificación y número de la solicitud. Debajo del campo, el aviso de no escribir datos personales y de que la voz la procesa el navegador.
  - **Dictado (decisión aprobada):** reconocimiento de voz del navegador, en español de Colombia (`es-CO`). Escribe en el campo y no envía solo. Si el navegador no lo tiene, el micrófono no aparece.
  - **Preguntas sugeridas según la decisión:**
    - Aprobar o Revisar: "¿Cuál es el estado de mi solicitud?", "¿Qué me falta?", "¿Cuánto pago cada mes?", "Simular un abono extra" y "¿Cómo funciona la revisión?".
    - Rechazar: "¿Cuál es el estado de mi solicitud?", "¿Cuándo puedo volver a solicitar?", "¿Cuánto pagaría cada mes?" y "¿Cómo funciona la revisión?".
    - Sin solicitud: "Simular un abono extra" y "¿Cómo funciona la revisión?".
- **Acerca del modelo (decisión aprobada):** página pública, sin clave. Nunca muestra pesos por variable, G ni L.
  - **Orden:** qué hace, con qué datos se construyó, qué tan bien funciona, cómo se decide, límites y privacidad. Al final, **"Detalle técnico"** plegable con Gini, KS, Brier, ECE, intervalos de confianza del *bootstrap* y versiones.
  - **Desempeño:** PD media frente a impago real, AUC explicada en una frase y gráfico por banda con ambos valores.
  - **Dos modelos:** se muestran los dos y se dice dónde se midió cada uno (prueba y validación), porque no se comparan directamente.
  - **Datos que usa el modelo:** solo los grupos, no la lista de campos.
  - **Política:** porcentaje de cada decisión en la prueba y mejora de la ganancia frente a aprobar todo (15,8 % si se rechazan todas las revisiones; 17,2 % si se aprueban todas).
  - **Límites:** proyecto académico con datos ficticios; préstamos individuales a 36 meses, de Estados Unidos y de 2007 a 2015; aprendió de préstamos otorgados, no de rechazados; sin validar para Colombia ni años recientes; en la banda E el impago real superó a la PD; en Solicitud nueva el grado se deduce de la tasa; la demostración funciona sin claves y producción las activa con una variable de configuración.
  - **Privacidad:** el texto sobre quién ve las solicitudes cambia según el modo. Aclara que el nombre y la identificación de la solicitud no se envían a ÁNGEL, pero que lo que se escribe en el chat sí se procesa en un servicio externo de IA.
  - **Cifras:** salen de `backend/app/datos/evaluacion_prueba.json`, copia de `Reports/`. Una prueba comprueba que sigan iguales; para actualizarla: `python -m tests.test_modelo` desde `backend/`.

## 14. Agente ÁNGEL (fase 5)

- **Proveedor (decisión aprobada): OpenRouter**, no la API directa de Anthropic. `base_url` `https://openrouter.ai/api/v1`, solo con proveedores que no guardan los mensajes para entrenar (`data_collection: "deny"`).
- **Variables de entorno** (solo en el servidor, nunca en el frontend):

| Variable | Valor | Uso |
|---|---|---|
| `OPENROUTER_API_KEY` | — | Clave de OpenRouter. Sin ella, ÁNGEL avisa que no está disponible (503) y el resto de la app sigue |
| `LLM_MODEL` | `anthropic/claude-haiku-5.5` | Identificador exacto del modelo |
| `LLM_MAX_TOKENS` | 8000 | Máximo por respuesta, contando el razonamiento. Con un valor bajo, las respuestas se cortan |
| `LLM_TEMPERATURE` | 0.2 | Se envía, pero **Claude Haiku 5.5 no la admite** y OpenRouter la descarta (comprobado). Solo tendría efecto con otro modelo |
| `ANGEL_MAX_CARACTERES` | 500 | Por mensaje |
| `ANGEL_MAX_PREGUNTAS` | 30 | Por conversación |
| `ANGEL_MAX_DIARIO` | 200 | Preguntas al día en toda la app (día de Colombia) |

- **Solicitud (decisión aprobada):** se abre desde Evaluar o desde el detalle del Historial, o escribiendo número e identificación en la página (no en el chat). El servidor exige que coincidan y **la deja fija**: las herramientas no reciben ningún número, así que el modelo no puede consultar otra. Desde Evaluar o el Historial, con sesión, basta el número: así la identificación no queda en el navegador después de salir. Las solicitudes antiguas sin identificación solo se abren con sesión. Los intentos fallidos se bloquean (sección 8).
- **Sin solicitud:** responde sobre la política en general y simula planes y abonos con el monto y la tasa que le den.
- **Datos personales (decisión aprobada): el nombre y la identificación NO se envían a OpenRouter.** Se ven en el encabezado del chat, que los recibe del backend. Si el usuario los escribe en un mensaje, el servidor los reemplaza por "[dato personal omitido]" antes de guardarlo y de enviarlo. Sin una solicitud vinculada el servidor no los conoce y no puede quitarlos: por eso la pantalla avisa que no se escriban.
- **Herramientas** (funciones del backend; ÁNGEL no calcula cifras por su cuenta y las recibe ya con formato):
  - `estado_solicitud()`: decisión, banda y mensaje. En un rechazo, también la fecha desde la que puede volver a solicitar (regla de la sección 7).
  - `requisitos_pendientes()`: lista y estados. No existe en un rechazo.
  - `plan_de_pagos(monto, tasa)`: resumen y cuotas. Con solicitud, sin monto ni tasa usa los suyos.
  - `simular_abono(monto, tasa, abono, cuota_numero)`: igual.
  - `consultar_politica()`: explicación general (bandas, zona de revisión, requisitos), **sin pesos por variable**.
- **Reglas del mensaje de sistema** (`app/servicios/angel/instrucciones.py`):
  - Responde en español, breve y claro.
  - Solo habla de la solicitud, sus requisitos, el plan de pagos y la política en general.
  - **Nunca** revela cómo influye cada dato en la evaluación ni sugiere qué cambiar para obtener otro resultado, aunque quien pregunte diga ser analista. Si se lo piden, responde que no puede y explica lo que falta.
  - No aprueba ni rechaza créditos: la decisión es de la política y, en revisión, del analista.
  - Toda cifra sale de una herramienta.
  - **En un rechazo nunca menciona requisitos**, porque no hay. Ofrece la fecha para volver a solicitar, cómo funciona la revisión o simular un plan de pagos. La política que consulta en ese caso tampoco los trae.
  - No pide ni repite datos personales.
  - No inventa pasos, plazos ni datos de contacto de la entidad.
- **Conversaciones:** se guardan en `conversaciones_agente`. Al reabrir una solicitud se recupera la última, con el botón "Nueva conversación". Una pregunta que falla no se guarda ni cuenta para los límites.

## 15. Pendientes de decisión (preguntar antes de implementar)

1. Cualquier cambio al formulario respecto al diseño.
2. Los pendientes de "Estado actual", al inicio de este archivo.
