# Deshacer lo de barrio-casas

- **El corte (23-dic, 15:58).** `mundo\haz_teselas.py` se partió en cuatro: `piezas.py`, `casas.py`, `tapias.py` y lo que quedó. El de antes está en `casas\antes\haz_teselas.py`: cópialo encima de `mundo\haz_teselas.py` y borra los otros tres. `casas\antes\` guarda también `moldes.py` y `haz_frentes.py` de ese momento.
- **Primera puesta (17:12).** `pon.py` cambió en `mundo\` casas, tapias, moldes y haz_frentes, y añadió `fachadas.py`. Los de antes están en `casas\antes\1712\`: cópialos a `mundo\`. Aquel `casas.py` no importa `fachadas`, pero no lo borres: `haz_teselas.py` mira la fecha de `fachadas.py` y de `torres.py`, y sin ellos se para.
- **Segunda puesta (17:46), la del mapa final.** Cambió piezas, fachadas, casas y tapias, y añadió `torres.py`. Los de antes están en `casas\antes\1746\`: cópialos a `mundo\`.
- En los dos casos hay que rehacer las teselas después: `mundo\haz_teselas.py`, unos tres minutos las 50.
- `casas\taller\tapias.py` lleva una línea de más que no está en `mundo\` (la de `sin_vecino`).
