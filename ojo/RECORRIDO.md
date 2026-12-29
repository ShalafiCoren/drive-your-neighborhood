# El recorrido fijo de «ojo»

Quince paradas desde el asiento y tres tramos en marcha. **No se cambia**: así se comparan las versiones. Las posiciones están en
`recorrido.json` (metros del juego: x este, y norte; rumbo 0 = norte, como las agujas del reloj).

**Cómo se hace** (una tanda, menos de cinco minutos de tarjeta; pide y suelta el turno sola):

    python -I ojo\guiones\tanda.py VERSION ojo\recorrido.json ojo\VERSION segundos=330

Sale la vista al frente de cada parada, la cabeza girada a la izquierda (`_i`) o a la derecha (`_d`) donde importan las casas, segundo y medio
parado en dos de ellas para ver si algo parpadea, y los tres tramos grabados en tiempo real a 30 imágenes por segundo: un tirón se ve como
una imagen repetida. Después, sin tarjeta: `pares.py` pone la foto real encima de lo mismo en el juego con el mismo ángulo, y `marcha.py`
señala los momentos donde algo cambia de golpe o parpadea. Lo decido mirando, no con el número.

**La referencia.** P02, P03, P05 a P11: fotos hechas desde un coche en julio de 2022, con licencia abierta, en el mismo sitio y el mismo
sentido (`miradas\bajado\kartaview`). Las demás se miraron una vez en una vista de calle pública y aquí queda escrito lo que se veía; las
capturas se borraron. Lo que ha podido cambiar desde entonces (anuncios, obras, coches, pintura) no cuenta como fallo.

**La nota.** 10 = grabación desde un coche. 7 = se reconoce y convence. 5 = videojuego corriente. 3 = maqueta. Y aparte: ¿lo reconocería alguien de allí?

## Las paradas, y cómo son de verdad

| | dónde | cómo es de verdad (lo que la delata está en negrita) |
|---|---|---|
| P02 | la avenida entre los campos | Una curva larga y abierta. A la derecha, **hilera de ficus en bola, oscuros, uno detrás de otro, farolas altas** y acera rosa con bordillo gris; detrás, maleza seca alta y una valla vieja. A la izquierda, campo ralo con valla de malla. Muy lejos, alguna nave blanca y una antena roja y blanca. |
| P03 | el centro comercial | **Palmeras altísimas en dos filas**, el paso azul y blanco pintado en el suelo, pilares de colores con letra (verde, azul), aparcamiento lleno con marquesinas de madera onduladas, bolardos grises sobre suelo naranja y, a la derecha, **la fachada blanca y azul del centro con su nombre en letras grandes** y un alero metálico en punta. |
| P04 | la rotonda del avión | **Un avión militar gris y naranja, inclinado, sobre un poste negro**, en una rotonda de césped con arbolitos recortados y **bordillo azul y blanco**. Detrás, una nave con banda negra y flores de colores. A la izquierda, el poste alto de la hamburguesería. A la derecha, un grupo de palmeras altas y un seto. Isletas rosas con bordillo rojo y blanco. |
| P05 | los bloques amarillos, llegando a la rotonda | **Bloques de cinco plantas, amarillo vivo de arriba abajo**, con desconchones, paños de celosía blanca y ventanas pequeñas. **Rotonda con césped, anillo de losa rosa, palmeras pequeñas y una farola de varios brazos**. A la derecha, vallas de anuncios grandes sobre un cierre de chapa pintada y un muro bajo con celosía de círculos. |
| P06 | la avenida de las palmeras | A la izquierda, **una fila de palmeras datileras altas delante de casas adosadas verdes con remates granates**. Calle ancha y recta, con cebra delante y coches aparcados. A la derecha, vallas de anuncios, seto y muro de celosía; más allá, otra palmera y un pinar oscuro cerrando. |
| P07 | los adosados ocres | A la derecha, **una fila larga de adosados ocre con terrazas corridas en la planta alta, tejas y puertas verdes**, coches pegados a la acera y farolas muy altas. A la izquierda, casas blancas con tejado a dos aguas, bajas. Cebra y línea de alto muy gastadas; mucho cielo. |
| P08 | la farmacia | **La cruz de la farmacia sobre un poste**, árboles de sombra en fila a los dos lados hasta el fondo, **una araucaria**, y a la izquierda una isleta de **césped con palmeras y yucas**. Tapias blancas y crema, acera rosa, un buzón amarillo. |
| P09 | un cruce de la avenida grande | **En medio, una mediana alta con baldosas de colores y farolas de dos brazos en fila.** Cebras en los dos sentidos y otra en la calle que sale a la derecha. En la esquina, **casa crema de dos plantas con teja y verja negra**. Al fondo, una torre de pisos. A la izquierda, un ciprés y una araucaria. |
| P10 | la avenida grande junto a los pinos | La misma **mediana de colores** a la izquierda; a la derecha, **un parque de pinos grandes de tronco torcido** que da sombra a la calzada, coches aparcados, cebra. Al fondo, **la torre de pisos ocre** y bloques rosados. |
| P11 | el borde del mapa, por el sur | De frente, **un bloque rosado de tres plantas con terrazas, toldos verdes y una bandera**, con seto y árboles delante. La calle se abre hacia la izquierda y se ve el azul del mar al fondo. A la derecha, casa rojiza y crema con buganvilla. |
| P12 | calle de casas, ancha | A la derecha, **solar con pinos grandes** junto a la acera. A la izquierda, casa gris a dos aguas con balaustrada blanca, valla blanca sobre zócalo de piedra y un **poste de madera con un haz de cables**. Rayas cortas en el eje y de aparcamiento a la derecha. Asfalto gris claro con grietas. |
| P13 | calle estrecha de casas bajas | A la izquierda, **una hilera de casas de una planta, blancas, con persianas verdes y teja, pegadas a la acera**; al principio, verja con celosía blanca y piedra. Postes de madera con cables. A la derecha, casa moderna de mármol claro con **voladizo sobre una columna y murete bajo**, a la altura del pecho. Asfalto muy cuarteado, con parches, flecha blanca y línea amarilla junto al bordillo. |
| P14 | calle de casas con coches en batería | A la derecha, **coches en batería sobre una franja de hormigón claro** y un edificio rosado de tres plantas. A la izquierda, tapias bajas cubiertas de enredadera, celosía blanca, **un cactus de candelabro que asoma**. Al fondo, pinar. Asfalto gris viejo, con remiendos y una junta en medio. |
| P15 | la calle que baja al mar | **Al final de la calle, el mar entre los árboles.** A la izquierda, **una buganvilla morada enorme sobre la tapia blanca** y una araucaria muy alta. A la derecha, **fila de naranjos pequeños de copa redonda** en una franja de tierra, y un muro bajo desconchado. Línea blanca continua en el eje. |
| P16 | la playa | **Arena y mar turquesa a la derecha, detrás de un murete crema**, palmeras canarias gordas y bajas y adelfas. A la izquierda, **casa blanca de dos plantas con teja naranja, terraza y toldos a rayas amarillas**, muro ocre con verja blanca y un arbusto en forma de paraguas. Acera a franjas rosas y grises. Dos líneas de borde y una de eje. |

## Los tramos
| | por dónde | qué se mira |
|---|---|---|
| T1 | la avenida, de las primeras casas al semáforo y la curva, a 50 | lo que aparece de golpe al fondo, las sombras de los pinos, la gente de la acera |
| T2 | la calle estrecha de casas bajas, a 30 | lo de cerca: tapias, rejas, asfalto, cables |
| T3 | el paseo junto al mar hacia la playa | el agua, las palmeras, los paseantes, el fondo |

## Cuaderno: lo que queda visto y sin arreglar (23-dic-2026, 18:35)

El proyecto se paró el 23-dic, con la web entregada a las 18:21. Yo miré las versiones locales, no el paquete que se subió. La última
mirada entera es la v20261223-1814; de la 1821 solo miré las 13 teselas del parche. Las posiciones son metros del juego.

**Por orden de lo que más se nota**
1. Las casas son demasiado blancas y se parecen entre sí. Medido en nueve paradas de la versión de las 16:42: color 6,6 contra 13,5 en las fotos; tonos cálidos, 3 % contra 15 %. En la 1814 siguen así a la vista; no lo volví a medir.
2. Hay mucha tierra vacía donde en la realidad hay cosas. Lo peor es el centro comercial (P03).
3. Faltan los sitios que un niño busca. La flecha perdió 19 destinos porque al llegar no se veía lo que decía el nombre: hamburgueserías, gasolinera, juguetería, colegio, iglesia, farmacia, campo de fútbol. Quedan 13.
4. En (89, -342), rumbo 304, a la derecha, un peto de terraza flota en el cielo. En la realidad es un voladizo sobre una columna: falta la columna.
5. Fuera, cuatro calles tienen una tapia de lado a lado. Se ve, pero el coche la atraviesa: (-796, -1788), (-3094, -688), (3684, 3821) y la que pasa por (-965, 1308) y (-918, 1294).
6. En (1820, -162) hay un bloque de pisos encima de la calle. Ahí el coche sí choca.
7. En (2080, 3873), rumbo 231, una loma entera es de asfalto, con dos rayas quebradas.
8. Al mirar por la ventanilla queda una mancha negra borrosa por fuera del montante. De frente no.
9. En (367, -728), dos rayas se abren sin motivo antes del paso de cebra.
10. La calle no suena: el juego pide `assets/ciudad/ciudad.pack` y `assets/ciudad/arboles.pack` y no están.

**Sin confirmar**
- Un parón de 9,3 s al conducir, en (514, -540), en la versión de las 17:40. No se repitió en tres pasadas por el mismo sitio.
- Picos de asfalto de varios metros en (-2419, -185), junto a un puente. Los vi con el coche puesto a mano debajo de la rampa.
- En la rotonda del avión, una furgoneta sale pisando la línea del medio.

**Privacidad.** Ninguna casa se distingue de sus vecinas. En 8.100 casillas de 12 m comparé geometría, materiales y colores con lo de alrededor, y solo se sale el avión de la rotonda. Miré además los once sitios con más detalle y los tres con un material raro: no hay nada que señale una casa. Los rótulos solo llevan nombres de calle.

**Las notas** (parecido con el sitio de verdad, a ojo)

| | P02 | P03 | P04 | P05 | P06 | P07 | P08 | P09 | P10 | P11 | P12 | P13 | P14 | P15 | P16 | media |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15:39 | 5 | 2,5 | 3 | 4 | 3,5 | 4 | 4 | 3,5 | 4 | 2,5 | 6 | 5 | 6,5 | 4,5 | 6 | 4,3 |
| 16:42 | 5 | 3 | 3 | 4 | 3,5 | 4 | 4 | 3,5 | 4 | 4 | 6 | 5 | 6,5 | 5 | 6 | 4,4 |
| 18:14 | 5,5 | 3,5 | 6 | 5,5 | 4,5 | 4,5 | 5,5 | 5 | 5 | 4,5 | 6,5 | 5 | 7 | 5,5 | 6,5 | 5,3 |

**Para volver**
- La pasada corta es `final.json`: 30 paradas y 112 s conduciendo. `python -I ojo\guiones\tanda.py VERSION ojo\final.json ojo\VERSION segundos=460 ya`
- Sin tarjeta: `enmedio.py` (estorbos en la calzada, solo cerca), `cruza.py` (paredes que cortan una calle fuera), `muros_fuera.mjs` (lo que hay dentro de la calzada fuera), `distinta.py` (casas que se salen).
- **Mi error de hoy:** fuera medí contra el eje de `red.json`, que no va por el medio de la calle. Avisé de 346 trozos de pared y de 346 coches en medio, y esos avisos no valen. Medido bien, en lo que pisa el coche en la versión de las 17:40 había 191 trozos de fachada dentro del asfalto (1.688 m) y ninguna tapia. En la de las 18:02 ya no quedaba ninguna fachada.
