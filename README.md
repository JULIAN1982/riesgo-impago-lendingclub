# Riesgo de impago (PD) · LendingClub

Proyecto académico de *Machine Learning* de Julián Alberto Suárez Sánchez. Estima la **probabilidad de impago (PD)** de préstamos de LendingClub a 36 meses y la usa en una aplicación web que evalúa solicitudes, aplica una política de crédito y explica el resultado.

> No otorga créditos reales. Usa solo datos ficticios en la aplicación.

## Qué incluye

| Carpeta | Contenido |
|---|---|
| `Reports/` | Tablas y gráficos del análisis |
| `App/backend/` | API en Python (FastAPI) y el modelo exportado (`modelo/`, solo lectura) |
| `App/frontend/` | Interfaz en React y TypeScript |
| `App/docs/` | Campos del formulario y diseño de las pantallas |
| `App/CLAUDE.md` | Especificación completa de la aplicación |

El análisis (datos, entrenamiento, calibración, política y exportación) está en el notebook [Scripts/Proyecto_Riesgo_Impago.ipynb](Scripts/Proyecto_Riesgo_Impago.ipynb). Se publica sin salidas, porque sus resultados muestran textos escritos por prestatarios; las gráficas principales están en la sección Resultados de este README.

La aplicación tiene cinco partes:

- **Evaluar:** PD, banda de riesgo, decisión y plan de pagos en PDF y Excel.
- **Historial:** búsqueda, filtros, indicadores y exportación a Excel.
- **Vista del analista:** qué movió la PD de cada solicitud (SHAP) y cierre de las revisiones.
- **ÁNGEL:** asistente con IA que le explica al cliente su solicitud. No revela cómo influye cada dato.
- **Acerca del modelo:** resultados y límites, para cualquier lector.

## Resultados

El modelo final es **XGBoost con calibración de Platt**. Se evaluó **una sola vez** con 162.236 préstamos de julio a diciembre de 2015, que no se usaron para entrenarlo ni para elegirlo.

| Medida | Prueba | Intervalo de confianza del 95 % |
|---|---|---|
| AUC | 0,7042 | 0,7007 – 0,7078 |
| Gini | 0,4085 | 0,4015 – 0,4156 |
| KS | 0,2953 | 0,2900 – 0,3027 |
| Brier | 0,1169 | 0,1157 – 0,1180 |
| ECE | 0,0050 | 0,0039 – 0,0069 |
| PD media | 14,35 % | 14,31 % – 14,39 % |
| Impago real | 14,71 % | 14,53 % – 14,88 % |

**Por banda de riesgo**

| Banda | PD media | Impago real |
|---|---|---|
| A | 4,5 % | 4,2 % |
| B | 8,9 % | 9,1 % |
| C | 13,4 % | 13,9 % |
| D | 19,2 % | 19,6 % |
| E | 29,2 % | 30,5 % |

**Política de crédito:** aprueba 72,5 % de los préstamos de la prueba, envía a revisión 16,3 % y rechaza 11,1 %. Frente a aprobar todo, mejora la ganancia 15,8 % si se rechazan todas las revisiones y 17,2 % si se aprueban todas, con un costo operativo de 6 % del monto.

**Solicitudes nuevas:** cuando no hay subgrado de LendingClub se usa un segundo modelo. Su AUC es 0,6849, medida en validación (enero a junio de 2015). No se compara directamente con la del modelo principal.

Se compararon ocho modelos en validación. Los cuatro mejores quedaron a menos de 0,001 de AUC y se eligió el más simple de ellos, XGBoost.

### Gráficas principales

**Comparación de modelos**

![Comparación de modelos](Reports/Seleccion%20Modelo/fig_auc_modelos.png)

AUC de los ocho modelos en validación: los cuatro mejores quedan casi empatados y se elige XGBoost, en dorado.

**Efecto de la calibración**

![Efecto de la calibración](Reports/Calibracion/fig_calibracion.png)

PD media frente a impago real por decil en validación: sin calibrar, XGBoost exagera el riesgo; después de calibrar, sus PD siguen casi exactamente la diagonal.

**Evaluación en prueba**

![Evaluación en prueba](Reports/Evaluacion%20Prueba/fig_evaluacion_prueba.png)

Calibración por deciles, impago por banda y desempeño mes a mes: en prueba, el impago real por banda va de 4,2 % (A) a 30,5 % (E).

**Importancia de las variables (SHAP)**

![Importancia de las variables (SHAP)](Reports/Interpretabilidad/fig_importancia_global.png)

El subgrado de LendingClub es la variable que más pesa en la PD, y el orden de importancia es casi el mismo en validación y en prueba.

**Política de crédito**

![Política de crédito](Reports/Politica/Fig%20pol%C3%ADtica%20cr%C3%A9dito.png)

Ganancia según el corte de PD, puntos de corte por grado, e impago y ganancia por banda; corresponde al periodo de validación (enero a junio de 2015), no al de prueba.

## Límites

- Solo sirve para préstamos individuales a 36 meses. Se construyó con préstamos de Estados Unidos, de 2007 a 2015.
- Aprendió de préstamos ya otorgados, no de solicitudes rechazadas.
- No está validado para Colombia ni para años recientes.
- En la banda E, el impago real superó a la PD.
- En solicitudes nuevas, el grado se deduce de la tasa de interés.

## Instalar la aplicación

La aplicación **no necesita los datos de Kaggle**: el modelo ya viene exportado.

**Requisitos (Windows):** Python 3.13.5, Node 24, SQL Server y ODBC Driver 17 for SQL Server.

```powershell
git clone https://github.com/JULIAN1982/riesgo-impago-lendingclub.git "Lending Club Loan Data"
cd "Lending Club Loan Data\App\backend"
```

### 1. Backend

Crea en SQL Server una base vacía llamada `PD_LendingClub`. Luego, desde `App\backend`:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m uvicorn app.main:app
```

Con otra base, por ejemplo PostgreSQL, solo cambia `DATABASE_URL` en el `.env`.

### 2. Interfaz

En otra terminal, desde `App\frontend`:

```powershell
npm ci
npm run dev
```

Abre <http://localhost:5173>.

### 3. Configuración (`App\backend\.env`)

| Variable | Para qué sirve |
|---|---|
| `MODO_DEMO` | Con `true` se entra eligiendo un rol, sin claves. Cualquiera ve todas las solicitudes: usa solo datos ficticios |
| `CLAVE_ASESOR`, `CLAVE_ANALISTA` | Claves de acceso con `MODO_DEMO=false`. Deben ser distintas, largas y al azar |
| `OPENROUTER_API_KEY` | Clave de [OpenRouter](https://openrouter.ai) para ÁNGEL. Sin ella, el chat avisa que no está disponible y lo demás funciona |

El archivo `.env` **nunca** se sube al repositorio. `.env.example` explica todas las variables.

### 4. Pruebas

```powershell
# En App\backend
.venv\Scripts\python -m pytest

# En App\frontend
npm test
```

No usan tu base de datos ni gastan en OpenRouter.

## Publicar en Render

`render.yaml` describe un solo servicio: `App/Dockerfile` compila la interfaz y el backend la entrega junto con la API. La base de datos es PostgreSQL, en [Neon](https://neon.com). En Render solo se escriben `DATABASE_URL` y `OPENROUTER_API_KEY`.

La versión publicada usa `LIMPIEZA_DIARIA=true`: cada día **borra** lo que agregaron los visitantes y deja 20 casos de ejemplo. No la enciendas en tu equipo.

## Datos

Los datos **no están en este repositorio**, por su tamaño (unos 3,5 GB) y porque incluyen textos escritos por los prestatarios. Se descargan de Kaggle, con una cuenta gratuita: [All Lending Club loan data](https://www.kaggle.com/datasets/wordsforthewise/lending-club), de Nathan George.

El análisis usó estos dos archivos, dentro de una carpeta `Datasets/` en la raíz del proyecto:

```
Datasets/
├── accepted_2007_to_2018Q4.csv
└── rejected_2007_to_2018Q4.csv
```

Tampoco se suben los demás modelos entrenados, los archivos con datos por préstamo ni los informes que traen textos de prestatarios.
