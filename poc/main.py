"""Punto de entrada de la PoC: simulador + detector, sin DVR y sin GPU.

Uso:
    python3 -m poc.main [--config poc/config.example.json]
                        [--fotogramas N] [--modo canales|mosaico]
                        [--salida eventos.jsonl]

Cada evento se imprime en stdout como una línea JSON y se añade al
archivo JSONL de salida. Al final imprime un resumen por canal y tipo.
La salida JSONL es el mismo contrato de evento que en producción
publicará el nodo por MQTT (ver docs/DISEÑO.md).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

# Permite ejecutar como script suelto (python3 poc/main.py) y como módulo.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poc.detector import ConfigDetector, DetectorCanal, dividir_mosaico
from poc.simulador import CamaraSintetica, construir_mosaico


def cargar_config(ruta: str | None) -> dict:
    if ruta and os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    return {}


def ejecutar(config: dict, modo: str, n_fotogramas: int, salida: str) -> Counter:
    cfg_det = ConfigDetector(**{
        k: v for k, v in config.get("detector", {}).items()
        if k in ConfigDetector.__dataclass_fields__
    })
    fps = float(config.get("fps_simulados", 5))

    canales_cfg = config.get("canales") or [
        {"id": c.nombre, "comportamiento": c.comportamiento}
        for c in __import__("poc.simulador", fromlist=["camaras_demo"]).camaras_demo()
    ]
    camaras = [CamaraSintetica(c["id"], c.get("comportamiento", "movimiento"))
               for c in canales_cfg]
    detectores = {c.nombre: DetectorCanal(c.nombre, cfg_det) for c in camaras}

    mosaico_cfg = config.get("mosaico", {"filas": 2, "columnas": 2})
    nombres_tesela = mosaico_cfg.get("nombres_tesela", [])

    conteo: Counter = Counter()
    with open(salida, "w", encoding="utf-8") as f_salida:
        def emitir(evento):
            linea = json.dumps(evento.a_dict(), ensure_ascii=False)
            print(linea)
            f_salida.write(linea + "\n")
            conteo[(evento.canal, evento.tipo)] += 1

        for i in range(n_fotogramas):
            t = i / fps
            if modo == "mosaico":
                frames = [c.fotograma(i) for c in camaras]
                mosaico = construir_mosaico(frames, mosaico_cfg["filas"],
                                            mosaico_cfg["columnas"])
                teselas = dividir_mosaico(mosaico, mosaico_cfg["filas"],
                                          mosaico_cfg["columnas"])
                for idx, (id_tesela, sub) in enumerate(teselas.items()):
                    nombre = (nombres_tesela[idx] if idx < len(nombres_tesela)
                              else id_tesela)
                    det = detectores.setdefault(nombre, DetectorCanal(nombre, cfg_det))
                    for ev in det.procesar(sub, i, t):
                        emitir(ev)
            else:  # canales
                for cam in camaras:
                    for ev in detectores[cam.nombre].procesar(cam.fotograma(i), i, t):
                        emitir(ev)

    print("\n=== RESUMEN ===")
    if not conteo:
        print("sin eventos")
    for (canal, tipo), n in sorted(conteo.items()):
        print(f"{canal}: {tipo} = {n}")
    print(f"total eventos = {sum(conteo.values())}")
    print(f"eventos escritos en {salida}")
    return conteo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PoC DVR Brain Bypass (sin DVR)")
    aqui = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--config", default=os.path.join(aqui, "config.example.json"))
    ap.add_argument("--fotogramas", type=int, default=None)
    ap.add_argument("--modo", choices=["canales", "mosaico"], default=None)
    ap.add_argument("--salida", default=None)
    args = ap.parse_args(argv)

    config = cargar_config(args.config)
    modo = args.modo or config.get("modo", "canales")
    n = args.fotogramas or int(config.get("fotogramas", 40))
    salida = args.salida or config.get("salida_jsonl", "eventos.jsonl")
    ejecutar(config, modo, n, salida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
