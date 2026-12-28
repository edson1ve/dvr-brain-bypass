# Qué buscamos: equipos para probar y apoyo al desarrollo

Este proyecto solo puede validarse contra hardware real. Publicamos esta
lista para que cualquier persona o empresa que tenga alguno de estos
equipos —en uso, guardado o por descartar— sepa que puede aportar mucho
probándolo con nosotros o cediéndolo para el laboratorio.

## Equipos que queremos probar

### DVR / XVR analógicos (la prioridad)

De cualquier marca y época, funcionando, con su fuente de poder:

- DVR/XVR de **8, 16 y 32 canales** BNC: Hikvision (TurboHD), Dahua
  (XVR), Uniview/Uniarch, EPCOM, Provision-ISR, Samsung/Hanwha, y
  genéricos sin marca.
- DVR antiguos **solo CVBS** (pre-HD): nos interesan precisamente porque
  son los más difíciles de adoptar.
- XVR pentahíbridos (TVI/AHD/CVI/CVBS + IP): para verificar la vía A
  (RTSP por canal) modelo a modelo.

De cada modelo probado publicaremos en este repositorio: marca y modelo,
vías de bypass que funcionaron, fps útiles por subflujo y notas de
instalación. Esa tabla pública de compatibilidad es uno de los productos
principales del proyecto.

### Codificadores analógico → IP (vía B)

- Axis M7104 / M7116 / P7316, Hanwha SPE-420 / SPE-1610, o equivalentes
  de 4 y 16 canales.
- Distribuidores amplificados de video 1×2 / 1×4 por BNC.

### Captación y cómputo

- Capturadoras HDMI→USB (para la vía C del mosaico).
- Una GPU NVIDIA con NVDEC para el nodo de laboratorio (una GTX 1070 de
  8 GB es la referencia mínima de las pruebas de carga previstas; sirve
  cualquier Pascal o posterior).
- Mini PC o PC de escritorio para el nodo (x86-64 con AVX2, 16 GB RAM).

## Formas de aportar un equipo

- **Prueba en tu propio sitio:** tú no cedes nada; sigues la guía de
  `CONTRIBUTING.md`, ejecutas la prueba y reportas el resultado con la
  plantilla. Es la aportación más valiosa y no cuesta hardware.
- **Préstamo o donación al laboratorio:** para mediciones largas
  (techo de flujos, falsos positivos por 7 días). Escríbenos por los
  canales del repositorio (issues) y coordinamos.

## Apoyo y financiamiento que buscamos

- Financiamiento o patrocinio para: el primer nodo GPU de campo, un
  codificador de 16 canales para la vía B y horas de desarrollo de las
  fases 1 a 3 del roadmap (ingesta RTSP real, publicador MQTT, panel
  local y piloto en un comercio real).
- Un **comercio piloto** con 16–32 cámaras analógicas que quiera probar
  la adopción sin coste de hardware durante la fase de validación, a
  cambio de publicar las métricas (anonimizadas) en este repositorio.

## Qué ofrecemos a cambio

- Crédito público en el repositorio a cada colaborador y equipo probado.
- La tabla de compatibilidad, el código y la documentación quedan
  abiertos bajo licencia MIT: lo aprendido con tu equipo sirve a todos.
- Los comercios piloto reciben la instalación de la PoC avanzada y el
  informe de métricas de su propio sistema.

*Sin promesas exageradas: esto es una prueba de concepto en desarrollo.
Lo que publiquemos serán mediciones reales, con sus límites.*
