"""Pruebas del detector con fotogramas sintéticos.

Son pruebas de lógica: no necesitan DVR, GPU ni video real.
Compatibles con pytest y con unittest (python3 -m unittest discover).
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poc.detector import ConfigDetector, DetectorCanal, dividir_mosaico
from poc.simulador import CamaraSintetica, construir_mosaico


def correr(camara: CamaraSintetica, n: int = 40, cfg: ConfigDetector | None = None):
    det = DetectorCanal(camara.nombre, cfg or ConfigDetector())
    eventos = []
    for i in range(n):
        eventos.extend(det.procesar(camara.fotograma(i), i, i / 5.0))
    return eventos


class TestDetector(unittest.TestCase):

    def test_movimiento_detectado_en_el_canal_correcto(self):
        eventos = correr(CamaraSintetica("cam-mov", "movimiento"))
        tipos = [e.tipo for e in eventos]
        self.assertIn("movimiento", tipos)
        self.assertTrue(all(e.canal == "cam-mov" for e in eventos))
        self.assertNotIn("camara_congelada", tipos)

    def test_camara_quieta_sin_eventos(self):
        eventos = correr(CamaraSintetica("cam-quieta", "quieta"))
        self.assertEqual(eventos, [])

    def test_camara_congelada_detectada(self):
        eventos = correr(CamaraSintetica("cam-cong", "congelada"))
        congeladas = [e for e in eventos if e.tipo == "camara_congelada"]
        self.assertEqual(len(congeladas), 1)
        self.assertEqual(congeladas[0].canal, "cam-cong")
        self.assertNotIn("movimiento", [e.tipo for e in eventos])

    def test_camara_negra_detectada(self):
        eventos = correr(CamaraSintetica("cam-negra", "negra"))
        self.assertIn("camara_negra", [e.tipo for e in eventos])
        self.assertNotIn("movimiento", [e.tipo for e in eventos])

    def test_recuperacion_tras_congelada(self):
        eventos = correr(CamaraSintetica("cam-rec", "recuperable",
                                         fotogramas_congelada=15))
        tipos = [e.tipo for e in eventos]
        self.assertIn("camara_congelada", tipos)
        self.assertIn("camara_recuperada", tipos)
        self.assertLess(tipos.index("camara_congelada"),
                        tipos.index("camara_recuperada"))

    def test_mosaico_movimiento_solo_en_tesela_correcta(self):
        cams = [
            CamaraSintetica("t-quieta", "quieta"),
            CamaraSintetica("t-mov", "movimiento"),
            CamaraSintetica("t-quieta2", "quieta"),
            CamaraSintetica("t-cong", "congelada"),
        ]
        dets = {}
        eventos_por_tesela = {}
        for i in range(30):
            mosaico = construir_mosaico([c.fotograma(i) for c in cams], 2, 2)
            for id_tesela, sub in dividir_mosaico(mosaico, 2, 2).items():
                det = dets.setdefault(id_tesela, DetectorCanal(id_tesela))
                for ev in det.procesar(sub, i, i / 5.0):
                    eventos_por_tesela.setdefault(id_tesela, []).append(ev.tipo)
        # La tesela 0-1 (segunda cámara) es la que se mueve.
        self.assertIn("movimiento", eventos_por_tesela.get("tesela-0-1", []))
        # Las teselas quietas no dan eventos; la congelada da su evento de salud.
        self.assertEqual(eventos_por_tesela.get("tesela-0-0", []), [])
        self.assertEqual(eventos_por_tesela.get("tesela-1-0", []), [])
        self.assertIn("camara_congelada", eventos_por_tesela.get("tesela-1-1", []))
        self.assertNotIn("movimiento", eventos_por_tesela.get("tesela-1-1", []))

    def test_sin_falsos_positivos_entre_canales(self):
        # Dos detectores en paralelo: el movimiento de uno no contamina al otro.
        mov = CamaraSintetica("a-mov", "movimiento")
        quieta = CamaraSintetica("b-quieta", "quieta")
        ev_mov = correr(mov)
        ev_quieta = correr(quieta)
        self.assertTrue(any(e.tipo == "movimiento" for e in ev_mov))
        self.assertEqual(ev_quieta, [])


if __name__ == "__main__":
    unittest.main()
