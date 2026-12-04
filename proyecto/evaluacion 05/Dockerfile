FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY proyecto/evaluacion05/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY semana11/dominio.py semana11/servidor_grpc.py semana11/servicio_pb2.py semana11/servicio_pb2_grpc.py ./
COPY proyecto/evaluacion05/api.py proyecto/evaluacion05/mensajeria.py proyecto/evaluacion05/tareas.py proyecto/evaluacion05/worker.py ./
