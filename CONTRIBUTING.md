# Cómo colaborar

Gracias por tu interés. Este proyecto avanza sobre todo con **pruebas en
hardware real**: cada DVR probado y reportado vale más que diez opiniones.

## 1. Probar la PoC sin DVR (5 minutos)

```bash
python3 -m poc.main                 # modo canales
python3 -m poc.main --modo mosaico  # modo teselas (vía C)
python3 -m pytest tests/ -q         # o: python3 -m unittest discover -s tests
```

Si algo falla en tu sistema, abre un issue con: sistema operativo,
versión de Python (`python3 --version`), si tienes numpy instalado, y la
salida completa del error.

## 2. Probar con un DVR real y reportarlo

### Antes de empezar — seguridad

- El bypass es de **solo lectura de la imagen**: no abras el DVR, no
  modifiques su firmware ni su configuración de grabación.
- En la vía B, usa **distribuidores amplificados**, nunca divisores
  pasivos en «T», y verifica que el DVR sigue grabando y mostrando todas
  las cámaras antes y después de conectar cualquier cosa.
- Trabaja con el sistema **de tu propiedad o con autorización escrita**
  del propietario. Las grabaciones de terceros están protegidas por las
  leyes de privacidad de cada lugar: no subas imágenes ni videos de
  personas a este repositorio, ni siquiera como «ejemplo».

### Qué medir

1. **Vía A (RTSP):** ¿el DVR entrega un flujo RTSP por canal? Anota la
   URL patrón (sin credenciales), resolución y fps del subflujo.
2. **Vía B (codificador):** modelo del codificador o del segundo XVR,
   tipo de señal (CVBS/TVI/AHD/CVI), resolución y fps obtenidos.
3. **Vía C (HDMI):** resolución de la salida, tamaño de la parrilla
   (p. ej. 4×4), si el DVR pagina las vistas y cada cuánto.
4. **Detección:** con el detector alimentado por tus flujos (o con la
   herramienta de la fase 1 cuando esté publicada), anota durante al
   menos 24 h: eventos de movimiento, cuántos fueron reales y cuántos
   falsos (lluvia, insectos en el lente, cambios de luz, IR nocturno).
5. **Salud:** desconecta una cámara 1 minuto: ¿en cuánto tiempo salta el
   evento de cámara congelada/negra?

### Plantilla de reporte (issue)

Copia y completa:

```
**Equipo**
- DVR: <marca y modelo exacto>
- Canales: <nº> · Señal: <CVBS/TVI/AHD/CVI/mixta>
- Cámaras: <nº y tipo, sin datos del sitio>

**Vía probada**: A (RTSP) / B (codificador: <modelo>) / C (HDMI: <capturadora>)
**Subflujo obtenido**: <resolución> @ <fps>
**Nodo de prueba**: <CPU/GPU, sistema operativo>

**Resultados**
- Movimiento: <eventos en 24 h> · reales: <nº> · falsos: <nº>
- Causas de falsos positivos: <lluvia / IR / insectos / luz / otros>
- Salud de cámara: <tiempo de detección del fallo inyectado>
- ¿El DVR original siguió grabando sin cambios? sí / no (detalla)

**Notas**: <lo que un siguiente probador debería saber>
```

No incluyas: credenciales del DVR, direcciones IP públicas, nombre ni
dirección del negocio, imágenes de personas.

## 3. Colaborar con código

- Un cambio por pull request, con sus pruebas: `tests/` debe pasar
  completo antes y después.
- La PoC se mantiene en **Python con biblioteca estándar**; numpy es
  opcional y OpenCV no debe volverse obligatorio para la lógica básica.
  Las dependencias pesadas (ffmpeg, MQTT, modelos de IA) viven en las
  fases siguientes, aisladas de la lógica de detección.
- Documenta en español o inglés; el diseño manda: si tu cambio contradice
  `docs/DISENO.md`, propón primero el cambio de diseño en un issue.

## 4. Código de conducta mínimo

Respeto, datos reales y nada de humo: si una medición sale mal, se
publica igual. Así crece la tabla de compatibilidad.
