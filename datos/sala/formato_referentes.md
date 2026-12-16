# FORMATO "REFERENTES" — Vara Libertaria (definido 16/12/2026 con el dueño)

> Regla madre: **el sistema funciona solo**. Ningún paso depende de una persona ni de un chat.
> El dueño solo: (1) elige el tema de una lista que le llega por mail y (2) aprueba o pide cambios del video terminado, también por mail.
> Este documento es la especificación. El primer video hecho con este formato (nota de Majul, LN+ 14/12) se armó a mano
> para probarlo; las herramientas quedaron en `tools/montaje_referente/` y lo que falta automatizar está marcado **PENDIENTE**.

---

## 1. El formato

Tomamos una nota de un **periodista referente** (aliado) y la contamos entera, en orden, alternando:

| Tramo | Qué se ve | Qué se oye |
|---|---|---|
| **REFERENTE** | Solo el periodista principal, ponchado (recortado a él). Nunca panelistas. | Su audio original, en cortes limpios (nunca frases a la mitad). |
| **NUESTRO** | Imágenes y videos relacionados con lo que decimos, con movimiento y encuadres propios. | Voz en off (Fenrir) con contexto, dato con fuente y chicana, en 2–3 líneas. |

- **Sin panelistas** (editorial o monólogo): referente presenta → nosotros contexto → referente → nosotros… hasta que termina el tema.
- **Con panelistas** (como Majul): lo que dicen panelistas, invitados o clips lo **contamos nosotros**; solo vuelve a verse el referente cuando él habla.
- **Cierre**: remate corto nuestro + **solo la animación del logo**. NUNCA decir "Vara Libertaria", "suscribite" ni CTA hablado.

## 2. Reglas (todas obligatorias)

**Referente**
- Solo el conductor principal en pantalla. Si comparte cuadro con panelistas, se recorta a él. Si sale chico (pantalla partida), va en **recuadro** con borde amarillo sobre fondo desenfocado, no estirado.
- Nada encima de su cabeza (no poner "LUIS MAJUL · LN+").
- Se usa siempre la versión de **mayor calidad**: muchos canales suben la nota recortada aparte en 1080p (ej. LA NACION) aunque el programa completo esté en 720p.
- Quitar zócalos y graphs del canal (recortar el tercio inferior).

**Tramos nuestros**
- La imagen acompaña **la frase que se está diciendo** (varios planos cortos por tramo, 2–4 s cada uno).
- Material del programa (ej. los afiches): sí, pero **con movimiento y encuadre propio** (paneo, acercamiento, apertura). Nunca el plano tal cual lo mostró el canal.
- Cada persona tiene que ser **la correcta** (ver §5). Caras completas y bien encuadradas.
- Oposición en **gris**; Milei, oficialismo y datos en **color**.
- **Placa de "quién es"** cuando aparece un personaje nuevo (cargo + fuente).
- Las placas **nunca tapan una cara**: van al costado (la persona se encuadra del otro lado) o sobre planos sin caras.
- Datos con **fuente** y **vigentes** (ver §6).
- Tono serio, sin chicana, cuando el tema son víctimas de delitos. Sin nombres de víctimas. Menores: nunca la cara.

**Audio y subtítulos**
- Subtítulos **karaoke** (cada palabra se pinta de amarillo cuando se dice), letra grande.
- La voz en off nunca se corta y **no tiene ruido al final** (ver §6, ráfaga de Gemini).
- Música baja **solo** debajo de nuestra voz.

**Monetización**
- El referente no debe pasar el **50% del video**. Nuestros tramos aportan algo concreto (dato, fuente, contexto, remate), no repiten.

## 3. Referentes (fotos en `fotos/referentes/`, confirmadas por el dueño 16/12)

| Referente | Dónde (último dato encontrado) | Estado |
|---|---|---|
| Luis Majul | LN+ "Majul a las 20" (lun–vie 20 h) y "La Cornisa" (sábados). Radio El Observador 107.9 | confirmado 14/12 |
| Esteban Trebucq | LN+ "Una batalla tras otra", 21:30–23, con panel | confirmado 14/12 |
| Alejandro Fantino | Neura (streaming/radio) y "Multiverso Fantino" en Telemax 20–22 | horario en Neura a confirmar |
| Jonatan Viale | TN "¿La ves?" 20–21:30 | dato de feb 2026, a confirmar |
| Eduardo Feinmann | A24 Noticiero 18–20; Radio Mitre "Alguien tiene que decirlo" (mañana) | A24 confirmado nov 2026 |
| Pablo Rossi | A24, 20 h | dato de feb 2026, a confirmar |
| Antonio Laje | A24, mañana (6 h) | dato de 2025, a confirmar |

**Ojo:** Trebucq y Luis Gasulla (panelista de Majul) son pelados. La cara sola no alcanza: usar también el programa y la posición en pantalla (§5).

## 4. Circuito automático (de punta a punta)

| # | Paso | Dónde corre | Cómo | Estado |
|---|---|---|---|---|
| 1 | **Radar de temas** | GitHub Actions | API oficial de YouTube sobre los canales de los referentes (LA NACION, A24, TN, Neura…) + Agarrá la Pala como termómetro (vistas/hora). Prioriza **recortes subidos por el canal** (ya cortados por tema, mejor calidad). | PENDIENTE (hoy el radar mira RSS + referentes del nicho) |
| 2 | **Lista de temas por mail** | Actions → Issue de GitHub (llega como mail) | Tabla: tema, referente, si ya lo hizo Agarrá la Pala y con cuántas vistas/hora, puntaje 1–10. El dueño responde con el número. | PENDIENTE |
| 3 | **Descarga** | Notebook (ayudante) | yt-dlp + **Deno** (YouTube lo exige desde dic 2026). Mejor calidad disponible, solo el tramo. | Probado a mano (`tools/montaje_referente/notebook/`). PENDIENTE integrarlo al ayudante. |
| 4 | **Mapa de la nota** (quién habla y cuándo) | Actions | Whisper con tiempos por palabra + cambio de voz + reconocimiento de caras con `fotos/referentes/` + programa/posición. Salida: lista de tramos `referente / panelista / clip / otro` con tiempos y recorte del referente. Verificación con Gemini mirando una hoja de cuadros. | PENDIENTE (lo más importante) |
| 5 | **Guion de los tramos nuestros** | Actions (sala de guionistas) | Paráfrasis de panelistas/clips, contexto, dato con fuente, placa "quién es", remate. Chequeo de vigencia de datos. | PENDIENTE adaptar la sala a este formato |
| 6 | **Voz** | Actions | Gemini TTS, voz Fenrir (`fx/voz.py`) + recorte de la ráfaga final (`tools/montaje_referente/limpiar_voz.py`). | Recorte probado; PENDIENTE integrarlo a `fx/voz.py` |
| 7 | **Montaje** | Actions | `tools/montaje_referente/montar.py` (ponchado, recuadro, planos con movimiento, placas al costado, gris/color, karaoke, logo, música). Con Whisper el karaoke sale exacto (`karaoke.py` hoy estima por pausas). | Probado a mano. PENDIENTE: recorte automático por cara, cierre con la animación del logo, karaoke con Whisper. |
| 8 | **Control automático** | Actions | Hoja de cuadros revisada por IA: cara equivocada, panelista colado, zócalo, placa sobre una cara, referente > 50%. Si falla, se corrige o se descarta; no llega al dueño. | PENDIENTE |
| 9 | **Aprobación** | Issue de GitHub (mail) | Video largo + Reel + portada. El dueño responde `ok` / `descartar: motivo` / cambios. Solo con `ok` se sube. | Existe (`fx/aprobacion.py`) |

## 5. Cómo saber quién habla (lecciones del primer video)

En la nota de Majul se cometieron dos errores al identificar a mano:
- El contexto de los afiches lo contó **Luis Gasulla**, no Majul (voz en off sobre imágenes de los carteles).
- "Es una estupidez… vocero de la campaña" lo dijo el senador **Agustín Coto**, no Majul.

Por eso el mapa de la nota debe combinar: transcripción con tiempos, cambio de voz, cara (fotos de referentes), **quién está en cámara en ese momento** y frases de pase ("¿no, Cris?", "Gustavo Carabajal…", "¿Me explicás, Damián?"). Si el referente no está en cámara, ese tramo es nuestro.

## 6. Errores ya cometidos (no repetir)

- **Toma equivocada:** `tomas_hd/kicillof__riendo-o6c33a9.mp4` NO es Kicillof (son dos mujeres, con subtítulos de otro video). Borrarla o corregirla.
- **Foto vieja:** `fotos/_auto/auto-luis-majul.jpg` es de hace años (pelo negro). Usar `fotos/referentes/luis-majul.jpg`.
- **Dato vencido:** el fallo de YPF por US$16.100 M **fue revocado** (Cámara de Nueva York, marzo 2026). No usarlo como "dato malo" de Kicillof. Todo dato se verifica antes de grabar.
- **Ráfaga de Gemini TTS:** cada toma termina con ~0,2 s de ruido que sube (77→85 dB). Se recorta siempre.
- **`tomas/toma-*.jpg` son hojas de 48 cuadros** (6×8, 640×360 cada uno), no fotos. Hay que elegir un cuadro donde la cara esté completa.
- **Panel colado:** los planos del programa se eligen dentro del rango donde se ve lo que corresponde (ej. los afiches terminaban 1 s antes de volver al estudio).
- **CTA hablado:** no va. El cierre es solo la animación del logo.

## 7. Ejemplo completo

`tools/montaje_referente/ejemplo_majul_1412/`: guion por bloques (`hacer_guion.py` → `guion.json`), textos de la voz (`voz_majul_1412.py`) y cuadros usados. Video resultante: "Axel no es candidato" (2:30), versión v4 aprobada en líneas generales por el dueño el 16/12 con estos cambios ya incorporados a las reglas.
