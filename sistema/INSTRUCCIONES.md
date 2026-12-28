# Vídeo diario "Así se hace" (@delafabricaati)

## ESTILO ACTUAL (desde el 28-12-2026): estilo 2 — realista y que enganche
Usar SIEMPRE `plantilla2.py` + `audio2.py` y un guion como `guion_ejemplo2.json`:
- Escenas tipo "plano" de ~3,8 s (cada clip de 8 s se usa en 2 planos: inicio 0 y 4), cortes rápidos (xf 0.15).
- Primer plano = GANCHO de 2,5 s con el plano más impactante y una frase de curiosidad grande
  ("Esto es lo que hay DENTRO de tu…", "Nunca vas a mirar tu … igual", "Por esto tu … cuesta tanto"), palabra clave en "hl".
- Subtítulos cortos tipo TikTok (≤ 50 caracteres, blanco con borde negro, 1 palabra en amarillo con "hl").
- 2 quiz como pausa (o los del formato del día), final "final2" con titulo_final + pregunta para comentarios.
- Sonido REAL de los clips de Veo (máquinas, líquidos, brocha) + música baja: lo hace audio2.py.
- Duración 58–65 s (para el programa de recompensas de TikTok hace falta > 1 min: apuntar a 61–64 s).
- Prompts de Veo: pedir siempre "oddly satisfying, ASMR sounds of the machine/liquid, macro, slow motion, photorealistic,
  no text, no music, no voices". Gancho: el plano más "satisfying" (líquido brillante girando, polvo cayendo, brocha con destellos).
Los formatos por día de la semana siguen valiendo, adaptados a planos (las pistas/datos/pasos van como subtítulos).


Cada día: un vídeo de ~1 min sobre cómo se fabrica un producto de belleza para mujer.
Todo en vídeo real (Veo), 5 pasos + 2 preguntas con cuenta atrás + final, música y efectos.

## Formatos (ir cambiando: según el día de la semana, hora de Francia)
El guion admite cualquier número y orden de escenas (tipos "video", "quiz", "final") y un campo "musica"
("suave", "alegre", "misterio", "elegante"). Los quiz pueden tener 2 o 3 opciones.
- Lunes y jueves — **Paso a paso + 2 preguntas** (como guion_ejemplo.json). Música "suave".
- Martes y viernes — **¿Verdad o mito?**: gancho "¿Verdad o mito?…", pasos intercalados con 3 quiz de opciones
  ["Verdad", "Mito"] sobre creencias del producto (usar fondos q1, q2 y fin). Música "misterio".
- Miércoles y sábado — **Adivina el producto**: el gancho y los pasos NO dicen qué producto es
  ("¿Adivinas qué se está fabricando?"), etiquetas "PISTA 1…"; antes del final un quiz "¿Qué producto es?" con 3 opciones;
  titulo_final lo revela. Música "alegre".
- Domingo — **5 datos que no sabías**: etiquetas "DATO 1…DATO 5" sobre los 5 clips (puede repetirse un clip con otro
  "inicio"), 1 solo quiz en medio. Música "elegante".
Cambiar también el texto del gancho y del final cada día (nada de copiar el del día anterior). Duración total ≥ 55 s.

## Productos ya hechos (no repetir)
Ver `productos_hechos.txt` (uno por línea). Añadir el nuevo al terminar.

## 1. Clips en Google Flow (navegador integrado de Claude en el PC del usuario)
- Proyecto: https://flow.google.com/project/1983fd8e-5a4d-4565-90c2-5b0eeb3aa3d4
- Modo directo (el interruptor de agente del cuadro de texto apagado), Vídeo, 9:16, Veo 3.1 - Lite, x1 = 10 puntos.
  50 puntos gratis al día (se recargan hacia las 21:35) = exactamente 5 clips.
- Escribir cada prompt en el cuadro "¿Qué quieres crear?" (usar find para su ref) y pulsar Intro.
- 5 clips de 8 s, en inglés, fotorrealistas, "no text", sin primeros planos de caras/ojos (fallan):
  1. gancho: el producto usado (manos, brocha, pelo…), cámara lenta
  2. materias primas / mezcla inicial en fábrica
  3. segunda fase de fabricación (emulsión, prensado, aceite…)
  4. laboratorio / control de calidad (manos con guantes)
  5. línea de llenado / envasado
- Esperar ~2 min hasta que salgan los 5.

## 2. Descargar los clips sin ventanas
En la página de Flow, con javascript_tool:
1. Interceptar descargas: sustituir `HTMLAnchorElement.prototype.click` para que, si el href es `blob:` y tiene `download`,
   haga `fetch(href).then(r=>r.blob())` y guarde el blob en `window.__blobs[nombre]` sin descargar; y `URL.revokeObjectURL=()=>{}`.
2. Pulsar por script los 5 primeros `button.download-button` (2,5 s entre cada uno) y esperar 5 s.
3. Construir un ZIP sin compresión (CRC32 en JS) con nombres cortos `v_<clip>.mp4` y descargarlo con
   `a.dispatchEvent(new MouseEvent('click'))` como `<producto>-clips.zip`. Se guarda en `C:\Users\ouhda\Downloads`.
4. Comprobar con device_list_dir que el zip está, y traerlo con device_stage_files.

## 3. Montaje (en el contenedor)
```
pip install cairocffi --break-system-packages   # si falta
mkdir -p trabajo/src && unzip zip -d trabajo/src
cd trabajo/src
ffmpeg -ss 4 -i v_<clip_paso2>.mp4 -frames:v 1 i_q1.jpg     # fondo pregunta 1
ffmpeg -ss 4 -i v_<clip_paso3>.mp4 -frames:v 1 i_q2.jpg     # fondo pregunta 2
cp i_q2.jpg i_fin.jpg
```
- Copiar `guion_ejemplo.json` a `guion.json` y cambiar: producto, src (ruta a la carpeta src), final_clip, titulo_final,
  y las 9 escenas (misma estructura: gancho 3,6 s, paso1, paso2, quiz q1, paso3, paso4, quiz q2, paso5, final).
  Textos en español, cortos (≤ 90 caracteres), datos correctos. Opciones de quiz ≤ 18 caracteres.
- Probar 2-3 fotogramas (render_frame) y mirarlos antes del render completo.
- Render (desde la carpeta `sistema`, con GUION=ruta/guion.json):
```
GUION=... python3 plantilla.py video /ruta/video_tmp.mp4
GUION=... AUDIO_OUT=/ruta/audio.wav python3 audio_plantilla.py
ffmpeg -i video_tmp.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 44100 -shortest <Producto>-Como-Se-Hace.mp4
```

## 4. Publicar en TikTok (sin el PC)
1. Copiar el mp4 a la raíz de este repo con nombre en minúsculas sin acentos (p. ej. `serum.mp4`), commit y `git push`.
2. Enlace directo: `https://raw.githubusercontent.com/ouhdadiothmane-ux/videos-delafabrica/main/<archivo>.mp4`
   (comprobar con `curl -sIL` que da 200).
3. Windsor: `tiktok_organic_create_video_post` con account `_000iLw6pZH_IhcohdmVASbgnuy2ETdyAGz5`, ese video_url y el texto:
   gancho + "Así se hace un/una X, paso a paso: …" + "¿Acertaste las 2 preguntas? Dime en comentarios qué producto quieres ver mañana 👇"
   + "Vídeo creado con IA." + hashtags (#<producto> #asisehace #comosehace #belleza #quiz #hechoconia + 2 del tema).
4. Comprobar en https://www.tiktok.com/tiktokstudio/content que aparece.
5. Copiar también el mp4 a `C:\Users\ouhda\Videos` (device_commit_files) y añadir el producto a `productos_hechos.txt` (commit + push).
