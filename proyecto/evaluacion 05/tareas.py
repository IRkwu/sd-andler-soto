import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


RUTA = Path(os.getenv("TAREAS_DB", "/datos/tareas.sqlite3"))
ESTADOS_FINALES = {"completada", "fallida"}


@contextmanager
def conectar():
    with closing(sqlite3.connect(RUTA, timeout=3)) as conexion, conexion:
        conexion.row_factory = sqlite3.Row
        yield conexion


def iniciar():
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    with conectar() as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS tareas (
                id TEXT PRIMARY KEY,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                estado TEXT NOT NULL CHECK (estado IN (
                    'publicando', 'pendiente', 'completada', 'fallida'
                )),
                resultado TEXT
            )
        """)


def registrar(id_tarea, lat, lon):
    with conectar() as conexion:
        conexion.execute(
            """INSERT INTO tareas (id, lat, lon, estado) VALUES (?, ?, ?, 'publicando')
               ON CONFLICT(id) DO NOTHING""",
            (id_tarea, lat, lon),
        )
        fila = conexion.execute("SELECT * FROM tareas WHERE id = ?", (id_tarea,)).fetchone()
    return _leer(fila)


def consultar(id_tarea):
    with conectar() as conexion:
        fila = conexion.execute("SELECT * FROM tareas WHERE id = ?", (id_tarea,)).fetchone()
    return _leer(fila) if fila else None


def confirmar_publicacion(id_tarea):
    with conectar() as conexion:
        conexion.execute(
            "UPDATE tareas SET estado = 'pendiente' WHERE id = ? AND estado = 'publicando'",
            (id_tarea,),
        )


def terminar(id_tarea, estado, resultado):
    with conectar() as conexion:
        conexion.execute(
            """UPDATE tareas SET estado = ?, resultado = ?
               WHERE id = ? AND estado IN ('publicando', 'pendiente')""",
            (estado, json.dumps(resultado, ensure_ascii=False), id_tarea),
        )


def _leer(fila):
    tarea = dict(fila)
    if tarea["resultado"] is not None:
        tarea["resultado"] = json.loads(tarea["resultado"])
    return tarea
