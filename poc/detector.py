"""Detector de movimiento y de salud de cámara por canal/tesela.

Lógica pura sobre fotogramas en escala de grises. No decodifica video,
no usa GPU y no depende de OpenCV: trabaja con arrays de numpy si está
disponible y, si no, con listas anidadas de Python (degradación elegante).

Un fotograma es:
  - un array numpy 2D (alto, ancho) de uint8, o
  - una lista de listas de enteros 0-255.

Eventos que emite:
  - movimiento        : variación significativa entre fotogramas.
  - camara_congelada  : fotogramas idénticos durante N fotogramas seguidos
                        (cámara muerta, señal congelada o lente tapada con
                        imagen uniforme).
  - camara_negra      : fotograma casi negro sostenido (sin señal / tapada).
  - camara_recuperada : la cámara vuelve a variar tras un evento de salud.
"""

from __future__ import annotations

from dataclasses import dataclass, field

try:
    import numpy as _np
except ImportError:  # pragma: no cover - solo sin numpy instalado
    _np = None


@dataclass
class Evento:
    tipo: str            # movimiento | camara_congelada | camara_negra | camara_recuperada
    canal: str
    fotograma: int
    marca_tiempo: float
    metrica: dict = field(default_factory=dict)

    def a_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "canal": self.canal,
            "fotograma": self.fotograma,
            "marca_tiempo": round(self.marca_tiempo, 3),
            "metrica": self.metrica,
        }


@dataclass
class ConfigDetector:
    umbral_pixel: int = 25          # diferencia por píxel para contar como "cambiado"
    fraccion_movimiento: float = 0.02   # fracción de píxeles cambiados => movimiento
    enfriamiento_fotogramas: int = 5    # fotogramas mínimos entre eventos de movimiento
    fotogramas_congelada: int = 10      # fotogramas idénticos seguidos => congelada
    fotogramas_negra: int = 5           # fotogramas negros seguidos => negra
    media_negra: float = 8.0            # media del fotograma bajo la cual es "negro"
    zona: tuple | None = None           # (x0, y0, x1, y1) en píxeles; None = todo el fotograma


def _diferencia(prev, actual, zona=None):
    """Devuelve (fraccion_cambiada, diferencia_maxima, media_actual)."""
    if _np is not None:
        a = _np.asarray(actual)
        b = _np.asarray(prev)
        if zona is not None:
            x0, y0, x1, y1 = zona
            a = a[y0:y1, x0:x1]
            b = b[y0:y1, x0:x1]
        diff = _np.abs(a.astype(int) - b.astype(int))
        return diff, float(a.mean())
    # Respaldo sin numpy: listas anidadas
    alto = len(actual)
    ancho = len(actual[0]) if alto else 0
    x0, y0, x1, y1 = zona if zona is not None else (0, 0, ancho, alto)
    diff = []
    suma = 0
    for y in range(y0, min(y1, alto)):
        fila = []
        for x in range(x0, min(x1, ancho)):
            d = abs(int(actual[y][x]) - int(prev[y][x]))
            fila.append(d)
            suma += int(actual[y][x])
        diff.append(fila)
    total = max(1, (min(y1, alto) - y0) * (min(x1, ancho) - x0))
    return diff, suma / total


def _fraccion_y_maximo(diff, umbral_pixel):
    if _np is not None and hasattr(diff, "shape"):
        cambiados = int((_np.asarray(diff) > umbral_pixel).sum())
        total = int(_np.asarray(diff).size) or 1
        return cambiados / total, int(_np.asarray(diff).max()) if total else 0
    total = 0
    cambiados = 0
    maximo = 0
    for fila in diff:
        for d in fila:
            total += 1
            if d > umbral_pixel:
                cambiados += 1
            if d > maximo:
                maximo = d
    return (cambiados / total if total else 0.0), maximo


def _media(frame, zona=None):
    if _np is not None:
        a = _np.asarray(frame)
        if zona is not None:
            x0, y0, x1, y1 = zona
            a = a[y0:y1, x0:x1]
        return float(a.mean())
    alto = len(frame)
    ancho = len(frame[0]) if alto else 0
    x0, y0, x1, y1 = zona if zona is not None else (0, 0, ancho, alto)
    suma = 0
    n = 0
    for y in range(y0, min(y1, alto)):
        for x in range(x0, min(x1, ancho)):
            suma += int(frame[y][x])
            n += 1
    return suma / n if n else 0.0


class DetectorCanal:
    """Detector con estado para un canal (o una tesela del mosaico)."""

    def __init__(self, canal: str, config: ConfigDetector | None = None):
        self.canal = canal
        self.cfg = config or ConfigDetector()
        self._prev = None
        self._sin_cambio = 0
        self._negros = 0
        self._ultimo_movimiento = -10**9
        self._salud_activa = False   # ya se emitió congelada/negra y no se ha recuperado

    def procesar(self, frame, fotograma: int, marca_tiempo: float = 0.0) -> list[Evento]:
        eventos: list[Evento] = []
        cfg = self.cfg

        # --- Cámara negra (no necesita fotograma previo) ---
        media = _media(frame, cfg.zona)
        if media <= cfg.media_negra:
            self._negros += 1
            if self._negros == cfg.fotogramas_negra and not self._salud_activa:
                eventos.append(Evento("camara_negra", self.canal, fotograma,
                                      marca_tiempo, {"media": round(media, 2)}))
                self._salud_activa = True
        else:
            self._negros = 0

        if self._prev is None:
            self._prev = frame
            return eventos

        diff, _ = _diferencia(self._prev, frame, cfg.zona)
        fraccion, maximo = _fraccion_y_maximo(diff, cfg.umbral_pixel)

        # --- Salud: congelada / recuperada ---
        if maximo == 0:
            self._sin_cambio += 1
            if self._sin_cambio == cfg.fotogramas_congelada and not self._salud_activa:
                eventos.append(Evento("camara_congelada", self.canal, fotograma,
                                      marca_tiempo,
                                      {"fotogramas_sin_cambio": self._sin_cambio}))
                self._salud_activa = True
        else:
            if self._salud_activa and fraccion > 0:
                eventos.append(Evento("camara_recuperada", self.canal, fotograma,
                                      marca_tiempo, {}))
                self._salud_activa = False
            self._sin_cambio = 0

        # --- Movimiento ---
        if (fraccion >= cfg.fraccion_movimiento
                and fotograma - self._ultimo_movimiento >= cfg.enfriamiento_fotogramas):
            eventos.append(Evento("movimiento", self.canal, fotograma, marca_tiempo,
                                  {"fraccion_cambiada": round(fraccion, 4),
                                   "diferencia_maxima": maximo}))
            self._ultimo_movimiento = fotograma

        self._prev = frame
        return eventos


def dividir_mosaico(frame, filas: int, columnas: int, prefijo: str = "tesela"):
    """Recorta un fotograma-mosaico en teselas. Devuelve {id_tesela: subfotograma}."""
    if _np is not None:
        a = _np.asarray(frame)
        alto, ancho = a.shape
        th, tw = alto // filas, ancho // columnas
        teselas = {}
        for f in range(filas):
            for c in range(columnas):
                teselas[f"{prefijo}-{f}-{c}"] = a[f * th:(f + 1) * th, c * tw:(c + 1) * tw]
        return teselas
    alto = len(frame)
    ancho = len(frame[0]) if alto else 0
    th, tw = alto // filas, ancho // columnas
    teselas = {}
    for f in range(filas):
        for c in range(columnas):
            teselas[f"{prefijo}-{f}-{c}"] = [
                fila[c * tw:(c + 1) * tw] for fila in frame[f * th:(f + 1) * th]
            ]
    return teselas
