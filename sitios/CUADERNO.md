# Cuaderno de los sitios que todos reconocen

23-dic-2026, 18:30, al parar el proyecto.

**Para verlo de un vistazo:** `antes-despues.png` (mismas vistas, con y sin mis sitios).

## Hechos y puestos en el mapa: doce

| id | qué es | tesela | se ve |
|---|---|---|---|
| `avion_rotonda` | el C-101 de la rotonda, con su isleta | -2_1 | de cerca y de lejos |
| `campus` | tambor de cristal, brazos y nave de chapa | 0_-4 | de cerca y de lejos |
| `iglesia_loreto` | la iglesia y su plaza de naranjos | 3_-3 | de cerca y de lejos |
| `club_militar` | el club de los ventanales | 3_-4 | de cerca y de lejos |
| `rotonda_palmera` | la rotonda, versión de las 17:45 | 2_-3 y 1_-3 | de cerca y de lejos |
| `molino_quintin` | el molino de las salinas | la zona de lejos | solo malla de lejos |
| `torre_ribera_1` a `_6` | las seis torres del paseo | la zona de lejos | solo malla de lejos |

Los miré en las teselas de verdad, a la altura del coche, entre las 17:51 y las 18:00. Ninguno flota, se hunde ni pisa la calzada.
La torre 4 solo la vi a medias, detrás de una casa. **No he mirado la web ya montada**, solo las
teselas con las que se hizo. No han cambiado desde entonces, salvo la del avión: se rehízo a las 17:52, un minuto después de mi captura.

Quien los miró sin saber nada (avión, molino, iglesia y dos torres): «Los tres monumentos se reconocen; su entorno está casi vacío y las
torres parecen maquetas sin terminar». El campus, el club y la rotonda no han pasado esa prueba. «Miradas», que midió los sitios en la calle,
dice que el molino, el club y las torres se reconocen a la primera.

### Defectos que se ven
- **Rotonda de la palmera:** la isleta del mapa tapa casi todo el anillo rojo y el bordillo azul y blanco. Arreglado en `por_entregar\`.
- **Club:** sobra un muro de 1,9 m alrededor de la esquina. Sale de `vecinos` en `mundo\frentes\3_-5.json`. La función que lo quita ya está
  (`sin_vecino` en `mundo\sitios.py`); falta la línea en `tapias()`, que barrio-casas dejó sin probar en `casas\taller\tapias.py`.
  Después, rehacer 3_-5 y 3_-3.
- **Torres:** terrazas sin barandilla, ventanas como manchas oscuras y sin portal. Es la malla de lejos vista de cerca.
- **Iglesia:** desde la calle, los árboles tapan la escalinata y el rótulo.
- **Campus:** faltan los suelos de la ficha: el aparcamiento gris con rayas en batería y la pista polideportiva roja. Hoy son tierra.

## A medias, terminados pero sin poner: cuatro

Están en `por_entregar\`, un `.json` y un `.npz` por sitio.

| id | qué falta para ponerlo |
|---|---|
| `rotonda_palmera` | Nada. Mirada a las 18:10 en el mundo de prueba: salen el anillo y el bordillo enteros. Rehacer **1_-3 y 2_-3** |
| `hamburgueserias` | Rehacer **-2_1** y, además, la zona de lejos (`lejos.pack`): la pizzería cae en la -3_1, y el edificio viejo que hay ahí, en `datos\corona\edificios\-3_1.json`, le tapa media fachada. Los nombres de los carteles son inventados |
| `molino_quintin` | Es la malla de cerca (12.787 triángulos). Solo se verá si esa zona pasa a tener detalle. Faltan suelo de tierra, acera, alambrada y rocas |
| `salinas` | Sin ver en el juego. El terreno del mapa trae montones de hasta 6 m, y hay sal añadida, que no está en la ficha, para taparlos. Faltan las balsas rosas, las motas, la barandilla y la torre eléctrica |

**Cómo se pone uno:**

1. Copiar su `.json` y su `.npz` de `por_entregar\` a `hechos\`. El mapa lee `hechos\` en cuanto se escribe: ahí solo va lo ya mirado.
2. Desde `mundo\`: `OPENBLAS_NUM_THREADS=4 python haz_teselas.py -2_1 1_-3 2_-3`
3. Si está en la zona de lejos, la rehace el código de barrio-lejos (`mundo\haz_lejos.py` y su carpeta `lejos\`).
4. Mirarlo, desde `drive-your-tesla/registros/barrio\`: `python -I ver.py "url=" w=1300 h=740 nombre=x,y,rumbo,ojo,1.6,3,70`. El penúltimo número
   es la caída: negativo mira hacia arriba.

Para probar sin tocar el mapa: `SITIOS_HECHOS=<carpeta con los json y npz>` y `BARRIO_SALE=<otra carpeta>\teselas` delante de `haz_teselas.py`.

## Solo en borrador: diecisiete

`borradores\` tiene lo que sale solo de cada ficha, sin nada a mano. Hoja con todos: `borradores\borradores.jpg`. **Ninguno se puede poner.**
Orden recomendado, de menos a más trabajo:

| id | qué le falta |
|---|---|
| `iglesia_san_javier` | jardineras, pináculo, veleta, palmeras bajas y plaza |
| `iglesia_santiago` | reloj, cruz de Santiago, poste y acera |
| `iglesia_san_pedro` | remate ondulado, toldos de vela y plaza |
| `iglesia_lopagan` | mosaico de azulejos (sale como una mancha), jardinera, plaza y escalinata |
| `rotonda_barco` | arriates, isletas, focos y arbolitos podados |
| `rotonda_bote` | palos, travesaños, césped y arbolitos |
| `hotel_puerto` | vallas de lamas, sombrillas, letrero, arbolitos y acera |
| `ayuntamiento_san_pedro` | el rótulo sale repetido; pilares redondos, ancla, rampa y plaza |
| `casa_reloj` | vigas del tejado, pinchos, tapia y pilares de la entrada |
| `centro_comercial` | tótem, letras del muro, marquesina, farolas y aparcamiento. Cambiar las marcas |
| `chalet_barnuevo` | se para: un tejado no trae `cumbrera`. Balaustradas, verjas y fuente |
| `hamburgueseria_sola` | letreros (con nombre inventado), vallas y césped. **Quitar solo el trozo `F_part2`, no la finca entera** |
| `colegio_loreto` | **No quitar el edificio entero**: solo lo de `quita`, y vestirlo con `viste`. Valla, pistas y árboles |
| `puerto_lopagan` | barcos, pantalanes, dársena, ojos de buey y rocas. Se para al hacer la versión de lejos |
| `paseo_mar` | casi todo: balaustrada, pérgola, farolas, bancos y suelos |
| `estatua_nacional` | todo: se modela a mano con `borde_xyz` de la ficha |
| `paseo_aviones` | todo: son maquetas. El C-101 de `avion_rotonda.py` sirve de base |

Los tres primeros y `casa_reloj` se sacaron antes del último cambio de `obra.py`: al repetirlos saldrán con más piezas.

`academia` **no se hace**: es la base aérea y la foto oficial la tapa a propósito. Los sitios de la lista sin ficha están en
`miradas\sitios\falta_norte.txt` y `sin_hacer_sur.txt`.

## Cómo se hace uno nuevo

Desde `sitios\guiones\` (`corre.py` pasa los guiones por Blender de uno en uno):

1. `python -I corre.py ficha.py <id> foto` saca el borrador y sus fotos en `mirar\`. Las líneas «SIN HACER» y «SE PARA» son la lista de trabajo.
2. Copiar como modelo `club_militar.py` (edificio), `rotonda_palmera.py` (rotonda) o `torres.py` (solo lejos), y hacer a mano lo que falta.
3. `python -I corre.py <guion>.py foto rapido` para probar. Sin argumentos, con sombra propia: es el bueno. Los dos guardan en `por_entregar\`.
4. Mirarlo en el mundo de prueba, y que lo mire alguien que no sepa qué es.

`pieza.py` dibuja; `obra.py` lee la ficha y levanta volúmenes, caras, piezas sueltas, plantas, choques y la versión de lejos.
`altura_de.py` mide el terreno del mapa alrededor de un punto. `hoja.py` junta fotos. `antes_despues.py` hace la hoja de comparar.

## Trampas

- **El terreno del mapa va por encima de lo que se pone a ras.** Una isleta sube hasta 60 cm en el centro. Se mide con `altura_de.py` antes de
  decidir alturas. La rotonda de la palmera está en cuesta: 36 cm de lado a lado.
- **HORMIGON con un color oscuro sale casi negro.** Para muretes, ENLUCIDO.
- **`ex` va en un byte.** Un valor mayor que 255 da la vuelta sin avisar.
- **Hay caras medidas de derecha a izquierda.** `Obra.endereza()` las gira y lo dice. Sin eso, los cristales no se ven.
- **`sin_tapia`** en el `.json` quita la tapia corriente de esas fincas. Sin él, la plaza de la iglesia sale cerrada.
- **En las fichas, cabeceo negativo es mirar hacia arriba.**
- **`tejado()`** deja un canto vertical en los tejados de una sola agua. `s_valla` repite el poste en las esquinas.
- **`obra.py` cambió después de hacer los doce** (piezas nuevas, y «tejado» ya no se lee como teja). Si se repite uno, se mira antes de sustituirlo.
- **Después de cerrarse el mapa toqué `mundo\sitios.py`** (18:07): solo añade `SITIOS_HECHOS`, para las pruebas. Sin esa variable
  lee los mismos doce sitios (comprobado) y no marca ninguna tesela como vieja.

## Qué ocupa

Lo que se queda son unos 15 MB: guiones, piezas, borradores y `lib313` (shapely para el Python de Blender; `obra.py` no funciona sin ella).
Lo que sobra está en `SOBRA-YA.txt`. De `mirar\` hay que guardar cuatro ficheros, porque los leen los guiones: `postura.json`,
`postura2.json`, `z_rotonda_palmera.json` y `z_salinas.npz`.
