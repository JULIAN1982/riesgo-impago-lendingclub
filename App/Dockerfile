# Un solo servicio para Render: compila la interfaz y la entrega el backend.
FROM node:24.22.3-slim AS interfaz
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.13.5-slim
# Un hilo y pocas reservas de memoria: el plan gratuito tiene 0,1 CPU y 512 MB
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MALLOC_ARENA_MAX=2
WORKDIR /app/backend
COPY backend/requirements.txt ./
# xgboost trae en Linux una librería para tarjetas gráficas (cientos de MB) que aquí no se usa
RUN pip install --no-cache-dir -r requirements.txt && pip uninstall -y nvidia-nccl-cu12
COPY docs/ /app/docs/
COPY backend/ ./
COPY --from=interfaz /app/frontend/dist /app/frontend/dist
RUN useradd --no-create-home app
USER app
# Actualiza las tablas y arranca. Render indica el puerto en PORT
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
