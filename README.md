# DVR Brain Bypass — un cerebro en bypass para DVR analógicos

## English summary

**DVR Brain Bypass** adds smart functions to old analog CCTV DVRs **without
replacing them, without rewiring, and without modifying the DVR**. A separate
GPU node taps the video in parallel — via the DVR's per-channel RTSP streams
(route A), a amplified BNC split feeding an analog-to-IP encoder (route B),
or an HDMI capture of the DVR's mosaic output, split into tiles (route C) —
runs cheap per-channel frame-difference motion detection, applies AI
classification only to motion events, and turns every camera into a *virtual
sensor*: motion/person events, smart clip recording, MQTT alerts, and camera
health monitoring (frozen / black / covered frame). Everything runs locally,
no cloud. The original DVR keeps recording untouched and is the permanent
fallback. This repository is a **proof of concept under active design**: it
includes a simulator so anyone can run the detection logic **without owning a
DVR**. We are looking for real DVR/XVR units and encoders to test against,
and for funding/equipment support to build the GPU node prototype. See
`docs/BUSCAMOS.md` (in Spanish).

---

## 🚀 Pruébalo y colabora — invitación abierta

Este es un **desarrollo público y abierto, para conocimiento general**.
Cualquiera puede:

- **Probarlo hoy mismo, sin tener un DVR**: el simulador incluido ejecuta
  la lógica completa de detección en cualquier computadora con Python
  (ver «Cómo probarlo SIN DVR», más abajo).
- **Probarlo con un DVR real** y contarnos el resultado: cada modelo
  probado hace crecer la lista pública de equipos compatibles.
- **Colaborar con código, documentación, mediciones o equipos**: lee
  [`CONTRIBUTING.md`](CONTRIBUTING.md) y [`docs/BUSCAMOS.md`](docs/BUSCAMOS.md).

Si tienes un comercio con un DVR analógico viejo, instalas CCTV, o
simplemente te interesa el tema: **este proyecto te invita a participar.**

---

## El problema

Miles de comercios, depósitos y edificios funcionan con sistemas de cámaras
analógicas: 8, 16 o 32 cámaras por cable coaxial (BNC) conectadas a un DVR
viejo. El cableado suele estar sano y las cámaras funcionan, pero el DVR es
«ciego»: graba todo, no detecta nada útil, no avisa de nada y nadie se entera
de que una cámara murió hasta el día en que se necesita la grabación.

Reemplazar todo por cámaras IP implica recablear, cambiar cámaras y tirar un
sistema que funciona. La mayoría de los negocios no lo hace: convive con un
sistema mudo.

## La idea: adopción sin recablear

Añadir, **en paralelo y sin tocar el DVR**, un nodo de análisis («el cerebro»)
que toma la misma señal de video por una vía de bypass, la analiza con GPU y
convierte cada cámara existente en un **sensor virtual**:

- **Evento de movimiento** por cámara, con zonas y máscaras configurables.
- **Clasificación por IA solo sobre los eventos** (persona / vehículo):
  el movimiento propone, la IA dispone. Así un nodo modesto cubre 32 cámaras.
- **Grabación inteligente de clips** (segundos antes y después del evento)
  en un disco propio, buscable por eventos en vez de rebobinar horas.
- **Alertas** por MQTT hacia el agente local del sitio (y de ahí al teléfono
  del dueño), todo en red local, sin nube.
- **Vigilancia de salud de cámara**: fotograma congelado, negro o tapado se
  detecta el mismo día, no el día del incidente.

El DVR original **no se altera, no se reconfigura y sigue grabando**: es la
reversa permanente. Si el cerebro se apaga, el sistema de siempre queda
intacto.

## Las tres vías de bypass

| Vía | Cómo se toma el video | Cuándo aplica | Coste de captación |
|-----|----------------------|---------------|--------------------|
| **A — RTSP del propio DVR** | Muchos XVR (Hikvision, Dahua, Uniview…) ya entregan un flujo RTSP por canal por su puerto de red. El nodo toma el subflujo de cada canal. | Es la primera a comprobar: si el DVR da RTSP por canal, no hay que dividir ninguna señal. | Cero hardware |
| **B — División BNC + codificador** | Cada coaxial se divide con un **distribuidor amplificado 1×2** (nunca una «T» pasiva: degrada la señal y rompe la terminación de 75 Ω) y la segunda rama entra a un codificador analógico→IP (p. ej. Axis M7104/M7116, Hanwha SPE) o a un **segundo XVR usado solo como codificador**, que entrega los RTSP. | DVR sin RTSP, bloqueado o sin red útil. | Medio: codificador por cada 4/16 canales |
| **C — Captura HDMI del mosaico** | Se captura la salida HDMI/VGA del DVR, que muestra la parrilla de cámaras; el software recorta la parrilla en teselas y analiza cada tesela como una cámara. | Demostraciones, sitios donde no se puede tocar ni un cable, prueba de concepto rápida. | Bajo: una capturadora USB |

## Qué NO promete este proyecto

Sin humo:

- **No identifica personas ni placas** con cámaras analógicas típicas
  (720p o menos, a distancia). Detecta movimiento y clasifica
  persona/vehículo a distancia corta/media; nada más.
- **La vía C solo sirve para movimiento.** Con una parrilla de 32 en 1080p,
  cada tesela queda en ~320×180. Si el DVR pagina las vistas, lo que no está
  en pantalla no existe para el análisis.
- **No sustituye al DVR ni a un NVR certificado** para fines legales o de
  seguros. Es una capa de inteligencia añadida.
- **Los números de rendimiento están por medir** (ver métricas de aceptación
  en `docs/DISENO.md`): nadie debería vender 32 canales con IA continua; el
  diseño es movimiento barato primero, IA solo sobre eventos.

## Arquitectura (resumen)

```
Cámaras analógicas ──coaxial──► DVR original (intacto, sigue grabando)
        │
        └─ bypass: A) RTSP por canal · B) split BNC + codificador · C) HDMI mosaico
                                   │
                                   ▼
                    Nodo GPU local (Docker)
                    NVDEC decodifica subflujos
                    → movimiento por canal/tesela (barato)
                    → IA solo sobre eventos
                    → clips + eventos JSON
                                   │
                                   ▼
                    MQTT (red local) → agente local del sitio
                    → alertas, panel, registro consultable
```

Diseño completo: [`docs/DISENO.md`](docs/DISENO.md).

## Estado: prueba de concepto

Este repositorio contiene hoy:

- El **diseño completo** del mecanismo (SDD) en `docs/DISENO.md`.
- Una **PoC ejecutable sin DVR y sin GPU**: un simulador de cámaras
  sintéticas (con movimiento, quieta, congelada y negra) y el detector de
  movimiento y de salud de cámara que es el núcleo lógico del sistema,
  en dos modos: por canales (vías A/B) y por teselas de mosaico (vía C).
- **Pruebas unitarias** de esa lógica sobre fotogramas sintéticos.

Lo que falta —y para lo que buscamos colaboradores y equipos— está en el
roadmap y en [`docs/BUSCAMOS.md`](docs/BUSCAMOS.md).

## Cómo probarlo SIN DVR

Requisitos: Python 3.10+. numpy es opcional (sin él, la PoC usa un respaldo
en Python puro, más lento); OpenCV **no** es necesario para la PoC.

```bash
# Modo canales (vías A/B): cada cámara simulada alimenta su detector
python3 -m poc.main

# Modo mosaico (vía C): las cámaras se combinan en una parrilla y se recortan
python3 -m poc.main --modo mosaico

# Pruebas
python3 -m pip install pytest   # o usar unittest, sin instalar nada
python3 -m pytest tests/ -q
python3 -m unittest discover -s tests
```

La corrida por defecto (40 fotogramas, 4 cámaras) debe producir:

```
cam-01-movimiento: movimiento = 8
cam-03-congelada: camara_congelada = 1
cam-04-negra: camara_negra = 1
total eventos = 10
```

y **ningún evento de la cámara quieta**: ese es el criterio de corrección
básico del detector. Los eventos quedan en `eventos.jsonl` (una línea JSON
por evento), que es el mismo contrato que en producción se publicará por
MQTT. Configuración en `poc/config.example.json`.

## Roadmap

- **Fase 0 (este repo):** diseño + PoC de lógica con simulador. ✅
- **Fase 1:** tubería real en un nodo con GPU (GTX 1070 de laboratorio):
  ingesta RTSP (vía A) y captura HDMI (vía C), decodificación NVDEC,
  publicador MQTT, clips de evento. Medir el techo real de flujos.
- **Fase 2:** clasificación IA sobre eventos (persona/vehículo) con
  presupuesto de inferencia medido; panel local de eventos y salud.
- **Fase 3:** vía B en sitio real (split amplificado + codificador),
  piloto con un comercio de 16–32 cámaras analógicas y métricas públicas
  de falsos positivos.
- **Fase 4:** empaquetado instalable (imagen Docker versionada, instalación
  documentada, reversa probada) y programa de adopción para instaladores.

## Cómo colaborar

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md). La ayuda más valiosa ahora no es
código: es **probar con DVR reales** y reportar modelo, vía usada, fps y
falsos positivos con la plantilla que trae ese documento. Cada modelo de
DVR verificado amplía la lista de equipos adoptables.

## Qué equipos y qué apoyo buscamos

Buscamos DVR/XVR analógicos de 8/16/32 canales (cualquier marca: Hikvision,
Dahua, Uniview, EPCOM, genéricos), codificadores analógico→IP y capturadoras
HDMI, en préstamo, donación o a precio de laboratorio, y financiamiento para
el primer nodo GPU de campo y para horas de desarrollo de las fases 1–3.
Detalle en [`docs/BUSCAMOS.md`](docs/BUSCAMOS.md).

## Licencia

MIT — ver [`LICENSE`](LICENSE). El diseño se estudia y se comparte; el
código de este repositorio es propio.
