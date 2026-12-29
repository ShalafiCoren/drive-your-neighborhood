# Cuaderno del mapa: cómo se repite todo

Qué es cada capa y su formato: `..\datos\FORMATO.md`. Lo privado y las normas: `..\PLAN.md`. Aquí, en qué orden se hace y con qué orden.
Todo con el Python de `requirements.txt`, desde la carpeta del proyecto:

    export OPENBLAS_NUM_THREADS=2
    python -I guiones/x.py …

Nada pasa de 1 GB. Lo largo, con `nohup … > registros/x.txt &`. A los servidores, solo cuadros enteros de 1 km o más, uno por segundo.

## 1. Bajar (una vez; está todo en `bajado\`)
| qué | cómo | queda en |
|---|---|---|
| OpenStreetMap | `baja_osm.py r1` y `r3`, luego `lee_osm.py` | `limpio\osm.pkl` |
| Catastro: casas, fincas, direcciones | `baja_catastro.py "SAN JAVIER" "SAN PEDRO DEL PINATAR"` y `--03 "PILAR DE LA HORADADA"`, luego `lee_catastro.py 30035 30036` | `limpio\catastro.pkl`, `catastro_03.pkl` |
| Foto aérea de junio de 2025 (IGN) | `baja_orto.py E0 N0 E1 N1 lado píxeles carpeta` | `pnoa500` (centro), `pnoa1000`, `pnoa_lejos_1km` |
| Láser y alturas | hecho por un ayudante; peticiones en `lidar\peticiones.tsv` | `lidar\listo`: suelo de 2023 a 0,5 y 1 m, nube de 2016 (3 × 3 km), alturas de casas del IGN (9 × 9 km) |

El láser del CNIG de 2023 (nube de puntos) pide un captcha: lo baja una persona o no se baja. Lista en `lidar\listo\lista_cnig_a_mano.txt`.

## 2. El centro, 50 teselas (`-2 -5 5 1`)
1. Encajar la foto con el Catastro: `encaje.py`, `tapia_en_foto.py --ajusta`, `amplia_campo.py`. El marco es el del Catastro y no se toca.
2. Alturas: `terreno.py -2 -5 5 1`, `tejados.py x0 y0 x1 y1`.
3. Medir en la foto: `bandas.py`, `bordes.py`, `muros.py`, `coches.py`, `ajusta_bordes.py`, `funde_bordes.py`.
4. Lo leído a ojo ya está escrito y no hay que repetirlo: `retoques.json`, `manual.json`, `avenida_mano.py`, `playa.py`, `coches_mirados.json`, `arboles_ojo.json`, `leido\`.
5. Escribir: `escribe.py -2 -5 5 1`, `parcelas.py -2 -5 5 1`, `marcas.py -2 -5 1 1` y `marcas.py 2 -5 5 1`, `especies.py escribe`, `mar.py`, `lugares.py`.
6. Rematar, siempre en este orden: `cose_terreno.py`, `red_al_medio.py`, `base_aerea.py`.

**Después de tocar `retoques.json` o el código de las calles** (unos 3 minutos):

    CALLES_CONFIA=1 python -I guiones/escribe.py -2 -5 5 1 calzadas,aceras,bordillos,edificios,red
    … parcelas.py -2 -5 5 1 ; marcas.py (las dos) ; red_al_medio.py ; base_aerea.py

Para unas pocas teselas: `una_tesela.py i,j …` (con el mapa entero delante, para que casen con las de al lado).

## 3. Las coronas, hasta 9 × 9 km (`datos\corona\`)
`corona_todo.py k` hace la corona 1, 2 o 3 entera: calles, marcas, suelo, parcelas, casas, base e índice. La 3, con 558 teselas, tardó 29 minutos.
- Puentes: `corona_puentes.py`, una vez, después de las calles.
- Suelos y agua: `..\guiones-corona\suelos_*`, nueve pasos en `..\datos\corona\LEEME_suelos.txt` (13 minutos).
- Árboles y huertos: `..\guiones-corona\arboles_*`, seis pasos en `..\datos\corona\LEEME_arboles.txt`. Cuidado: no lanzar `arboles_escribe.py` sin repetir antes entero el paso 3.
- **Al final de cualquier cambio: `base_aerea.py` y `corona_indice.py`.** Los suelos y los árboles vuelven a escribir dentro de la base si no se pasa después.

El fondo, de ahí al horizonte: `lejos.py` y `horizonte.py`.

## 4. Mirar que está bien
- `parejas.py`: la foto y el mismo sitio dibujado con los datos, para quien no lo ha hecho. `pinta_datos.py`: los datos encima de la foto.
- `cose_terreno.py --mide`: escalones entre teselas. `base_aerea.py --mira`: qué queda dentro de la base (todo a 0). `red_al_medio.py --mira`: ejes fuera de su calzada.

## 5. La prueba de privacidad de la web
    python -I guiones/secretos/mira_secretos.py <carpeta o zip>           0 = limpia · 1 = lleva algo · 2 = no ha podido mirarla
    … <carpeta o zip> --prueba                                                               su control: 56 cosas metidas a propósito
    … <zip> --desde <otro zip que ya salió limpio>                                            solo lo que cambia: segundos en vez de 4 minutos

Busca referencias catastrales, calles con número, números de OpenStreetMap, las coordenadas de verdad y la salida de aquí, en textos, tablas y notas de las fotos.
Saca los secretos de estos datos cada vez; los guarda en `bajado\limpio\secretos.pkl` y no los enseña. Un secreto suelto de 4 bytes entre miles de números no se distingue del azar: hacen falta unos cuantos.

## 6. Lo que queda por arreglar
**Calles del centro más estrechas que el coche** (lista entera en `..\mundo\fallos.json`): San Ginés en (696, -1215), 25 m con 1,8 m; de (67, -730) a (108, -670); (-304, 282); (878, -18); (874, -25); (-405, 270); (-26, -768).

**Sin rayas:** la avenida grande de (318, -952) a (562, -1229). Salían torcidas y las quité: son dos calzadas rectas con una mediana alta en medio.

**De la revisión a ciegas del centro** (14 parejas):
- Tapias y aceras: acera corta en (19, -300); tapia corrida 1 m en (37, -302); faltan las dos en (246, -229); tapia adelantada en (281, -112); acera dudosa en (331, -361).
- Calzada: camino ancho de más en (144, -150); tierra en el cruce de (108, -175) y acera en (120, -164); carretera corrida 3,5 m en (440, -197); asfalto corto en (278, -103); explanadas grises en (156, -229); camino claro en (94, -249).
- Isletas rayadas que salen macizas: (208, -250), (322, -339), (325, -350). Rayados de esquina que faltan: (-31, -273), (-21, -272), (-51, -303). Banda de rayas en (318, -327).
- Casas de 1 a 5 m cortas: (67, -440), (242, -414), (68, -198), (212, -191). Dos bloques blancos separados de más: (240, -264), (304, -328). Caseta en (-46, -304), otra con suelo enlosado en (189, -246) y una construcción roja en (292, -139).
- Dos palmeras que faltan: (108, -202) y (113, -207). La marquesina del aparcamiento de (75, -300) está en `..\datos\calles\aparcamiento_residencia.json`.

**Visto a pie de calle y sin poner:**
- Tabarca: acera oeste gris de tacos de 40 cm, `#b9b1a6`, 1,4 m; este, baldosa rosada, `#cbb6a8`, 1,7 m; bordillo de 15 × 13 cm, `#aca295`; calzada de 6,95 m.
- Menores, solo por la aérea: oeste gris de 1,6 m, este rosada de 1,5 m, calzada de 7,2 m.
- La avenida que baja de la rotonda al mar: acera de cuadros gris y crema a los dos lados, medio metro de tierra entre la acera y el bordillo, y raya amarilla pálida pegada al bordillo.
- Rotonda de (501, -527): corona de baldosa roja, jardín y fuente. Franja de aparcar de (948, -525) a (980, -560). En la playa, (1331, -571), son tres rayas y salen cuatro.

**De la revisión a ciegas de las coronas** (16 parejas; entera, con el sitio de cada cosa en metros, en `..\comprobar\ciega2\revision.txt`). Lo que se repite:
1. Calles estrechas de más, de 1,5 a 3 m (en 8 de 16): la fila de coches aparcados sale como acera. Lo mismo con los aparcamientos: salen acera o tierra.
2. Caminos de campo: faltan (5 parejas), van corridos de 3 a 10 m (3) o a media anchura (3), y hay uno inventado, en (-3483, -4998).
3. Trazado: bordes que ondulan o entran frente a las bocacalles; la carretera de la costa hace eses de 2 m cada 47 m (pareja 9, desde (2672, 1291)); se pierden el paseo central de (-1813, -2253) y la minirrotonda de (-2450, -1451); casi no hay pasos de peatones donde OpenStreetMap no los dice.
4. Suelos: invernaderos que se juntan, se alargan o sobran (parejas 3, 12, 13, 15 y 16).
5. Calles cortadas: una casa encima de la carretera en (-259, 827), un ramal que falta en (-17, 877), dos fondos de saco sin plazoleta en (1173, 228) y un callejón tapado en (-2412, -1412). En (1663, 1206) la calzada pasa por encima de una placita.
El agua «rosa» de la revisión es solo el color con que `parejas.py` pinta las salinas.

**Coronas, además:** 15 «edificios» son balsas (`..\comprobar\suelos\edificios_que_son_balsas.json`). En la 3, 160 huertos van con árboles sueltos y no en filas. Sin mirar trozo a trozo: el oeste, el sur, el noreste, las salinas, el puerto y la punta de La Manga. Nadie ha comprobado las especies.

**Un paso a medias:** repetir `cose_terreno.py` cuando nadie lea `bajado\limpio\terreno_2m_9km_calles.npy`. Las teselas están bien; falta guardar ese mapa.

## 7. Trampas
- `CALLES_CONFIA=1` usa lo ya medido aunque haya cambiado el código: solo si el cambio no toca lo medido en la foto.
- `escribe.py` sin `CALLES_CONFIA` vuelve a medir las 50 teselas y tarda mucho más.
- La foto del IGN está borrosa en la base aérea. Ahí mandan `suelos` y `base.json`.
- El terreno bajo el mar baja 3 cm por metro: un escalón grande junto a la orilla suele ser el fondo, no un fallo.
