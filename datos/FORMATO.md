# Formato de los datos del barrio

Lo escribe «barrio-datos». Es el de `..\FORMATO_MUNDO.md` tal cual; aquí van las diferencias, lo añadido y el estado de cada capa.
A la web va solo lo ya cocinado de `mundo\`, limpio y pasado por `guiones\secretos\mira_secretos.py`.
Cómo se repite todo desde cero y qué queda por arreglar: `..\guiones\LEEME.md`.

Metros. X este, Y norte, Z arriba. `origen.json` = punto UTM (EPSG:25830) que vale 0,0. Teselas de 250 m `tx_ty`, esquina suroeste en
(250·tx, 250·ty). JSON con 2 decimales. Cada fichero se cambia de golpe: se puede leer mientras trabajo.

**El mapa: 50 teselas.** Las 36 de siempre (`-2_-4` a `3_1`) y 14 que llegan al mar (`0_-5` a `5_-5`, `4_-4` a `5_-1`). Alrededor, `corona\` (hasta 9 × 9 km); a lo lejos, `lejos\`.

**El marco es el del Catastro.** Casas, fincas y fichas no se mueven. La foto aérea va corrida respecto a él hasta 1,5 m según la manzana, así que
`orto` ya va llevada a su sitio. Quien lea un punto en la foto original del IGN tiene que pasarlo por `guiones\encaje.py` (`Campo().inv(x, y)`).

## Capas por tesela
| capa | qué lleva | de dónde sale |
|---|---|---|
| `calzadas` | `{"poligono", "firme": asfalto, tierra u hormigon}` | bordillo medido en la foto de 2025; la avenida y las calles con `perfil`, a mano |
| `aceras` | `{"poligono", "tipo": baldosa_roja, baldosa_gris, mediana o isleta}`; con `pintura` si está pintada. Donde se ha visto a pie de calle, además `losa` (`tacos_20`, `baldosa_20`, `lisa_60x40`), `color` al sol, `franjas` (color de la franja que lleva) y `bordillo` | lo que queda entre calzada y finca |
| `bordillos` | líneas con la calzada a la derecha | borde de calzada con acera |
| `edificios` | ver abajo | Catastro y láser de 2016-17 |
| `parcelas` | tipo de finca y a qué da cada lado: calle, vecino o campo. La finca de casas que lleva una calle por dentro va recortada por ella; si la calle la parte en dos, salen varios trozos con el mismo `id` y `trozo` = 1, 2… | Catastro |
| `marcas` | ver abajo | foto de 2025, mirada |
| `arboles` | `[x, y, alto, copa, especie]`, en el tronco | láser y foto; 1.300 mirados uno a uno |
| `terreno` | 126 × 126 alturas cada 2 m | MDT de 0,5 m (2023) sin bultos. Bajo el mar baja 3 cm por metro hasta 2 m |
| `orto` | 2048 px, 0,12 m por píxel | PNOA de junio de 2025 |

`edificios[].partes[]`: `alto` = metros del suelo al alero; `cumbrera`; `tejado` = plano, un_agua, dos_aguas, cuatro_aguas o null (no se sabe: manda la ficha);
`caida` en grados; `planos` = [[a, b, c]…], cada agua es z = a·x + b·y + c; `laser` = si está medido o el alto sale de las plantas (3 m cada una).
Un trozo que no cabe en un solo tejado viene ya partido en varios. `fachadas[].tipo` = calle (con `retiro` si hay jardín delante), patio o medianera (con `tapado`, hasta dónde la tapa el vecino).

`marcas[].tipo`: `eje`, `borde`, `carril` (`trazo` null = continua), `paso_cebra` (polígono; rayas de `ancho`), `stop`, `ceda` (a trazos), `separador`, `cebreado` (con `hitos`), `isleta_pintada`. `gastado` = casi borrada.

## Las coronas: `corona\`
Lo mismo, hasta 9 × 9 km (x de −4000 a 5000, y de −5000 a 4000), en otra carpeta para que nadie lo mezcle con el centro. Corona 1: 151 teselas (4 × 3,75 km con el centro). Corona 2: 239
(6 × 5,75 km). Corona 3: 558. `indice.json` dice, de cada tesela, su corona y qué capas tiene. Mismas capas y mismo formato que el centro, con estas diferencias:
- `edificios`: el alto sale del láser de 2016 (3 × 3 km), de las alturas de edificio del IGN o de las plantas, por ese orden. `supuesto: true` = el tejado a dos aguas sale del color y de la forma de la hilera,
  no de medirlo. `color_techo` = color medio en la foto de 2025. No hay color de pared.
- `calzadas`: el ancho sale de la foto (franja del color del firme) y del hueco entre fincas. Nadie las ha mirado una a una.
- `marcas`: los pasos están donde OpenStreetMap dice que se cruza; las rayas son las corrientes de cada clase de carretera, no leídas en la foto.
- `suelos` (nueva): `{"poligono", "uso", "detalle"}`. `uso` = urbano, industrial, cultivo_arbolado, cultivo, barbecho, matorral, pinar, invernadero, salina, base_aerea, pista, parque, deportivo, golf, balsa, playa, camping, cementerio, solar o tierra.
- `plantaciones` (nueva): un huerto entero: `poligono`, `especie`, `rumbo` de las filas, `entre_filas`, `entre_arboles`, `alto`, `copa`, `llena` (de 0 a 1) y `origen` [x, y], un punto donde hay un árbol. Esos árboles no están en `arboles`.
- `orto`: 1024 px en la corona 1 y 512 en las demás. El IGN publica borrosa la base aérea: ahí manda `suelos`.
- `terreno`: casa con el del centro y entre teselas (0 metros de raya con más de 2 cm de escalón).
- Sueltos: `agua.json` (`nivel`, `mar`, `orilla`, `balsas`, `salinas`) y `puentes.json` (29 puentes y 5 pasos por debajo, con `z` del tablero, `suelo` y `ancho`).

## Ficheros sueltos
- `red.json`: nudos y tramos de 9 × 9 km, por el medio de su calzada; `ancho` es el de la calzada dibujada. Cada tramo lleva además `firme`, `osm` y, si es rotonda, `rotonda: true`. `limite_supuesto: true` = nadie lo ha leído en una señal: es el de su clase de vía.
- `lugares.json`: sitios públicos con un punto de la calzada donde parar y su rumbo. `mira_al_agua` = puesto a mano para ver el mar.
- `mar.json`: `nivel` del agua, `poligonos` (hasta 6 km mar adentro) y `orilla` leída en la foto, metro a metro.
- `calles\avenida_mirador.json`: farolas, semáforos, señales y árboles de la avenida, uno a uno. `calles\playa.json`: `suelos` (arena, paseo, muelles con `z` y `pilotes`…), `obras` (muretes y muro del mar), `casetas`, `cosas` (barcas, sombrillas, bancos) y `arboles`. Las demás de `calles\` son de «barrio-miradas».
- `lejos\`: `casas\<i>_<j>.json` por kilómetros enteros, `terreno.bin` y `.json` a 10 m, `orto\<i>_<j>.jpg` a 2 m por píxel, `arboles.json` (manchas) y `horizonte.json` (perfil de las sierras cada 0,25°, islas y edificios de La Manga).

## Lo que no se sabe
- Lo construido después de 2017 no tiene láser: `laser: false`. Las tapias no se pueden medir con el láser (error de 0,4 m): mandan las fichas.
- La especie de un árbol que nadie ha mirado es la corriente para su tamaño y su color.
- En las casas de `lejos\`, plano o teja sale del color del techo: acierta 3 de cada 4.
