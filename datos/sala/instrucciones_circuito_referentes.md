> ⚠️ **Circuito DESACTIVADO el 16/12/2026.** Se rehace según `datos/sala/hoja_de_ruta.md`. Queda como antecedente.

# Instrucciones completas del circuito "Referentes" (estado al 16/12/2026, 08:30)

Este es el detalle de TODO lo que hace el sistema, paso por paso: qué hace el programa por su cuenta (reglas fijas en el código)
y el texto EXACTO que recibe la IA (Gemini) en cada paso. Archivo: `tools/montaje_referente/circuito.py`.
Donde dice `{nombre}` el sistema pone el nombre del referente (ej. "Luis Majul").

---

## Paso 0 · Elegir el tema (el dueño elige)

**Cómo tiene que ser:** el sistema manda por mail una lista de temas con puntaje y con los números de Agarrá la Pala;
el dueño responde con el número; recién ahí se arma el video.

**Estado:** ❌ NO PROGRAMADO. Hoy el tema se pone a mano en `datos/referentes/pedido.json`. En las pruebas del 16/12 se usó
la nota de Bianco sin consultar al dueño (error). Hasta que esto esté programado, no se arma ningún video sin que el dueño elija.

El pedido tiene esta forma:
```
{"id": "bianco-1412", "url": "<link de YouTube de la nota>", "referente": "luis-majul", "tema": "<de qué trata>"}
```

## Paso 1 · Bajar la nota (notebook)

Lo hace `bajador_referentes.py` en la notebook, cada 15 minutos (GitHub no puede: YouTube le pide "no soy un robot" y eso no se esquiva).
1. Mira el pedido en GitHub. Si es nuevo y no tiene la nota bajada:
2. La baja con yt-dlp + Deno en la mejor calidad hasta 1080p (si el pedido trae "desde"/"hasta", solo ese tramo).
3. Si pesa más de 90 MB la recomprime (para que entre en GitHub).
4. La sube a la rama `fuentes` (un solo archivo, se pisa cada vez).
5. Marca el pedido como bajado → eso dispara el armado en GitHub.
Si YouTube también frena a la notebook: lo anota y reintenta en 1 hora.

## Paso 2 · Transcribir (GitHub, sin IA de texto)

- Whisper "small", español, con tiempo de cada palabra.
- Las palabras se agrupan en **frases**: se corta en una pausa de más de 0,45 s, en punto/signo de pregunta (si la frase ya tiene 4 palabras) o a las 30 palabras.

## Paso 3 · Planos (GitHub, sin IA)

- Detecta cambios de cámara (ffmpeg, umbral de escena 0,14).
- Un plano de más de 5 s se parte cada 5 s (para volver a mirar si cambió quién está).
- De cada plano saca un cuadro del medio.

## Paso 4 · Quién está en cámara en cada plano (Gemini, con imágenes)

Se mandan de a 10 cuadros, junto con la foto de referencia `fotos/referentes/<referente>.jpg`. Instrucción exacta:
```
La primera imagen es la foto de referencia de {nombre}, periodista argentino que conduce el programa.
Después vienen cuadros de un programa de TV numerados. Para CADA cuadro devolvé un objeto JSON:
{"i": <número>, "referente": true si {nombre} está en cámara (compará con la foto: cara, pelo, edad; OJO: hay panelistas
parecidos, por ejemplo otros pelados o canosos; si dudás, false), "solo": true si es la única persona visible,
"caja": [ymin, xmin, ymax, xmax] de la CARA de {nombre} en escala 0-1000 (null si no está),
"personas": cantidad de personas visibles,
"sujeto": [ymin, xmin, ymax, xmax] 0-1000 de lo principal del cuadro (la cara de la persona protagonista, o el objeto/lugar),
evitando zócalos, textos y gráficos del canal, "tipo": "estudio" (gente en el estudio) | "foto" (foto o placa de una persona) |
"exterior" (calle, lugar, objetos) | "grafico" (texto, gráfico) | "video" (otro video, móvil, conferencia),
"describe": "<6-10 palabras de lo que se ve, sin interpretar>"}
Devolvé SOLO una lista JSON con un objeto por cuadro.
```

## Paso 5 · Elegir los tramos del referente (Gemini, texto)

Antes, el programa marca cada frase con **CAM**:
- `CAM=sí`: el referente está en cámara SOLO al menos el 60% de la frase.
- `CAM=con otros`: está en cámara (con más gente) al menos el 60%.
- `CAM=no`: no está.

Instrucción exacta (se le pasan todas las frases numeradas con su CAM y todos los planos):
```
Sos editor de Vara Libertaria. Formato: se ve y se oye SOLO a {nombre} (el conductor) cuando dice algo largo e
importante; todo lo demás (panelistas, invitados, clips, móviles) lo contamos nosotros con voz en off.

Abajo: (A) la transcripción en frases numeradas con tiempos; cada frase dice si {nombre} está EN CÁMARA mientras se
dice (CAM=sí / CAM=no / CAM=con otros), (B) los planos con quién está en cámara.
Tarea: elegí los TRAMOS DE {nombre_mayus} que van en el video. Reglas:
- Solo frases que dice {nombre}. Usá el contenido para saber quién habla: el que hace preguntas, presenta, da el pase
  ("¿no, Cris?", "¿Me explicás, Damián?") suele ser el conductor; quien responde o es nombrado justo antes es otro.
  Un clip de un político (audio de otro lugar) NUNCA es {nombre}.
- SOLO podés elegir frases marcadas CAM=sí o CAM=con otros, y consecutivas. Las CAM=no NUNCA (ahí habla un clip,
  un audio, un móvil u otra persona). Con CAM=con otros, fijate por el contenido que la diga {nombre} y no el de al lado.
- Cada tramo: entre 5 y 20 segundos, empieza y termina en frase completa. Entre 2 y 5 tramos en total.
- Sumados no pueden pasar el 45% de la nota.
- Elegí lo más fuerte, gracioso o importante. Nada de pases técnicos ("poneme a…", "en unos minutos lo vamos a escuchar").
Además resumí, en orden, lo que pasa ENTRE esos tramos (lo que vamos a contar nosotros): quién habla y qué dice, con
los datos concretos (cifras, nombres, lugares) tal como se dijeron.

Devolvé SOLO JSON:
{"tema": "<de qué trata la nota, 1 línea>",
 "tramos": [{"desde_frase": <i>, "hasta_frase": <i>, "por_que": "<breve>"}],
 "huecos": [{"antes_del_tramo": <0..n, n = después del último>, "quien": "<nombre y rol si se dijo>",
             "resumen": "<qué se dijo, con los datos>", "desde": <seg>, "hasta": <seg>}],
 "personas": [{"nombre": "<persona nombrada>", "rol": "<cargo tal como se dijo en la nota, o vacío>"}]}

(A) FRASES
{frases}

(B) PLANOS
{planos}
```

**Reglas fijas del programa después de la respuesta:**
- Se sacan del borde las frases `CAM=no`; si queda alguna `CAM=no` en el medio, el tramo se descarta.
- Filtro grueso: el referente tiene que estar en cámara al menos el 45% del tramo.
- Mínimo 4,5 s por tramo. Máximo **14 s** por tramo (se corta en frase completa) y **30 s** en total.
- El referente nunca más del 50% de la nota.
- Si quedan menos de 2 tramos, se le vuelve a pedir (hasta 3 veces) avisándole qué hizo mal.

## Paso 6 · Verificar que HABLA él (Gemini, con audio)

Se toma una muestra de la voz del referente (la frase más larga, de 3 a 12 s, con él solo en cámara) y se manda junto con cada frase de cada tramo. Instrucción exacta:
```
El primer audio es una muestra de la voz de {nombre}. Después vienen audios numerados de un programa de TV.
Para CADA audio: ¿habla {nombre} (la MISMA voz de la muestra: timbre, tono, forma de hablar)? Si se oyen dos personas y la
que más habla no es {nombre}, es false. Devolvé SOLO una lista JSON: [{"i": <n>, "misma_voz": true|false}]
```

**Regla fija:** el tramo se corta en la primera frase que no es él. Si queda de menos de 4,5 s, se descarta.

## Paso 7 · Verificar que SE LO VE y medir su cara (Gemini, con imágenes)

Un cuadro cada ~2 s de cada tramo, con la foto de referencia. Instrucción exacta:
```
La primera imagen es la foto de referencia de {nombre}. Después vienen cuadros numerados de un programa.
Para CADA cuadro: ¿se ve a {nombre} (compará cara, pelo y edad; hay panelistas parecidos: si dudás, false)?
Devolvé SOLO una lista JSON: [{"i": <n>, "referente": true|false, "caja": [ymin, xmin, ymax, xmax] de SU cara en escala 0-1000 o null,
"otros": cantidad de otras personas visibles}]
```

**Reglas fijas:**
- Un cuadro cuenta como "se lo ve" si Gemini lo reconoce en ese cuadro o si el mapa de planos (paso 4) lo tenía en cámara.
- Solo se recortan los bordes del tramo (transiciones), nunca el medio. Si queda de menos de 4,5 s, se descarta.
- Las cajas de su cara dan el **recorte**: cabeza y hombros (ancho = 3,4 × alto de la cara, entre 30% y 70% del cuadro), sin el tercio de abajo (zócalos).
- Si hay otras personas en cuadro, el recorte se cierra (máx. 42% del ancho) para que no entre el panelista.
- Si sale muy chico (pantalla partida), va en recuadro con borde amarillo sobre un fondo desenfocado.
- Si cambia la cámara dentro del tramo, el recorte cambia justo en el corte.

## Paso 8 · Guion de nuestros tramos (Gemini, texto)

El programa arma los **huecos**: lo que se dice entre los tramos del referente, con la transcripción TEXTUAL. Instrucción exacta (al final se le agrega el documento `datos/sala/formato_referentes.md` completo):
```
Sos el guionista de Vara Libertaria (humor político oficialista, argentino, voseo, chicana con datos).
Reglas del formato (resumen; el detalle abajo):
- Escribimos SOLO los tramos nuestros: lo que pasa entre los tramos del conductor, contado con nuestras palabras.
- El video EMPIEZA con el conductor hablando: NO hay bloque antes del primer tramo ("antes_del_tramo" siempre >= 1).
  Si antes del primer tramo pasó algo importante, se cuenta en el primer bloque, después del primer tramo.
- UN bloque por cada hueco (en orden) y al final el remate. Cada bloque: 2 o 3 frases, 30 a 50 palabras, filoso y
  gracioso: chicana, contraste o ironía, nunca tono de noticiero. Primero se entiende qué dijo el otro (en nuestras
  palabras), después el golpe. Sin insultos.
- DATOS: SOLO los que están en la TRANSCRIPCIÓN TEXTUAL de ese hueco, copiados exactos (lugares, cifras, cargos). Si un
  dato no está claro en la transcripción, no lo pongas. Nunca mezcles lugares o hechos entre sí.
- Víctimas de delitos: tono serio, sin chicana y SIN NOMBRES de víctimas (ni nombre ni apellido). Menores: nunca.
- Nuestra voz tiene que durar MÁS que los tramos del conductor (él no puede pasar el 45% del video).
- Placa "quién es" SOLO para políticos y funcionarios (nunca periodistas ni panelistas), la primera vez que aparecen, con el
  rol TAL COMO SE DIJO en la nota.
- Último bloque: remate corto (máx. 25 palabras). NUNCA decir "Vara Libertaria", "suscribite" ni nada de cierre de canal.
- Para cada bloque elegí imágenes que acompañen lo que se dice, de esta lista:
  (P) planos del mismo video (por su rango de tiempo; solo los que NO son estudio con gente),
  (T) tomas de archivo por persona: {tomas}
  Oposición en gris (gris=true); Milei y oficialismo en color.

Tema: {tema}
Conductor: {nombre}
Tramos del conductor (van tal cual): {tramos}
Huecos a contar (en orden), con la TRANSCRIPCIÓN TEXTUAL de cada uno: {huecos}
Personas nombradas: {personas}
Planos disponibles para imágenes: {planos}

Devolvé SOLO JSON:
{"titulo": "<título YouTube estilo referentes, MAYÚSCULAS, gancho, sin insultos, máx. 95 caracteres>",
 "bloques": [{"antes_del_tramo": <0..n>, "voz": "<texto a leer>", "actuacion": "<cómo decirlo>",
   "imagenes": [{"plano_desde": <seg> } o {"toma": "<persona-slug de la lista T>", "gris": true|false}],
   "placa": null o {"titulo": "<NOMBRE>", "cuerpo": "<rol tal como se dijo>", "fuente": "<programa y fecha>"},
   "sello": null o "<1 a 3 palabras, ej. ¿EN SERIO?>"}],
 "victimas": ["<nombre completo de CADA víctima de delitos nombrada en la nota (para NO nombrarla)>"],
 "portada": {"pregunta": "<1 a 3 palabras, amarillo gigante, irónico>", "lineas": ["<línea 2>", "<línea 3>"],
   "sello": "<1 palabra para el sello rojo>", "atras": "<persona-slug de la lista T que va atrás, o vacío>"}
```

**Reglas fijas del programa (no dependen de que la IA las cumpla):**
- **El video empieza con el referente:** cualquier bloque que la IA ponga antes del primer tramo se mueve a después. *(Corregido el 16/12 08:30, después de tu reclamo.)*
- **Víctimas:** si en la voz aparece el nombre de una víctima que la IA listó, se reemplaza por "un vecino". Las placas sobre víctimas se borran (también si el texto dice víctima, asesinado, vecino, jubilado, baleado, herido, muerto o fallecido).
- **Placas:** una placa "quién es" va SOLO sobre la imagen de esa persona (un plano del programa que la muestre o su toma de archivo). Si no hay imagen de ella, no hay placa (nunca sobre otra cara).
- **Imágenes:** nunca el estudio, el conductor ni panelistas. Solo fotos, lugares, gráficos o videos sin gente de estudio, siempre con movimiento propio centrado en lo principal. Las fotos de otros canales van cerca de la cara (zoom 1,5 a 1,9) y lejos de sus subtítulos.
- **Sin imagen:** si no hay ninguna, va una toma de archivo de la persona nombrada (nunca pantalla negra).
- **Toma equivocada:** `kicillof__riendo-o6c33a9` está excluida (no es Kicillof).

## Paso 9 · Voz (Gemini TTS, voz Fenrir)

Un audio por bloque. Indicación de actuación exacta (más la de cada bloque):
```
Sos el narrador de Vara Libertaria. Locutor varón argentino de Buenos Aires, 30 a 40 años, acento porteño marcado (ll/y como 'sh', voseo). Estilo streamer político: canchero, sobrador, irónico, con sonrisa en la voz. Ritmo rápido (unas 185 palabras por minuto), micro pausas antes de cada remate. Nunca suena a noticiero. Leé SOLO el texto, sin agregar nada. Indicación de este bloque (NO se lee):
```

**Reglas fijas:**
- Si la toma dura mucho más de lo esperado (leyó de más), se repite con otro modelo.
- A todas las tomas se les recorta la ráfaga de ruido final (~0,2 s) que deja Gemini.

## Paso 10 · Montaje (GitHub, sin IA)

`montar.py`, en orden:
1. Tramo del referente, con su audio original.
2. Bloque nuestro.
3. Tramo del referente.
4. … hasta el remate.

Además:
- Nuestros tramos van con voz, imágenes con movimiento, oposición en gris y Milei en color.
- Placas al costado (la persona encuadrada del otro lado) y sellos amarillos.
- Subtítulos karaoke (hoy estimados por pausas; pendiente usar los tiempos de Whisper).
- Logo arriba a la izquierda y música baja solo debajo de nuestra voz.
- **Pendiente:** cierre con la animación del logo.

## Paso 11 · Portada (GitHub, receta del 14-15/12)

- Fondo: un cuadro del video desenfocado y oscurecido, con franja amarilla en diagonal a la izquierda.
- Atrás: una persona de la nota recortada (gris si es opositor).
- Adelante: el referente recortado de su mejor cuadro, con borde blanco tipo sticker.
- Texto: pregunta gigante en amarillo + 2 líneas en blanco.
- Sello rojo torcido.
- Los textos los escribe la IA en el paso 8.

## Paso 12 · Control automático (Gemini, con imágenes)

16 cuadros del video terminado, con la foto del referente. Instrucción exacta:
```
Son cuadros de un video de Vara Libertaria, numerados. Reglas: en los tramos con una persona en un estudio
de TV hablando a cámara tiene que verse SOLO a {nombre} (foto de referencia arriba), nunca a otros panelistas (las tomas
de políticos fuera del estudio, en gris o color, son imágenes NUESTRAS y están bien); no se
tiene que ver el zócalo/franja ROJA del canal abajo (con su logo o titular); OJO: los subtítulos grandes en letras
blancas/amarillas con borde negro son NUESTROS y están bien, no los marques; tampoco el logo redondo arriba a la izquierda;
las placas de texto (recuadro negro con título amarillo) no pueden tapar una cara; las caras tienen que verse completas. Devolvé SOLO JSON: {"ok": true|false, "problemas": ["cuadro N: <qué está mal>"]}
```

También calcula qué % del video ocupa el referente (máximo 50%).

**Estado:** hoy solo informa en el mail. **Pendiente:** si falla, que se corrija solo o no se mande.

## Paso 13 · Mail para aprobar (Issue de GitHub)

Incluye:
- Título.
- Link al video.
- Portada.
- Nota original.
- Tabla de chequeos.
- Guion de nuestros tramos.

Se responde **ok** / **cambios: …** / **descartar: motivo**. Solo con ok se sube.

**Pendiente:** la subida a YouTube con el ok.

---

## Lo que falta (en orden de prioridad)

1. **Paso 0:** lista de temas por mail y que el dueño elija (sin eso no se arma nada).
2. **Elección de tramos estable:** en las pruebas varía de corrida a corrida (a veces descarta tramos de Majul o deja pasar a un panelista).
3. **Largo mínimo del guion:** nuestra voz tiene que durar más que el referente.
4. **Control que corrige o frena** en vez de solo avisar.
5. **Cierre** con la animación del logo; **karaoke** con los tiempos de Whisper.
6. **Reel** vertical.
7. **Subida a YouTube** con el ok.
