import json
import os

import pika


COLA = "vehiculo_cercano"


def conectar():
    credenciales = pika.PlainCredentials(
        os.getenv("RABBIT_USER", "evaluacion05"),
        os.getenv("RABBIT_PASSWORD", "evaluacion05-local"),
    )
    parametros = pika.ConnectionParameters(
        host=os.getenv("RABBIT_HOST", "rabbitmq"),
        credentials=credenciales,
        socket_timeout=1.5,
        stack_timeout=3,
        blocked_connection_timeout=3,
        heartbeat=30,
    )
    return pika.BlockingConnection(parametros)


def declarar_cola(canal):
    canal.queue_declare(queue=COLA, durable=True)


def publicar(id_tarea):
    with conectar() as conexion:
        canal = conexion.channel()
        declarar_cola(canal)
        canal.confirm_delivery()
        canal.basic_publish(
            exchange="",
            routing_key=COLA,
            body=json.dumps({"id": id_tarea}).encode("utf-8"),
            mandatory=True,
            properties=pika.BasicProperties(
                content_type="application/json", delivery_mode=2, message_id=id_tarea
            ),
        )
