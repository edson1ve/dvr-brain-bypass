"""Simulador de cámaras sintéticas para probar la PoC SIN DVR.

Genera fotogramas en escala de grises de cámaras con comportamientos
controlados:
  - "movimiento": un rectángulo brillante se desplaza por la escena.
  - "quieta"    : escena estática con ruido mínimo bajo el umbral
                  (una cámara sana sin actividad: no debe dar eventos).
  - "congelada" : devuelve siempre exactamente el mismo fotograma
                  (simula cámara muerta / señal congelada).
  - "negra"     : fotograma negro sostenido (sin señal / lente tapada).
  - "recuperable": congelada durante unos fotogramas y luego con movimiento
                  (para probar el evento de recuperación).

También puede combinar varias cámaras en un único fotograma-mosaico,
que es lo que entrega la salida HDMI de un DVR (vía C del diseño).
"""

from __future__ import annotations

try:
    import numpy as _np
except ImportError:  # pragma: no cover
    _np = None


class CamaraSintetica:
    def __init__(self, nombre: str, comportamiento: str = "movimiento",
                 ancho: int = 64, alto: int = 48, fondo: int = 60,
                 fotogramas_congelada: int = 15):
        self.nombre = nombre
        self.comportamiento = comportamiento
        self.ancho = ancho
        self.alto = alto
        self.fondo = fondo
        self.fotogramas_congelada = fotogramas_congelada
        self._fotograma_base = self._escena(objeto_x=4)

    def _escena(self, objeto_x: int):
        """Escena base con un 'objeto' (rectángulo brillante) en objeto_x."""
        if _np is not None:
            img = _np.full((self.alto, self.ancho), self.fondo, dtype=_np.uint8)
            x0 = max(0, min(objeto_x, self.ancho - 10))
            img[16:28, x0:x0 + 10] = 220
            return img
        img = [[self.fondo] * self.ancho for _ in range(self.alto)]
        x0 = max(0, min(objeto_x, self.ancho - 10))
        for y in range(16, 28):
            for x in range(x0, x0 + 10):
                img[y][x] = 220
        return img

    def _x_objeto(self, pasos: int) -> int:
        """Posición del objeto: avanza 4 px por paso y reaparece al salir."""
        return (4 + 4 * pasos) % max(1, self.ancho - 10)

    def fotograma(self, indice: int):
        """Fotograma número `indice` según el comportamiento configurado."""
        comp = self.comportamiento
        if comp == "negra":
            if _np is not None:
                return _np.zeros((self.alto, self.ancho), dtype=_np.uint8)
            return [[0] * self.ancho for _ in range(self.alto)]
        if comp == "congelada":
            return self._copia(self._fotograma_base)
        if comp == "quieta":
            # Ruido determinista de ±2: por debajo del umbral de píxel (25).
            return self._con_ruido(self._fotograma_base, indice)
        if comp == "recuperable":
            if indice < self.fotogramas_congelada:
                return self._copia(self._fotograma_base)
            return self._escena(objeto_x=self._x_objeto(indice - self.fotogramas_congelada))
        # movimiento (por defecto): el objeto avanza 4 px por fotograma
        return self._escena(objeto_x=self._x_objeto(indice))

    def _copia(self, img):
        if _np is not None:
            return _np.array(img, copy=True)
        return [list(fila) for fila in img]

    def _con_ruido(self, img, indice: int):
        if _np is not None:
            base = _np.array(img, dtype=int)
            ruido = ((indice * 7) % 3) - 1  # -1, 0 o +1, determinista
            return _np.clip(base + ruido, 0, 255).astype(_np.uint8)
        return [[max(0, min(255, v + ((indice * 7) % 3) - 1)) for v in fila]
                for fila in img]


def construir_mosaico(fotogramas: list, filas: int, columnas: int):
    """Combina fotogramas en una parrilla filas x columnas (salida HDMI simulada)."""
    if len(fotogramas) > filas * columnas:
        raise ValueError("hay más cámaras que teselas en el mosaico")
    if _np is not None:
        alto = fotogramas[0].shape[0]
        ancho = fotogramas[0].shape[1]
        mosaico = _np.zeros((alto * filas, ancho * columnas), dtype=_np.uint8)
        for i, fr in enumerate(fotogramas):
            f, c = divmod(i, columnas)
            mosaico[f * alto:(f + 1) * alto, c * ancho:(c + 1) * ancho] = fr
        return mosaico
    alto = len(fotogramas[0])
    ancho = len(fotogramas[0][0])
    mosaico = [[0] * (ancho * columnas) for _ in range(alto * filas)]
    for i, fr in enumerate(fotogramas):
        f, c = divmod(i, columnas)
        for y in range(alto):
            for x in range(ancho):
                mosaico[f * alto + y][c * ancho + x] = fr[y][x]
    return mosaico


def camaras_demo() -> list[CamaraSintetica]:
    """Juego de cámaras de la demostración por defecto."""
    return [
        CamaraSintetica("cam-01-movimiento", "movimiento"),
        CamaraSintetica("cam-02-quieta", "quieta"),
        CamaraSintetica("cam-03-congelada", "congelada"),
        CamaraSintetica("cam-04-negra", "negra"),
    ]
