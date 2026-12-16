# Montaje "Referentes"

Herramientas del formato descrito en `datos/sala/formato_referentes.md`.

| Archivo | Qué hace |
|---|---|
| `montar.py` | Arma el video desde un `guion.json`: tramos del referente (recorte o recuadro), tramos nuestros (voz + planos con movimiento, placas, sellos), gris/color, karaoke (.ass), logo y música. |
| `karaoke.py` | Tiempos por palabra estimados con las pausas del audio (reemplazar por Whisper cuando corra en Actions) y archivo .ass con `\kf`. |
| `limpiar_voz.py` | Recorta la ráfaga de ruido final de cada toma de Gemini TTS. |
| `ejemplo_majul_1412/` | El primer video (nota de Majul, LN+ 14/12): guion, textos de voz y cuadros. |
| `notebook/` | .bat para la notebook: bajar la nota, bajar en 1080p, instalar Deno. |

Uso (ejemplo):

```
python3 tools/montaje_referente/limpiar_voz.py VOZ_ORIGINAL VOZ_LIMPIA
python3 tools/montaje_referente/ejemplo_majul_1412/hacer_guion.py
python3 tools/montaje_referente/montar.py majul_1412.mp4 VOZ_LIMPIA salida.mp4 \
    --guion tools/montaje_referente/ejemplo_majul_1412/guion.json --offset 870
```

Tipos de bloque en el guion: `majul`/referente (`desde`, `hasta`, `rect` o `planos`, `ventana`, `src`) y `vara` (`voz`, `visual` = lista de `mov` / `toma` / `foto` / `negro`, `placas` con `lado`, `sellos`). Los tiempos son del programa original; `--offset` es dónde arranca el archivo bajado.
