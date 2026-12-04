import os
import sqlite3
from contextlib import asynccontextmanager
from uuid import uuid4

import grpc
import pika
from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

import mensajeria
import servicio_pb2 as pb
import servicio_pb2_grpc as pb_grpc
import tareas


REPLICA = os.getenv("REPLICA", "api")
GRPC_TIMEOUT = float(os.getenv("GRPC_TIMEOUT", "1.5"))


@asynccontextmanager
async def vida(app):
    tareas.iniciar()
    with grpc.insecure_channel(os.getenv("GRPC_DESTINO", "grpc:50051")) as canal:
        app.state.geolocalizacion = pb_grpc.GeolocalizacionStub(canal)
        yield


app = FastAPI(title="Geolocalización y despacho · Evaluación 5", lifespan=vida)


class SolicitudCercano(BaseModel):
    id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)


@app.get("/salud")
def salud():
    return {"estado": "ok", "replica": REPLICA}


@app.get("/vehiculos/{vehiculo}/posicion")
def posicion(vehiculo: str, request: Request):
    try:
        resultado = request.app.state.geolocalizacion.Donde(
            pb.DondeSolicitud(vehiculo=vehiculo), timeout=GRPC_TIMEOUT
        )
    except grpc.RpcError as error:
        estado, codigo = {
            grpc.StatusCode.FAILED_PRECONDITION: (404, "VEHICULO_NO_EXISTE"),
            grpc.StatusCode.INVALID_ARGUMENT: (400, "VEHICULO_INVALIDO"),
            grpc.StatusCode.UNAVAILABLE: (503, "GRPC_NO_DISPONIBLE"),
            grpc.StatusCode.DEADLINE_EXCEEDED: (504, "GRPC_TIMEOUT"),
        }.get(error.code(), (502, "ERROR_GRPC"))
        raise HTTPException(estado, {"error": codigo, "replica": REPLICA}) from error
    return {
        "vehiculo": resultado.vehiculo,
        "lat": resultado.lat,
        "lon": resultado.lon,
        "replica": REPLICA,
    }


@app.post("/tareas/vehiculo-cercano", status_code=202)
def crear_tarea(solicitud: SolicitudCercano, response: Response):
    id_tarea = solicitud.id or uuid4().hex
    url = f"/tareas/{id_tarea}"
    try:
        tarea = tareas.registrar(id_tarea, solicitud.lat, solicitud.lon)
        if (tarea["lat"], tarea["lon"]) != (solicitud.lat, solicitud.lon):
            raise HTTPException(409, {"error": "ID_YA_USADO", "id": id_tarea})
        if tarea["estado"] == "publicando":
            mensajeria.publicar(id_tarea)
            tareas.confirmar_publicacion(id_tarea)
            tarea = tareas.consultar(id_tarea)
    except (pika.exceptions.AMQPError, OSError) as error:
        raise HTTPException(503, {"error": "PUBLICACION_NO_CONFIRMADA", "id": id_tarea}) from error
    except sqlite3.OperationalError as error:
        raise HTTPException(503, {"error": "ESTADO_NO_DISPONIBLE", "id": id_tarea}) from error
    response.headers["Location"] = url
    return {"id": id_tarea, "estado": tarea["estado"], "url": url, "replica": REPLICA}


@app.get("/tareas/{id_tarea}")
def consultar_tarea(id_tarea: str):
    try:
        tarea = tareas.consultar(id_tarea)
    except sqlite3.OperationalError as error:
        raise HTTPException(503, {"error": "ESTADO_NO_DISPONIBLE", "id": id_tarea}) from error
    if tarea is None:
        raise HTTPException(404, {"error": "TAREA_NO_EXISTE", "id": id_tarea})
    return {
        "id": id_tarea,
        "estado": tarea["estado"],
        "resultado": tarea["resultado"],
        "replica": REPLICA,
    }
