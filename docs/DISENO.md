# DISEÑO — DVR Brain Bypass

*Documento de diseño (SDD) v0.1 — 28/12/2026. Estado: diseño cerrado para la
PoC de lógica (fase 0); las fases con hardware quedan sujetas a las métricas
de aceptación de la sección 7, que deben medirse antes de cualquier venta.*

---

## 1. Diagnóstico con datos verificados

- Existe un parque instalado grande de CCTV analógico: DVR/XVR de 4 a 32
  canales BNC con señales CVBS, TVI, AHD y CVI, cableado coaxial en servicio
  y cámaras funcionando. Los XVR pentahíbridos actuales reutilizan ese mismo
  cableado y añaden canales IP, lo que confirma que el mercado migra por
  etapas y no por reemplazo total.
- Muchos XVR en servicio (Hikvision, Dahua, Uniview y compatibles) exponen
  flujos **RTSP por canal** por su puerto Ethernet, incluidos modelos de
  32 canales analógicos + canales IP.
- Los codificadores analógico→IP profesionales existen y son caros:
  Axis M7104 (4 canales) ≈ US$379; Axis M7116 (16 canales) ≈ US$1.239;
  Axis P7316 (16 canales) ≈ US$1.609 (precios de tienda consultados el
  28/12/2026). Un segundo XVR usado solo como codificador es la alternativa
  de bajo coste a verificar.
- La detección de movimiento por diferencia de fotogramas es computación
  barata; la clasificación por IA es la cara. Los sistemas de referencia
  (p. ej. Frigate) usan exactamente esa separación: detector barato que
  propone regiones, modelo que clasifica solo esas regiones, evento con
  clip. La literatura de Frigate advierte que muchas GPU de consumo se
  quedan en torno a ~20 flujos concurrentes en decodificación: el techo
  real debe medirse en el hardware destino, no asumirse.
- Principio de diseño del proyecto: todo análisis de video se hace con
  GPU (NVDEC/NVENC/CUDA), nunca con CPU; la CPU queda para metadatos sin
  decodificar, control y orquestación.

## 2. Problema y propuesta

**Problema.** El DVR analógico típico graba sin detectar, sin alertar y sin
vigilar la salud de sus cámaras. El coste de reemplazar el sistema completo
(recableado + cámaras IP + NVR) hace que el negocio conviva con un sistema
mudo.

**Propuesta.** Un nodo local con GPU, conectado **en bypass** y sin alterar
el DVR, que toma el video por una de tres vías, lo analiza y publica
**sensores virtuales por cámara**: eventos de movimiento/persona, clips
inteligentes y alertas MQTT, más vigilancia de salud de cámara. El DVR
original queda intacto como grabador y como reversa.

## 3. Alcance y no-alcance

**Dentro:** vías A/B/C de captación; tubería GPU de análisis; eventos
MQTT/JSONL; clips por evento; salud de cámara; panel local; administración
remota del nodo por SSH con llave dedicada (el nodo es un hub más del
sitio, administrado por el software de gestión local del sitio y, a
demanda, por el operador o instalador responsable).

**Fuera:** modificar firmware o configuración del DVR; actuar sobre la
señal que llega al DVR (el bypass es de solo lectura de la imagen);
identificación facial o de placas; almacenamiento en nube; funciones de
alarma certificada (esto no es una central de alarmas UL); IA continua
sobre todos los fotogramas de todos los canales.

## 4. Requisitos (EARS)

### 4.1 Captación

- **R-CAP-01.** Cuando el DVR del sitio entregue flujos RTSP por canal, el
  sistema deberá captar el video por la vía A sin instalar hardware de
  captación adicional.
- **R-CAP-02.** Cuando el DVR no entregue RTSP útil, el sistema deberá
  poder captar por la vía B mediante distribuidores amplificados 1×2 por
  canal y un codificador analógico→IP o un segundo XVR como codificador.
- **R-CAP-03.** El sistema nunca deberá usar divisores pasivos en «T» sobre
  el coaxial que alimenta al DVR.
- **R-CAP-04.** Cuando no sea posible intervenir ningún cable, el sistema
  deberá poder operar por la vía C capturando el mosaico HDMI/VGA del DVR
  y recortándolo en teselas configurables (filas × columnas y nombre por
  tesela).
- **R-CAP-05.** En la vía C, el sistema deberá limitarse a eventos de
  movimiento y de salud por tesela; no deberá ofrecer clasificación IA por
  tesela salvo validación expresa con métricas.

### 4.2 Análisis

- **R-ANA-01.** El sistema deberá decodificar los flujos con aceleración
  por GPU (NVDEC) siempre que el nodo disponga de ella.
- **R-ANA-02.** El sistema deberá ejecutar detección de movimiento por
  diferencia de fotogramas sobre un subflujo reducido (≤640×360,
  5–10 fps por canal) antes de cualquier clasificación por IA.
- **R-ANA-03.** El sistema solo deberá enviar a clasificación IA los
  recortes o fotogramas asociados a un evento de movimiento vigente.
- **R-ANA-04.** Cada canal deberá admitir zonas de interés y máscaras de
  exclusión configurables (árboles, vía pública, ventiladores) sin tocar
  otros canales.
- **R-ANA-05.** Si un canal deja de variar (fotograma idéntico) durante un
  umbral configurable, el sistema deberá emitir un evento
  `camara_congelada`; si el fotograma es casi negro de forma sostenida,
  un evento `camara_negra`; y al volver la variación, `camara_recuperada`.
- **R-ANA-06.** El sistema deberá aplicar un enfriamiento configurable
  entre eventos de movimiento del mismo canal para no inundar de alertas.

### 4.3 Salida y operación

- **R-SAL-01.** Cada evento deberá publicarse en MQTT local y registrarse
  en un diario JSONL con: tipo, canal, marca de tiempo, métrica y ruta del
  clip asociado si existe.
- **R-SAL-02.** Cuando haya un evento confirmado, el sistema deberá
  conservar un clip con segundos configurables anteriores y posteriores
  al evento, en el disco del nodo (nunca en nube por defecto).
- **R-SAL-03.** Todo el procesamiento deberá ocurrir en la red local del
  sitio; el sistema no deberá requerir cuentas ni servicios de nube.
- **R-SAL-04.** El sistema no deberá exponer puertos a internet; el acceso
  remoto de administración será saliente o por SSH con llave dedicada y
  revocable sobre el nodo, nunca sobre las cámaras ni el DVR.
- **R-SAL-05.** Si el nodo se detiene por cualquier causa, el DVR original
  deberá seguir grabando exactamente igual que antes de la instalación
  (reversa por diseño, no por procedimiento).

### 4.4 PoC y medición

- **R-POC-01.** La lógica de detección deberá poder probarse sin DVR, sin
  GPU y sin video real, mediante un simulador de cámaras sintéticas con
  comportamientos: movimiento, quieta, congelada, negra y recuperable.
- **R-POC-02.** Deberán existir pruebas unitarias que verifiquen:
  movimiento detectado en el canal correcto, cámara quieta sin eventos,
  cámara congelada detectada, cámara negra detectada y movimiento solo en
  la tesela correcta del mosaico.
- **R-POC-03.** Antes de ofrecer el sistema con N canales, deberá medirse
  y publicarse el techo real de flujos simultáneos del nodo destino
  (sección 7).

## 5. Arquitectura

```mermaid
flowchart LR
    CAM[Cámaras analógicas] -->|coaxial BNC| DVR[DVR original<br/>intacto, graba]
    CAM -.->|vía B: split amplificado| ENC[Codificador A→IP<br/>o 2º XVR]
    DVR -->|vía A: RTSP por canal| NODO
    ENC -->|RTSP| NODO
    DVR -.->|vía C: HDMI mosaico| CAP[Capturadora USB] --> NODO
    subgraph NODO [Nodo GPU local - Docker]
        NVDEC[ffmpeg NVDEC<br/>subflujos] --> MOV[Detector de movimiento<br/>por canal/tesela]
        MOV -->|solo eventos| IA[Clasificación IA<br/>persona/vehículo]
        MOV --> SALUD[Salud de cámara<br/>congelada/negra]
        IA --> EV[Eventos + clips]
        SALUD --> EV
    end
    EV --> MQTT[MQTT local / JSONL]
    MQTT --> AGENTE[Agente local del sitio]
    AGENTE --> ALERTA[Alertas y panel local]
```

Componentes:

1. **Captación** (una vía por sitio): cliente RTSP, codificador externo o
   capturadora HDMI. Entrega fotogramas o flujos al nodo; es reemplazable
   sin tocar el resto.
2. **Ingesta y decodificación:** ffmpeg con `hwaccel` NVDEC; cada canal
   aporta un subflujo de detección y, si la vía lo permite, el flujo
   principal solo para componer clips.
3. **Detector de movimiento:** diferencia de fotogramas con umbral por
   píxel y fracción mínima de píxeles cambiados, zonas/máscaras y
   enfriamiento por canal. Es el componente que ya implementa la PoC
   (`poc/detector.py`) sobre fotogramas en memoria.
4. **Salud de cámara:** sobre el mismo subflujo: variación nula sostenida
   ⇒ congelada; media casi nula sostenida ⇒ negra; retorno de variación
   ⇒ recuperada.
5. **Clasificación IA por evento:** modelo de detección de objetos
   (persona/vehículo) ejecutado en CUDA solo sobre recortes con
   movimiento vigente; su salida confirma o descarta la alerta.
6. **Eventos y clips:** publicador MQTT + diario JSONL + grabador de
   clips con pre/post-evento en disco local.
7. **Gestor local de alertas:** consume MQTT, aplica reglas deterministas
   de alerta (horarios, zonas, reincidencia) sin coste de modelo de IA, y
   escala al operador humano solo lo que las reglas no cubren.

## 6. Contrato de evento

```json
{"tipo": "movimiento | persona | vehiculo | camara_congelada | camara_negra | camara_recuperada",
 "canal": "cam-07-deposito",
 "marca_tiempo": 1766940000.0,
 "metrica": {"fraccion_cambiada": 0.0312, "confianza_ia": null},
 "clip": "clips/2026-12-28/cam-07_150000.mp4"}
```

Tópico MQTT: `dvr-brain/<sitio>/<canal>/evento` (retenido = falso;
salud de cámara con retenido = verdadero para conocer el último estado).

## 7. Métricas de aceptación (a medir, no a prometer)

| Métrica | Objetivo de aceptación | Cómo se mide |
|---|---|---|
| Latencia evento→alerta local | ≤ 5 s en el percentil 95 | Marca del fotograma vs. recepción MQTT en el agente |
| Falsos positivos de movimiento | ≤ 2 por cámara/día tras 7 días de ajuste de zonas | Diario JSONL auditado contra revisión humana de clips, 7 días |
| Falsos positivos de persona (tras IA) | ≤ 0,5 por cámara/día | Ídem, solo eventos confirmados por IA |
| Techo de flujos en GTX 1070 (8 GB) | **A medir**: escalar 8/16/24/32 subflujos 640×360@7fps y registrar fps efectivos, uso NVDEC y VRAM; el número publicado será el medido con ≥20 % de margen | Prueba de carga en PC de laboratorio con la 1070 |
| Detección de cámara congelada/negra | ≤ 60 s desde el inicio de la condición | Inyección de fallo en laboratorio |
| Impacto en el DVR original | Cero: grabación y visualización sin cambios verificables | Comparación antes/después en la instalación piloto |
| Disponibilidad del nodo | Rearranque automático tras corte de energía; eventos de salud del propio nodo al agente | Prueba de corte y de rearranque |

Ninguna cifra de esta tabla es un resultado: son los umbrales que el
prototipo debe alcanzar y publicar con su medición.

## 8. Seguridad y privacidad

- Red local aislada para cámaras/nodo; sin puertos entrantes desde
  internet; RTSP solo dentro de la LAN del sitio.
- Credenciales del DVR (si la vía A las exige) solo en el nodo, en archivo
  con permisos 600, nunca en el repositorio ni en los eventos.
- Administración del nodo por SSH con llave dedicada por sitio,
  revocable; el nodo no almacena video fuera del sitio por defecto.
- Las imágenes son del cliente y permanecen en su sitio; cualquier
  extracción para depuración requiere su autorización expresa.
- Superficie mínima: el nodo solo corre ingesta, análisis, MQTT y el
  agente; nada más.

## 9. Reversa y recuperación

- **Reversa total:** retirar el nodo (y, en vía B, los distribuidores) y
  el sistema queda como estaba; el DVR nunca dejó de grabar.
- **Fallo seguro:** si el análisis falla, el defecto es detenerse y
  avisar por el agente, nunca tocar la señal del DVR.
- **Respaldo:** configuración del nodo (canales, zonas, umbrales) en
  archivo versionable sin secretos; restauración = reinstalar la imagen
  Docker y reaplicar la configuración.

## 10. Riesgos conocidos

- Resolución analógica baja ⇒ clasificación IA limitada a distancias
  cortas/medias; mitigación: no prometer identificación (sección 3).
- Ruido nocturno/IR ⇒ falsos movimientos; mitigación: confirmación IA y
  ajuste de zonas con la métrica de la sección 7 como puerta.
- DVR sin RTSP y sin salidas útiles ⇒ la vía B añade coste de codificador
  (US$95/canal aprox. con Axis de 16; menos con XVR-codificador, a
  verificar); mitigación: inventario del modelo antes de cotizar.
- Techo NVDEC de GPU de consumo ⇒ mitigación: subflujos reducidos y la
  medición obligatoria de R-POC-03.
- Variedad de mosaicos en vía C (paginación, OSD, resoluciones) ⇒ la vía C
  se ofrece como demo/diagnóstico, no como producción.

## 11. Estado de implementación

- Fase 0 (este documento + PoC de lógica con simulador y pruebas):
  implementada en `poc/` y `tests/`.
- Fases 1–4: ver roadmap del `README.md`.
