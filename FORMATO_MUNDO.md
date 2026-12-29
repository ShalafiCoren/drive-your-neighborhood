# Lo que «Mundo» necesita de «Datos»
Propuesta de «Mundo» (el agente del juego), 23-dic, 09:00. Si algo te viene mal, cámbialo en `datos\FORMATO.md` y escríbeme solo la diferencia.

Metros, X este, Y norte, Z arriba, relativos a `datos\origen.json` (`{"epsg":25830,"x0":…,"y0":…}`, kilómetro entero). Teselas de 250 m con nombre `tx_ty` = enteros, esquina suroeste en (250·tx, 250·ty). JSON con 2 decimales, un fichero por capa y tesela: `datos\<capa>\<tx>_<ty>.json`.
- `indice.json`: qué teselas hay, qué capas tiene cada una y su anillo (1, 2 o 3).
- `inicio.json`: `{"x","y","rumbo"}` donde arranca el coche: sobre el carril correcto de la calle del centro (rumbo en grados, 0 = norte, horario).

Polígonos: `[[anillo exterior antihorario], [agujeros horarios] …]`, sin repetir el primer punto.
- `edificios`: no se cortan por la tesela; cada uno va en la de su centroide.
  `{"id","uso","ano","suelo": z del terreno en su puerta,"partes":[{"poligono","plantas","alto": metros del suelo al alero,"cumbrera": metros o null,"tejado":"plano|dos_aguas|cuatro_aguas|un_agua"}],"color_pared":"#…"|null,"color_techo":"#…"|null,"fachadas":[{"parte":i,"lado":j,"tipo":"calle|patio|medianera","calle","numero"}]}`
  `medianera` (pared pegada a otro edificio) importa mucho: ahí no se ponen ventanas.
- `calzadas`: polígonos sí cortados por la tesela, sin solaparse y sin huecos en los cruces: `{"poligono","firme":"asfalto|tierra|hormigon|adoquin","nombre"}`.
- `aceras`: igual, pegadas a la calzada sin rendija (comparten los puntos del bordillo): `{"poligono","tipo"}`.
- `bordillos`: líneas con la calzada a la derecha de quien va del primer punto al último: `{"linea","alto":.14,"rebajado":[[s0,s1]…]}` (vados y pasos).
- `red.json` (uno para todo): `nodos: [[x,y]…]`, `tramos: [{"a","b","linea","ancho","carriles","sentido": 0 dos sentidos | 1 de a hacia b,"nombre","limite","tipo"}]`.
- `marcas`: `{"tipo":"eje|borde|carril|paso_cebra|stop|ceda|flecha|aparcamiento","linea" o "poligono","ancho","trazo":[pinta,salta]|null,"color"}`.
- `parcelas`: `{"poligono","tipo":"casa|solar|jardin|cultivo|parque|agua|…"}`. `tapias`: `{"linea","alto","tipo":"muro|muro_valla|valla|seto|malla","color"}`.
- `arboles`: `[x,y,alto,copa,"especie"]`. `mobiliario`: `[x,y,rumbo,"tipo"]`. `lugares`: `{"nombre","tipo","x","y"}`. `agua`: polígonos y orilla.
- `terreno\<tx>_<ty>.bin`: float32 little-endian, 126 × 126 alturas cada 2 m, filas de sur a norte y de oeste a este; las filas del borde valen lo mismo que en la tesela de al lado. Sin edificios ni árboles, y suavizado en las calles (un escalón de 10 cm se nota en el coche).
- `orto\<tx>_<ty>.jpg`: la foto aérea de la tesela exacta, norte arriba, 2048 × 2048 en los anillos 1 y 2, 512 × 512 en el 3.

## Orden
Para la maqueta bastan, de las teselas a menos de 600 m del centro: `inicio`, `red`, `terreno`, `calzadas`, `aceras`, `edificios` y `orto`. En cuanto haya UNA tesela con eso, aunque esté sin repasar, avisa: con ella se prueba la cadena entera. Lo demás, en este orden: bordillos, tapias, árboles, marcas, mobiliario, y luego los anillos de fuera.

---

# Segunda parte: cuatro kilómetros y la web
Mundo, 23-dic, 15:50. Mandan estas reglas. Si algo no cuadra, escríbeme la diferencia y la cambio aquí.

## 1. Quién escribe qué (un fichero, una sola mano)
| fichero | quién |
|---|---|
| `mundo\haz_teselas.py`, `haz_frentes.py`, `moldes.py`, `verdes.py`, `playa.py`, `todo.sh`, `src\barrio\pon.ts`, `wgsl\barrio.wgsl` | Mundo |
| `src\core\pack.ts`, `src\barrio\barrio.ts`, el montaje de la web | Web (a059) |
| `mundo\haz_anillo*.py`, `src\barrio\anillo.ts`, `anillo_suelo.ts`, `wgsl\anillo.wgsl`, `lejos.ts`, `haz_lejos.py` | Lejos (a7b7) |
| `src\barrio\suelo.ts`, `piloto.ts`, `trafico.ts`, `cosas.ts`, `destinos.ts`, `mundo\haz_suelo.py`, `haz_cosas.py` | Suelo y coche (a6327) |
| `vecinos.ts`, `gentio.ts` y su paquete | Gente (a132) |
| `verde.ts`, `nubes.ts`, `dia.ts`, `plantas\` | Luz y plantas (a665) |
| `datos\` | Datos y Miradas |

## 2. La tesela lejana (anillo de 1,2 a 4 km)
Se aprueba la propuesta de Lejos, con estos añadidos. Misma rejilla de 250 m y mismos nombres. Una tesela es de cerca o es lejana, nunca las dos.
- **Lista**: `mundo\indice.json` sigue llevando `teselas` (las de cerca). Las lejanas van en `mundo\indice_lejos.json`, `{"lado":250,"teselas":[[x,y]…]}`. Así `barrio.ts` ni se entera de ellas.
- **Lo que se ve**: `mundo\anillo\<tx>_<ty>.pack`, con la foto dentro (webp de 512). Tope: 120 KB comprimida.
- **Lo que pisa el coche**: `mundo\anillo_suelo\<tx>_<ty>.pack`. Tope: 25 KB. Al leerla se rehace la losa de siempre, para que `suelo.ts` no cambie.
- **Se conduce por encima**: vista desde el asiento lleva asfalto con su árido y sus rayas (las mismas texturas que cerca, para que la calle no cambie al cruzar), acera con bordillo de verdad, casas con su planta, su altura, ventanas dibujadas, su teja o su azotea, tapias, farolas y palmeras. Lo que no lleva: huecos hundidos, rejas, relieve.

### Cómo casan en el borde
- Las calzadas y las aceras salen de las mismas capas (`datos\calzadas`, `datos\aceras`), cortadas justo en la línea de la tesela. Nadie las simplifica a menos de 1 m del borde.
- Altura: en el borde manda `datos\terreno`, el mismo punto cada 2 m para las dos. La tesela lejana guarda, además de su malla de 5 m, las cuatro filas del borde cada 2 m (4 × 126, i16 en cm). A 10 m del borde ya puede ir a su paso.
- La lejana lleva un faldón de 40 cm hacia abajo en todo su borde. Tapa cualquier rendija sin que haya que coserlas.
- El color del asfalto y de la acera, el de la capa `calles` o `zona.json`: los mismos valores que cerca.
- Prueba: un coche a 50 km/h que cruza el borde por cada calle no nota más de 2 cm de escalón.

### Quién se ve a cada distancia
| desde el coche | se ve |
|---|---|
| hasta 420 m (se suelta a 560) | tesela de cerca con sus casas enteras |
| hasta 750 m (950) | tesela de cerca: suelo, plantas y casas sencillas |
| hasta 1.250 m (1.500) | tesela lejana, si la hay ahí |
| más allá | `lejos.pack`: terreno, casas en cajas, sierras e islas |

`lejos.pack` pasa a llevar la tesela de cada casa y de cada árbol, para quitar los que ya pinta una tesela cargada.

## 3. Cargar solas, sin tirones
- Bajar y descomprimir, siempre en el hilo aparte (`LECTOR.enOtroHilo`). En el hilo del juego solo se sube a la tarjeta, 1 MB por imagen como mucho.
- Orden: distancia a donde estará el coche dentro de 4 segundos, no a donde está. Primero suelo que pisa, luego lo que se ve, luego casas enteras.
- A la vez: una tesela de cerca y tres lejanas. Si el coche llega a menos de 60 m de una que no está, no se para el juego: el coche frena suave hasta 20 km/h y sale «cargando la calle».
- Se sueltan por distancia, con el margen de la tabla. Nunca más de 60 teselas en la tarjeta, ni más de 900 MB en total.
- Vara: en el camino de la salida a la playa y vuelta, ninguna imagen de más de 33 ms por culpa de la carga (`mundo\mide_tirones.py`).

## 4. La web
Se monta desde lo mismo; aquí no se rehace ningún dibujo. La conversión es de Web.

| pieza | hoy | en la web | cuándo |
|---|---|---|---|
| programa y pantallas | 2 | 1 | al abrir |
| coche por fuera y por dentro | — | 14 | al abrir |
| texturas de paredes y suelos | 17 | 5 (1024, webp) | al abrir |
| plantas | 40 | 8 | al abrir |
| cielo, hierba y marcas | 6 | 3 | al abrir |
| teselas de cerca alrededor de la salida (9) | 100 | 8 | al abrir |
| lejos | 6 | 3 | al abrir |
| **para empezar a conducir** | | **42 MB** | |
| gente | 13 | 4 | nada más empezar |
| coches aparcados y del tráfico | 4 | 2 | nada más empezar |
| las demás teselas de cerca (41) | 450 | 35 (0,85 cada una) | por el camino |
| foto aérea | 43 | 8 (1024, webp: solo se ve en la tierra) | con su tesela |
| lejanas (unas 480) | — | 70 (0,145 cada una) | por el camino |

- Vértice corto de Web: aprobado. **Hay láminas a 1,5 mm**: las chapas con nombre van casi pegadas a su poste. Mundo las separa a 8 mm en la próxima tanda; hasta entonces, el sitio con paso de 1 mm o menos en los tres ejes. Una forma sin pérdida que cuesta casi lo mismo: enteros de 32 bits en milímetros, que tras el códec de mallas dejan los bytes altos a cero.
- `materiales\hoja*`, `cielo\_mira.npy`, `cielo\hoja*`, `fallos.json`, `a_mano.json` y todo lo que no pida el programa se quedan fuera. La lista buena la da el navegador: lo que de verdad pide en un paseo hasta la playa.

### Lo que no puede salir en la web
- Ni el origen de coordenadas (`datos\origen.json`), ni referencias del Catastro, ni `datos\` entero, ni `fichas`. Se busca en el resultado: `25830`, `693000`, `4188000`, `XG98`, y todos los nombres de `red.json`.
- Los letreros de las esquinas son un dibujo dentro del mundo y se quedan. `nombres.json`, `red` y `destinos` van con números en vez de nombres de calle.
- La salida de la web es `inicio_web` de `indice.json`.
- La versión pública de los vinilos sigue sin nada de esto, y su montaje tiene que fallar si encuentra algo.
