# Vara Libertaria · fábrica de reels autónoma

## 🎯 Objetivo del canal (leer antes de tocar cualquier cosa)

> Fijado por el dueño el 12/12/2026. Todo cambio al sistema se evalúa contra esto.

**Máximas visualizaciones para la mejor monetización.**

1. **Partidario, no informativo.** Cada reel toma partido, tiene chicana y un remate. Nada de tono de agencia.
2. **Que el rival salte.** Tocar la fibra sensible del opositor (lo que lo indigna en los comentarios de sus canales) para que tenga que contestar, y darle a los nuestros algo para compartir. La reacción la provoca el contenido; nunca se pide "comentá/compartí".
3. **Actualidad.** Los temas salen de lo que se dice hoy en radio, TV y YouTube (`fx/escucha.py`, `vl/termometro.py`).
4. **A la chicana del rival se le contesta con datos verificados**: en qué quedó la causa, qué dice el INDEC (`fx/rebatir.py`).
5. **Aprender de los referentes**: estructuras comprobadas, chicanas de nuestro lado como modelo de tono y lo que hace comentar (`fx/biblioteca.py`, `vl/estudio.py`, `vl/pulso.py`).
6. **Las correcciones del dueño son reglas para siempre** (`aprender:` y los motivos de `descartar:` → `datos/lecciones.json`).
7. **Límites que cuidan el alcance**: datos verdaderos, sin insultos, sin pedir interacción. Romperlos baja el alcance, corta la monetización y expone a denuncias.

El texto que recibe la IA está en `fx/guionista.py` → `OBJETIVO_ES`.

Cada día recorre los diarios, elige la noticia más caliente, escribe un guion irónico **con datos verificados**, le pone voz, lo anima,
lo publica en Instagram, Facebook (y YouTube Shorts si lo activás), mide cómo le fue y **aprende**. Corre gratis en GitHub Actions,
con la misma base que el sistema de NexSal (que ya sabés que funciona).

## ⚠️ Antes de empezar: lo que te puede costar plata o alcance

> **1. Minutos de GitHub.** Este sistema usa unos **1.100 minutos por mes**. Si lo ponés en la **misma cuenta** que NexSal Reels
> (unos 600) y los dos repositorios son **privados**, te acercás al límite gratis de 2.000. **Solución: creá este repositorio como
> público** (los repositorios públicos tienen minutos ilimitados gratis; las claves quedan igual de protegidas en "Secrets").
> Si preferís privado, poné `"frecuencia": {"inicial": 2 ...}`. Dejá el límite de gasto de GitHub en $0 (viene así) y nunca te cobra.
>
> **2. Gemini (la IA que escribe).** Usá **solo el plan gratis**: **no vincules una tarjeta** al proyecto de Google AI Studio, porque
> ahí sí empieza a cobrar. En el plan gratis Google puede usar los textos para mejorar sus productos (son noticias públicas, no hay problema).
>
> **3. No promociones ("impulsar") estos reels sin autorización.** En Meta, los anuncios sobre política o temas sociales exigen
> verificar identidad y el aviso "Pagado por". Sin eso te los rechazan y pueden restringir la cuenta publicitaria.
>
> **4. Lo que baja el alcance o la monetización:** pedir "comentá / dale like / compartí" (Meta lo castiga como *engagement bait*),
> insultos o discurso de odio, y datos falsos. El sistema ya lo evita solo: verifica cada número y cada cita contra la noticia y
> bloquea insultos. **No le saques esas protecciones**: además de alcance, te cuidan de una denuncia por injurias.
>
> **5. Revisá los primeros reels.** Arranca en modo `silencio`: si no respondés en 50 minutos, sale solo. La primera semana mirá cada aviso.

## Qué hace cada día (hora argentina)

| Hora | Qué pasa |
|---|---|
| 06:40 · 10:40 · 15:40 · 18:40 | **Radar**: lee Google Noticias (todos los diarios) + Infobae, La Nación, Clarín, Perfil, Ámbito, El Cronista, La Gaceta, Página 12 y La Derecha Diario. Une las notas del mismo tema y puntúa: frescura, cuántos diarios la cubren, qué tan polémica es, qué temas vienen rindiendo y el **termómetro** (abajo). |
| (con el radar) | **Termómetro**: lee los últimos videos de canales de YouTube afines (Agarrá la Pala, Carajo, Neura, La Derecha Diario TV) y opositores (Gelatina, Blender, C5N), y las búsquedas en tendencia de Google Argentina. Sube el puntaje de las noticias de las que más se habla y le da ideas de ángulo a la IA. Los datos siempre salen de los diarios. |
| 07:15 · 11:45 · 14:45 · 17:15 · 20:15 | **Producir**: la IA elige la noticia y escribe el guion → el verificador lo revisa → voz → animación → te llega un aviso al celular con el video, el guion y el link de la nota. |
| 08:30 · 13:00 · 16:00 · 18:30 · 21:30 | **Publicar** en Instagram y Facebook (y YouTube). Un reel que no salió a tiempo se descarta solo: noticia vieja no sirve. |
| 10:30 · 20:00 | **Placas**: imágenes propias tipo encuesta ("¿A o B?", un dato gigante, antes/ahora o el titular con una pregunta que divide). Diseño propio y datos verificados: copiar publicaciones de otros hace que Meta corte la monetización. Se aprueban igual que los reels. |
| 03:13 | **Medir y aprender**: lee las métricas de cada reel a las 24 h, 72 h y 7 días. |

## Cómo retiene (lo que hay dentro de cada video)

- **Primer cuadro con el gancho gigante** y un cartel ("ÚLTIMO MOMENTO", "OJO CON ESTO"): nadie ve una pantalla vacía.
- **Subtítulos karaoke**: la palabra que se dice se ilumina (sincronizada con la voz palabra por palabra).
- **Barra de progreso arriba** (la gente termina lo que ve avanzar), **cortes con flash y zoom** cada 3-6 segundos, **efectos de sonido** propios (whoosh, golpe, pop: sin derechos de autor).
- **Escenas animadas**: titular de diario con marcador, número que cuenta hacia arriba, "VS" comparativo, lista con tildes, sello irónico que cae con temblor, pregunta final que rebota.
- **Final que conecta con el principio** para que lo vuelvan a mirar, y **pregunta que divide** (sin pedir comentarios) para que los que piensan distinto respondan.
- 4 estilos visuales (león amarillo, diario, neón, pizarra) y 2 voces argentinas (Tomás y Elena): el sistema aprende cuál rinde más.

## Cómo aprende y mejora

- Prueba distintos **formatos**, **estructuras**, **ganchos**, **duraciones**, **horarios** y **dónde va la cita**, y usa cada vez más lo que funciona (muestreo de Thompson, `vl/aprender.py`).
- **Puntaje de cada reel** (comparado con los últimos 60): alcance 25 % · compartidos 18 % · no lo pasaron de largo 15 % · % del video visto 15 % · comentarios 15 % · segundos vistos 5 % · me gusta y guardados 7 %, más un extra cuando comentan opositores. **Facebook, la red que paga, cuenta 1,5 veces** lo de Instagram. El detalle está en `vl/aprender.py`.
- **El jefe de contenido** elige entre 6 ideas con una fórmula que premia frenar el dedo y el **filo partidario** (×3 cada uno). Una idea tibia (filo menor a 6) se descarta.
- **Tus correcciones son reglas para siempre** (`datos/lecciones.json`): `aprender: …` (aunque el reel salga igual) y el motivo de cada `descartar: …`. Escribilo como te salga: apenas entra algo nuevo, la IA reescribe toda la lista en limpio (`vl/lecciones.py` → `ordenar`): convierte cada queja en regla general, une las repetidas sin perder detalles y, si te contradecís, gana lo último que dijiste. Antes de guardar verifica que no se perdió ninguna lección tuya (si no, deja la lista como estaba) y guarda las versiones anteriores. Tope: 25 reglas.
- **Lo que aprende de los números se aplica solo (domingo 20:00)**: la IA compara los mejores y los peores reels de la semana (sin mezclar reels de prueba) y guarda reglas con al menos 2 reels de evidencia; borra las suyas que la semana desmintió (`vl/revision.py`). Nunca toca tus lecciones y nunca las contradice: el aviso es solo informativo, no hay que responder.
- **Un descarte no deja el horario vacío**: si descartás con poco margen, la red de seguridad produce el reemplazo en el acto (`vl/agenda.py`).
- **A la chicana del rival se le contesta con datos**: con cada radar se buscan en Google Noticias los hechos que la rebaten, y el aviso te muestra de dónde sale cada dato (`fx/rebatir.py`).
- Arranca con 3 reels por día (21:30, 13:00 y 08:30, repartidos en el día) y cada 14 días ajusta entre 2 y 5 según el alcance. Todo lo aprendido queda en castellano en `datos/RESUMEN.md`.

## Fotos e imágenes

Subí fotos a la carpeta `fotos/` del repositorio, con o sin fondo. El sistema les saca el fondo solo a personas y objetos
y las anima como stickers; los lugares van de fondo con zoom. El nombre del archivo dice qué es
(`milei-sonriendo.jpg`, `kicillof-enojado.jpg`, `casa-rosada.jpg`). Aprende si los reels rinden más con imágenes o sin.
Usá fotos tuyas o que tengas derecho a usar.

## Voz

Usa la **voz actuada de Google** (Gemini TTS, gratis con unas 10 grabaciones por día: cada reel se graba de una vez):
lee con ironía, pausas y remates, en rioplatense. Si se agota el cupo del día, usa la voz de Microsoft con
entonación distinta para cada tipo de frase. Los nombres se pronuncian bien: Miléi, Kicilóf, Búlrich, Índec.

## Duración y ganancias (reglas vigentes a diciembre de 2026)

- **Facebook es la red que paga** (Content Monetization, por invitación: se pide desde el Panel profesional). Paga por vistas
  calificadas y tiempo visto de reels, y también por fotos (las placas) y textos. Por eso el aprendizaje le da más peso a
  Facebook que a Instagram (`config.json → aprender_plataformas.facebook`, 1.5 por defecto) y cada reel se publica en Facebook
  aunque Instagram falle.
- `corto` (20-30 s) y `medio` (31-48 s): los que más se terminan de ver en Instagram → crecimiento de seguidores.
- `largo` (61-80 s) y `extendido` (90-120 s): más segundos vistos por persona = más pago en Facebook, si la gente los mira.
  El sistema arranca dándoles ventaja y aprende cuál conviene.
- **YouTube** (programa de socios: 1.000 suscriptores + 10 millones de vistas de Shorts en 90 días, o 4.000 horas de videos largos)
  está **desactivado** en este repositorio (`config.json → youtube.activo`). Es la segunda fuente de ingresos posible y la que
  más recomienda política a quien no te sigue: conviene activarlo (ver "YouTube Shorts" abajo).
- **TikTok:** el programa que paga (Creator Rewards, videos de más de 1 minuto) **no está disponible para cuentas de Argentina**.
  TikTok sirve para crecer y llevar gente a Facebook y YouTube, no para cobrar. No permite publicar automático sin aprobación de
  su API: bajá el video desde el aviso de GitHub y subilo a mano.
- **Instagram** acepta como máximo **5 hashtags** por reel o publicación: el sistema recorta solo los que sobran.
- Meta y YouTube **no pagan (y recomiendan menos) el contenido repetitivo o "de plantilla"**. Por eso el sistema nunca publica
  un reel o una placa de plantilla en producción, varía tono, gancho, estilo visual y voz, y los clips ajenos siempre van con
  respuesta propia más larga que el clip. Mantené esas protecciones.

## Instalación (una vez, unos 30 minutos)

1. **Página e Instagram.** Instagram de Vara Libertaria como cuenta **profesional**, vinculado a una **página de Facebook**.
2. **App de Meta.** En developers.facebook.com creá una app (tipo Empresa) igual que la de NexSal, con los permisos
   `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`, `pages_show_list`, `pages_read_engagement`,
   `pages_manage_posts`, y para responder comentarios `instagram_manage_comments`, `pages_read_user_content` y `pages_manage_engagement`. Generá el token en el Explorador de la API Graph, extendelo en el Depurador de token. Anotá el
   **ID de la página** y el **ID de Instagram** y ponelos en `config.json` → `meta`.
3. **Clave gratis de Gemini.** En aistudio.google.com → **Get API key** → **Create API key**. **No actives facturación.**
4. **Repositorio.** En GitHub creá `vara-libertaria` (**público**, ver ⚠️1). Subí todo el contenido de esta carpeta
   (`vl`, `motor`, `datos`, `musica`, `INSTALAR` y los archivos sueltos). Para el reloj: **Add file → Create new file** →
   nombre `.github/workflows/vara.yml` → pegá el contenido de `INSTALAR\vara.yml` → **Commit**.
5. **Secrets** (Settings → Secrets and variables → Actions → New repository secret):
   `GEMINI_API_KEY`, `META_APP_SECRET`, `META_USER_TOKEN`.
6. **Música** (opcional): copiá a `musica/` los mp3 de `F:\NexSal\Reels\sistema\musica` o bajá otros "sin atribución" de la Biblioteca de audio de YouTube.
7. **Avisos al celular:** app GitHub → el repositorio → **Watch → All activity**.
8. **Probar:** Actions → Vara Libertaria → Run workflow → `diagnostico` (tiene que terminar en ✅). Después `producir-ahora`:
   en ~6 minutos te llega el primer reel. Respondé `ahora` y corré `publicar`.

### YouTube Shorts (opcional)
> ⚠️ **YouTube deja en PRIVADO los videos subidos por programas que no pasaron su auditoría.** La auditoría es gratis:
> se pide con el formulario *YouTube API Services - Audit and Quota Extension Form*, con el número del proyecto de Google Cloud
> (paso 1). Pedila primero y activá YouTube cuando esté aprobada. Si igual lo activás antes, el sistema detecta el bloqueo,
> deja de subir y te avisa: no te llena el canal de videos ocultos.

1. console.cloud.google.com → proyecto nuevo → habilitá **YouTube Data API v3** → **Pantalla de consentimiento** (Externo) y
   **publicala** ("En producción"; si queda "En prueba", el permiso vence cada 7 días) → **Credenciales → ID de cliente OAuth → App de escritorio**.
2. En tu PC, dentro de esta carpeta: `python -m vl.youtube_token TU_CLIENT_ID TU_CLIENT_SECRET` → aceptá con la cuenta del canal.
3. Secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. En `config.json` → `"youtube": {"activo": true}`.

## Respuestas a comentarios (6 veces por día)

Contesta con educación e ironía suave, y siempre termina con una pregunta concreta para que el que comentó vuelva a escribir.
Prioriza los comentarios con más "me gusta". **No contesta** insultos, amenazas, spam ni odio. A una misma persona le sigue la charla
2 veces como máximo; además tiene un tope de 6 respuestas por reel y 30 por día, con pausas entre una y otra.
Cada respuesta pasa por el verificador (sin insultos, sin datos inventados, con pregunta).
**Arranca en ENSAYO:** no publica nada y te muestra en un aviso de GitHub lo que habría respondido. Cuando te convenza,
cambiá `"ensayo": false` en `config.json → respuestas`.

## Cómo aprobar desde el celular

En el aviso: mirá el video y **revisá que el dato sea correcto**. Respondé `publicar`, `ahora` o `descartar: motivo`.
Modos (`config.json → aprobacion.modo`): `aprobar` (nada sale sin tu OK) · `silencio` (sale solo si no respondés en 50 min) · `automatico`.
Para frenar todo: `"pausado": true`.

## Probar en tu PC sin publicar nada

```
pip install -r requirements.txt     (y tener ffmpeg instalado: winget install ffmpeg)
python -m vl.noticias          (muestra las noticias más calientes de ahora)
python -m vl.producir prueba   (arma un reel de ejemplo en la carpeta salida)
```
En Windows, si el render no encuentra Chrome: `set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe`.

## Si algo falla
El sistema abre un aviso en GitHub con el detalle. Lo más común: Meta invalida el token (por ejemplo, si cambiás la contraseña de
Facebook) → generá uno nuevo y pegalo en `META_USER_TOKEN`. Si un diario cambia su RSS, el radar lo marca con ✗ en el diagnóstico
y sigue con los demás (Google Noticias cubre a todos igual).
