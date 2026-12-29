# Tu barrio, para conducir

## Cuaderno para volver (23-dic-2026: parado, con la web subida)

**Qué hay.** Se conducen 9 × 9 km: el centro (2 × 1,75 km, 50 teselas) casa a casa, y 948 teselas alrededor. Doce sitios hechos uno a uno, trece
destinos con flecha, gente, perros, tráfico, letreros y una valla con aviso en el borde. La versión de este ordenador la monta `mundo\publica_barrio.py` en `listo\`, que no viene en la copia;
`listo\actual.txt` dice cuál se abre. La web lleva el mismo código y los mismos datos.
**Inventado:** gente, tráfico, matrículas, coches aparcados, fachadas sin foto y los campos de fuera del centro.

**Montarlo desde cero**, por orden:
1. El centro, desde `mundo\`: `bash todo.sh` (de 20 a 30 min). No puede salir ni un `MAL`.
2. Lo de alrededor: `python -I haz_anillo.py --corona 1 --corona 2 --corona 3 --hilos 10` (4 min). Más, en `lejos\LEEME.md`.
3. La gente, siempre que cambien suelo, casas o tapias: `rehaz_sitios.py` (3 a 5 min), de la carpeta de trabajo del juego, que no se publica.
4. La versión de aquí: `python -I publica_barrio.py`. Compila, prueba en Chrome y solo entonces cambia la que se abre.
5. La web: la monta y la sube el proyecto del juego, con herramientas que no se publican.

**Qué quedó fuera:** 573 tapias por copiar de su foto · los huecos de los pisos amarillos de la avenida, por donde se ve el cielo · 19 destinos sin su
sitio hecho · el otro Model 3 (2021 a 2023) · la mediana de colores de la avenida grande y sus rayas · los bañistas, cortados por el agua · un solo menú
aquí: en la web se elige «Paseo por el barrio» o «Carrera» en el mismo juego, y en este ordenador siguen siendo dos accesos · el paseo en ordenadores con
gráfica integrada: en la web lo dice y ofrece la carrera; en móvil y iPad solo se ha probado imitándolos.

**Lo primero al volver, por orden:**
1. Lo más barato: en lo publicado falta `cielo\altura.f16` y por eso no sale la hierba en relieve (`src\barrio\hierba.ts`). Se nota poco y quedó fuera a
   propósito; para encenderla, añadir `.f16` a la lista de `publica_barrio.py` y medirla en calidad baja. El sonido de la calle, que hoy falta: sale de `ciudad.pack`, que el barrio no lleva. Y las hierbas del bordillo,
   que tardan en salir enteras: en `cull()` de `verde.ts` falta `m.brote ? 1 : this.tope`.
2. Los pisos amarillos: cerrar la columna de terrazas de la esquina, en (489, −530) y (539, −558). `mundo\casas.py`.
3. Quitar la tapia vieja que tapa la puerta del club, en (869, −928): está hecho y sin mirar. `python -I casas\pon.py tapias`, y rehacer 3_-5 y 3_-3.
4. Poner la rotonda corregida: de `sitios\por_entregar\` a `sitios\hechos\`, y rehacer 1_-3 y 2_-3. Cómo se ponen esas
   piezas y las hamburgueserías, en `sitios\CUADERNO.md`.
5. Color: quien mira de fuera da un 5,5 de 10 en parecido y dice que las casas son demasiado blancas e iguales. Ahí están las 573 tapias.
6. Llenar la tierra vacía de fuera del centro, y los 19 sitios, empezando por los comercios.
7. Lejos del centro, cuatro calles con una tapia pintada que las cruza (el coche la atraviesa) y una, en (1820, −162), con un bloque de pisos
   encima: `ojo\RECORRIDO.md`. Y detalles: lengua de arena en (655, −640), peto que flota en (89, −342), zanja en (−184, 482), loma de asfalto en (2080, 3873).

**Tres cosas que costaron caro:** un cambio entra de un golpe y ya probado (una versión se compiló con un fichero a medio escribir). Hay que mirar desde el
asiento, tras varios saltos: el interior se volvía negro y desde fuera no se veía (`guiones-miradas\juego\foto_v.py` y `mide.py` lo comprueban solos).
Está tapado en `probe_cube.wgsl`, función `sano`; el punto que da el número imposible está en `barrio.wgsl` y no se ha encontrado. Y una medida contra el eje de la calle no vale: se mide contra el borde que pisa el coche.

---

Encargo del 23-dic-2026: recrear una zona real para conducir un Tesla por sus calles. Un mapa centrado en el realismo: la forma y el tamaño
de la carretera, de los edificios y de las aceras, para que quien la conozca sepa que es allí, y varios kilómetros alrededor.

Centro: la costa del Mar Menor, en Murcia. El juego es el de `drive-your-tesla` («Conduce tu
Tesla»): motor propio con WebGPU, con su cadena de montaje en Python y Blender. Aquí se hace el mundo nuevo; el coche, los wraps, la
física, el sonido y los menús son los de allí.


## Lo que manda
**Que un niño del barrio diga «¡esta es mi calle!».** Eso lo dan, por orden: la forma y el ancho de la calle, qué casa va detrás de cuál, su
altura y su color, las tapias y las palmeras, los rótulos y los letreros de las calles, la luz de aquí (sol fuerte, cielo limpio, sombra
corta), el mar al fondo. Un detalle bonito que no está allí resta.

## Privacidad
1. **Cambiado el 23-dic:** el barrio sale **en la misma web de los vinilos** (`/vinilo/`), abierta a quien tenga el enlace; al empezar se
   elige paseo o carrera. Lleva los letreros de todas las calles y se sale desde la avenida. No lleva coordenadas reales, ni fichas, ni rutas
   de este ordenador. Una prueba (`guiones\secretos\mira_secretos.py`) busca todo eso y no deja montar la web si lo encuentra.
2. A los servidores de fuera se les piden **cuadrados grandes** (teselas, o rectángulos de 1 km o más, alineados a kilómetros enteros).
   Nunca un punto exacto, ni un nombre, ni un correo. Identificador de programa genérico.
3. Las fotos de calle se miran y se describe el edificio. No se guardan caras, matrículas ni nombres de buzones, ni se apuntan datos de
   vecinos. En el juego, matrículas inventadas.

## De dónde sale cada cosa
| qué | fuente | notas |
|---|---|---|
| Planta, plantas y año de cada edificio; parcelas | **Catastro**, INSPIRE por municipios (Buildings, BuildingPart, CadastralParcels, Addresses; EPSG:25830) | San Javier, San Pedro del Pinatar y los que toque el radio. Precisión de decímetros |
| Foto de la fachada de cada finca | **Catastro**, servicio público de foto de fachada por referencia catastral (`OVCFotoFachada.svc`) | Es la mina: hay foto de casi todas. Como mucho una petición por segundo |
| Nombres, sentidos, carriles, rotondas, pasos, comercios, parques, playa | **OpenStreetMap** (Overpass, por rectángulos) | |
| Foto aérea | **PNOA** del IGN (WMTS `pnoa-ma`) y la de la Región de Murcia (IDERM/Cartomur), que en casco urbano puede ser más fina | De aquí: anchos reales, marcas del suelo, aparcamientos, copas de árboles, piscinas, color de tejados |
| Alturas, tejados, árboles, tapias, terreno | **LiDAR PNOA** (CNIG) y MDT del IGN | Tercera cobertura si está |
| A pie de calle | **Panoramax**, **KartaView**, **Mapillary** (si deja sin cuenta), Wikimedia Commons | Lo que se vea aquí se puede usar de textura si hace falta |
| Google Maps, Street View y Earth | Solo **mirar** en el navegador, como lo haría una persona: consent «Rechazar todo», sin cuenta, despacio | Sirve para ver y describir. Ni bajadas en bloque ni sus fotos dentro del juego |

No se crean cuentas, no se pide ninguna clave y no se paga nada. Si algo la exige, se busca otra fuente o se me dice.

## Por anillos
1. **Las calles del centro (unos 300 m).** Fachada a fachada, con ficha de cada casa hecha mirando sus fotos.
2. **El barrio (hasta 1,2 km).** Planta, altura, color, tapias, árboles y tipo de cada casa sacados de los datos y de su foto; los sitios
   que todos reconocen (iglesia, colegio, supermercado, parque, rotondas, paseo) hechos a mano.
3. **Varios kilómetros (hasta 4 km o hasta el mar).** Calles y volúmenes con su color, cultivos, playa, salinas, base aérea, autovía. Se
   conduce y se reconoce; de cerca es más sencillo.

## Contrato de datos
En `datos/`. Metros, X este, Y norte, Z arriba (los ejes del motor). `origen.json` dice qué punto UTM (un
kilómetro entero) es el 0,0. Por teselas de 250 m, un fichero por capa y tesela, en JSON o binario con su descripción en
`datos\FORMATO.md`:
- `calzadas` (eje, polígono, ancho, carriles, sentido, nombre, firme), `bordillos`, `aceras` (polígono, tipo de baldosa), `marcas`, `aparcamientos`,
  `rotondas`, `badenes`
- `edificios` (partes con polígono, plantas, alero, cumbrera, tejado, año, uso; y sus fachadas a la calle con nombre y número)
- `parcelas` (polígono) y `tapias` (línea, alto, tipo: murete, valla, seto)
- `arboles` (sitio, alto, copa, especie probable: palmera, pino, ficus, naranjo, olivo, ciprés), `terreno` (malla de alturas)
- `mobiliario` (farolas, señales, bancos, contenedores, paradas, cables), `lugares` (comercios y sitios con nombre), `agua` (orilla, playa, paseo)
- `fichas\<referencia>.json`: cómo es cada casa (la hace «Miradas»)

El formato lo cierran «Datos» y «Mundo» entre ellos en la primera media hora, y no se cambia sin avisar.

## Quién hace qué
| pieza | quién |
|---|---|
| **Datos**: bajar, limpiar, cruzar y servir el mapa con el contrato de arriba | agente `barrio-datos` |
| **Miradas**: ver fotos de fachada, aéreas y de calle, y escribir las fichas y los sitios reconocibles | agente `barrio-miradas`, con ayudantes por calles |
| **Mundo**: convertir los datos y las fichas en calles y casas dentro del juego, de día, con teselas que se cargan solas, y conducir libre | el agente del juego, con los suyos |

## Pasos, y qué se enseña en cada uno
1. **Hoy, cuanto antes: conducir por el centro en maqueta.** Calzada, aceras y casas con sus medidas, color aproximado, foto aérea en el
   suelo, sol de día. Aunque las casas sean lisas. Se publica con vídeo corto y botón «Conducir».
2. **El centro, exacto.** Se pone cada foto real al lado de la misma vista en el juego, y alguien que no ha hecho nada contesta: «¿es el mismo
   sitio?, ¿qué falla?». No se da por buena hasta que diga que sí.
3. **El barrio**, y **varios kilómetros**.
4. **Para los niños**: ayuda a la conducción (que no se choque fuerte, volver a la calle con una tecla), elegir a dónde ir (el colegio, la
   playa, la heladería) con una flecha, letreros de calle legibles, mando de consola si hay.

## Reglas de trabajo
- Publicar pronto y a menudo en el panel (`tu-barrio`), con foto o vídeo y lo que ha dicho quien lo ha mirado.
- Lo que no se sabe, no se inventa: se marca «sin dato» y se pone lo corriente de la zona.
- Tarjeta: este proyecto entra el primero en la cola. Pide turno con tu nombre y dime si te adelantan.
- Disco: hasta 25 GB en total. El LiDAR en bruto se quita cuando ya está convertido.
- Al que mire las capturas se le dan las dos imágenes sin decir cuál es cuál, cuando se pueda.
