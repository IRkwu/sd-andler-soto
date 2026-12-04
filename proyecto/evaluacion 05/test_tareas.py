import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import tareas


class AlmacenDeTareasTest(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta = patch.object(tareas, "RUTA", Path(carpeta.name) / "tareas.sqlite3")
        ruta.start()
        self.addCleanup(ruta.stop)
        tareas.iniciar()

    def test_confirmacion_tardia_no_sobrescribe_resultado(self):
        tareas.registrar("pedido", -41.47, -72.94)
        tareas.terminar("pedido", "completada", {"vehiculo": "moto1"})
        tareas.confirmar_publicacion("pedido")
        guardada = tareas.consultar("pedido")
        self.assertEqual(guardada["estado"], "completada")
        self.assertEqual(guardada["resultado"], {"vehiculo": "moto1"})

    def test_reentrega_no_sobrescribe_resultado_guardado(self):
        tareas.registrar("pedido", -41.47, -72.94)
        tareas.confirmar_publicacion("pedido")
        tareas.terminar("pedido", "completada", {"vehiculo": "moto1"})
        tareas.terminar("pedido", "fallida", {"error": "CONSULTA_GRPC_FALLIDA"})
        guardada = tareas.consultar("pedido")
        self.assertEqual(guardada["estado"], "completada")
        self.assertEqual(guardada["resultado"], {"vehiculo": "moto1"})

    def test_dos_replicas_no_cambian_las_coordenadas_del_mismo_id(self):
        def registrar(lat):
            return tareas.registrar("pedido", lat, -72.94)

        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            primera, segunda = ejecutor.map(registrar, [-41.47, -41.46])
        self.assertEqual(primera, segunda)
        self.assertEqual(primera, tareas.consultar("pedido"))


if __name__ == "__main__":
    unittest.main()
