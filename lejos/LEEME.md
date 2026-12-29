# El anillo: de 1,2 a 4 km

Cuaderno de «lejos», cerrado el 23-dic-2026 a las 18:35, cuando se paró el proyecto.

Hay 948 teselas de 250 m: 9 x 9 km, de x -4000 a 5000 y de y -5000 a 4000, menos el centro. Pesan 32 MB lo que se ve y 11 MB lo que se pisa.

La web entregada el 23-dic lleva estas 948, comparadas tabla a tabla con `mundo\`.

## Repetirlo entero

Desde `tu-barrio\mundo\`, en Git Bash, con `export OPENBLAS_NUM_THREADS=1`:

    python -I haz_anillo.py --corona 1 --corona 2 --corona 3 --hilos 10     4 minutos
    python -I haz_lejos.py                                                  15 segundos

Una corona sola: `--corona 3`. Unas pocas teselas: `haz_anillo.py 10_2 -4_3`. Solo las que tocan el centro: `--corona 1 --pega`; todas menos esas: `--no-pega`. Para probar sin tocar lo bueno: `--prueba CARPETA`, que escribe en `mundo\CARPETA`.

El orden importa:

1. Datos: `datos\corona\` (y `datos\` para el centro).
2. `haz_anillo.py`: `mundo\anillo\`, `mundo\anillo_suelo\` e `indice_lejos.json`.
3. `haz_suelo.py` y `haz_cosas.py`, de física: la valla del borde, farolas, señales y coches.
4. `haz_teselas.py`, del centro: lee mi `anillo_suelo` para casar la junta.
5. `haz_lejos.py`: lo que se ve más allá de las teselas cargadas.

El guion repite lo que hay puesto: seis teselas rehechas a las 18:25 salieron iguales byte a byte. Cada fichero se cambia de golpe, así que se puede rehacer con el juego abierto. No cambies `haz_anillo.py` mientras corre: los hilos lo vuelven a leer a mitad.

## Comprobarlo

Desde esta carpeta, con `python -I`:

| orden | qué mira | tiene que dar |
|---|---|---|
| `pruebas\comprueba.py` | todo lo que no pide tarjeta, y las tres de abajo | `TODO BIEN`, en 10 o 20 s |
| `pruebas\comprueba.py --rompe` | que la prueba sabe fallar | tres `MAL` |
| `pruebas\muros_en_calle.py` | paredes y árboles dentro de una calle | 0 fachadas, 0 objetos, y nada a menos de 3 m del eje |
| `pruebas\base_vacia.py` | que en la base aérea no hay nada | `BIEN` |
| `pruebas\remates.py` | paredes que no caben en 16 bits | 0 teselas |

`node pruebas\losa.mjs mundo 0 4` lee una tesela como la lee la física y escribe sus números.

Con el juego. Antes, `source guiones/mio.sh` levanta mi estudio en el 5398; al acabar, `curl http://127.0.0.1:5398/adios`:

| orden | qué hace |
|---|---|
| `guiones\mira.py r1=203,-1258,195 m1=a:2749,220 hoja=h1` | fotos desde el asiento; `a:x,y` busca la calle más cercana y mira hacia ese punto |
| `guiones\azar.py 7` | doce sitios al azar: así se juzga sin escoger lo bonito |
| `guiones\cruces.py lista` y luego `fotos 0 98` | los 98 cruces con el centro, en hojas de doce |
| `guiones\tirones.py kmh=90 seg=60` | cuánto tarda cada imagen cruzando el anillo por la autovía |
| `guiones\plano.py SALIDA.jpg` | el plano de los 9 x 9 km; no pide el juego |

Las fotos salen en `registros\lejos\`. El coche de prueba es de física: `drive-your-tesla/test/barrio_anillo.ts`.

La versión montada en `listo\` se prueba con un Chrome nuevo: `python -I pruebas\publicada.py [version]`, con un Python que tenga Playwright. Va a cinco sitios, espera a que cargue el anillo y deja `web_<sitio>.png`.

El zip de la web guarda las tablas con otro códec, así que comparar bytes no vale. Las abre `drive-your-tesla/herramientas/paquete.mjs`.

## Dónde está cada cosa

- `mundo\haz_anillo.py`: el guion. Arriba lleva escrito el formato de los dos paquetes. Faltan ahí la tabla `sitios` (los vértices ya hechos de los sitios modelados, de 20 bytes cada uno: `modelados()`), los materiales 15 (quitamiedos) y 16 (alambre), y las opciones `--pega` y `--no-pega`.
- `drive-your-tesla/src/barrio/anillo.ts`: baja las teselas y las pinta. `anillo_nucleo.ts` las despliega en un hilo aparte. `anillo_suelo.ts` es lo que lee la física. `wgsl\anillo.wgsl` es el sombreador.
- `lejos.ts` y `wgsl\lejos.wgsl`: lo más lejano. Quita lo suyo donde hay una tesela cargada.

**Lo más frágil.** `anillo.ts` usa el suelo del centro (`wgsl\barrio.wgsl`) cambiándole diez trozos de texto. Si alguien toca esos trozos, el anillo no carga y lo dice en la consola. `comprueba.py` lo avisa antes.

## Reglas que ya están dentro del guion

- **Ninguna pared, casa, invernadero ni árbol en una calle.** A todo se le resta la calzada con 30 cm de más, también la de tierra (`vial_de`). Sin eso había 1.978 fachadas y 1.398 muros dentro de alguna calle.
- **Las calles que pasan bajo un puente** llevan un perfil seguido de punta a punta del terraplén (`bajos`). Son 28. El láser solo ve el tablero, y el coche se paraba contra él.
- **La base aérea**: valla sin puerta, llanura y pista. Dentro no hay nada, ni aquí ni en `lejos.pack`. La valla rodea las calles que van pegadas a ella por fuera.
- **Sitios modelados**: lee solo lo que haya en `sitios\hechos\`. Dentro van el molino de Quintín y seis torres de la Ribera.
- **El color de cada parcela** sale de la foto aérea, y sus filas, del rumbo de la finca del Catastro.

## Lo que falta

**Lo primero y más barato: la hierba en relieve del centro.** A la web le falta `barrio\cielo\altura.f16` (está en `mundo\cielo\`). `hierba.ts` lo pide y, si no está, se va sin avisar. Es copiarlo y mirarlo funcionando. En el anillo no hay hierba en relieve en ningún sitio: es dibujo en el suelo.

**Se conduce mal.** Lo midió física sobre las teselas de las 17:37; no está repetido sobre las finales:

- Cuatro de los 29 tableros tienen fallo: (-3873, 3473), (-3811, 3556), (-3603, 3710) y el ramal de (1766, 3119).
- Caminos de tierra con saltos de 0,2 a 0,6 m. El peor, en (-188, 3077).
- Los cinco pasos por debajo de `datos\corona\puentes.json` (`pasos_por_debajo`) están sin hacer: ahí el camino sube por encima del terraplén.

**Se ve mal.** Lo dijo alguien que no sabía qué había cambiado, sobre 24 fotos al azar (`azar_7.jpg` y `azar_8.jpg`), de más a menos grave:

1. Una losa de tapia sola junto al camino, en (-1632, 1732): 4,5 m de largo y 2,1 de alto. Parece el resto de una tapia que cortó la calle. En el anillo hay 1.542 tapias sueltas de menos de 4 m; no he mirado cuántas sobran.
2. Aceras que acaban en seco, en pico o con el borde dentado: (-2555, -2639), (2254, 322), (244, -2074), (2227, 1686), (-280, -1985). También en (2135, 1054). Causa sin mirar.
3. Copas de árbol pegadas a una fachada: (-1692, -2511). Hay 374 árboles, de 74.212, con el tronco dentro de una casa. Se quitan en `una()`, al lado de donde se quitan los que caen en una calle.
4. Puertas y persianas a 30 cm del suelo, y puertas en un primer piso sin balcón. El suelo de cada casa va a la mediana de la altura de sus esquinas más 14 cm: en cuesta, un lado queda alto.
5. Los invernaderos parecen naves: paneles lisos y opacos.
6. Bultos en la acera o en la calzada junto a algunas casas: (2254, 322), (2596, 839), (294, -1716). Causa sin mirar.
7. Fachadas largas sin ventanas. El guion se las quita a las paredes que los datos llaman «medianera»; no he comprobado que sean estas.
8. El bordillo tiene vetas verticales que parecen madera.
9. Se repiten el ficus de copa plana y la valla de lamas negras.
10. Casetas de chapa sin puerta en el campo: (-2859, -3795).

Y lo que ya sabía yo:

- Las montañas de sal salen de color tierra: su ficha está en `datos\sitios\salinas.json`, sin modelar.
- Árboles dentro del agua de las salinas, en (2758, 352).
- Rayas de carril corridas de medio metro a uno en tres cruces del oeste: los 77, 79 y 87 de `cruces_6.jpg` y `cruces_7.jpg`.
- Manchas grandes de suelo gris donde los datos dicen «urbano».
- 15 edificios de los datos son balsas: `comprobar\suelos\edificios_que_son_balsas.json`.
- `datos\corona\agua.json` cambió a las 18:02, después de la última vuelta.
- Siete teselas pasan de 120 KB. La mayor es 10_2, con 139; el tope es 150.

## Tirones

Sin medir en limpio: la tarjeta estuvo compartida toda la tarde y no me llegó el turno.

Lo mejor que tengo es de las 17:11, por la autovía a 90 km/h durante 60 s, con 58 teselas cargadas por el camino: 10.640 imágenes, mediana de 3,2 ms, percentil 99 de 22,6 ms y dos por encima de 50 (66 y 162 ms). En ninguna de las dos se estaba cargando nada, y no hubo ningún trabajo largo en el hilo del juego.

Las dos medidas siguientes salieron peor (7 y 16 imágenes por encima de 50 ms), con otros proyectos en la tarjeta. Falta repetirla con la tarjeta para ella sola: `sh guiones/tirones_solo.sh` pide el turno, mide y lo suelta.

## Lo aprendido, con su número

- **La calzada, pintada sobre la malla del terreno y no en triángulos aparte.** Con triángulos de 12 m, la tierra asomaba por el asfalto. Una lámina de distancia al borde, un punto cada 25 cm, lo quita y pesa menos.
- **Un «no se ve el fallo» necesita su foto con la pieza quitada.** Dije que la raya clara de la junta venía de un mapa (`campoM`) y era de otro (`calzadaM`). Quitar mi parte y mirar me dijo de quién era; leer los dos mapas con números, cuál.
- **Un tramo largo pasa bajo varios puentes.** Lo marcaba como hecho en el primero y se quedaba sin perfil en los demás. Se apunta el cruce, no el tramo.
- **Lo que no cabe en 16 bits da la vuelta y no avisa.** Una tapia de una finca larga se salía del margen y el juego pintaba un triángulo de 130.000 m² encima de una avenida. Mis fotos no pasaron por allí: lo encontró física contando qué tapa cada punto de calle.
- **La rotura también se prueba.** El primer `--rompe` de `remates.py` daba `BIEN`: el número que yo estropeaba daba la vuelta igual que el del fallo. Hay que verlo fallar antes de creerse el verde.
- **Un proceso en pausa con la tarjeta cogida parece parar el juego.** `calma.py` congeló ComfyUI a las 18:02:15 y lo soltó a las 18:03:43; mi Chrome estuvo parado 40 s y volvió en ese mismo segundo. Pasó dos veces. Lo deduzco por la hora: no hice una prueba que lo separe.
