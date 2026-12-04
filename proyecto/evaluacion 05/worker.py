import json
import os
import time
from functools import partial

import grpc
import pika

import mensajeria
import servicio_pb2 as pb
import servicio_pb2_grpc as pb_grpc
import tareas


GRPC_TIMEOUT = float(os.getenv("GRPC_TIMEOUT", "1.5"))
TRABAJO_SEG = float(os.getenv("TRABAJO_SEG", "0"))


def resolver(tarea, geolocalizacion):
    if TRABAJO_SEG > 0:
        time.sleep(TRABAJO_SEG)
    try:
        flota = geolocalizacion.ListarVehiculos(pb.ListarVehiculosSolicitud(), timeout=GRPC_TIMEOUT)
    except grpc.RpcError as error:
        return "fallida", {"error": "CONSULTA_GRPC_FALLIDA", "codigo": error.code().name}
    if not flota.vehiculos:
        return "fallida", {"error": "SIN_VEHICULOS"}
    vehiculo = min(
        flota.vehiculos,
        key=lambda actual: (
            (actual.lat - tarea["lat"]) ** 2 + (actual.lon - tarea["lon"]) ** 2,
            actual.vehiculo,
        ),
    )
    return "completada", {"vehiculo": vehiculo.vehiculo, "lat": vehiculo.lat, "lon": vehiculo.lon}


def recibir(geolocalizacion, canal, metodo, propiedades, cuerpo):
    try:
        mensaje = json.loads(cuerpo)
        id_tarea = mensaje.get("id") if isinstance(mensaje, dict) else None
    except (ValueError, UnicodeError):
        id_tarea = None
    tarea = tareas.consultar(id_tarea) if isinstance(id_tarea, str) else None
    if tarea is None:
        print("Tarea inválida o desconocida", flush=True)
        canal.basic_nack(delivery_tag=metodo.delivery_tag, requeue=False)
        return
    marca = " REENTREGADO" if metodo.redelivered else ""
    print(f"recibido id={id_tarea}{marca}", flush=True)
    if tarea["estado"] not in tareas.ESTADOS_FINALES:
        print(f"procesando id={id_tarea}", flush=True)
        estado, resultado = resolver(tarea, geolocalizacion)
        tareas.terminar(id_tarea, estado, resultado)
    canal.basic_ack(delivery_tag=metodo.delivery_tag)
    print(f"terminado id={id_tarea} ACK", flush=True)


def main():
    tareas.iniciar()
    with grpc.insecure_channel(os.getenv("GRPC_DESTINO", "grpc:50051")) as canal_grpc:
        geolocalizacion = pb_grpc.GeolocalizacionStub(canal_grpc)
        while True:
            try:
                with mensajeria.conectar() as conexion:
                    canal = conexion.channel()
                    mensajeria.declarar_cola(canal)
                    canal.basic_qos(prefetch_count=1)
                    canal.basic_consume(
                        queue=mensajeria.COLA,
                        on_message_callback=partial(recibir, geolocalizacion),
                        auto_ack=False,
                    )
                    print(f"Esperando tareas con ACK manual, trabajo={TRABAJO_SEG:g}s", flush=True)
                    canal.start_consuming()
            except pika.exceptions.AMQPConnectionError as error:
                print(f"RabbitMQ no disponible: {type(error).__name__}", flush=True)
                time.sleep(1)


if __name__ == "__main__":
    main()
