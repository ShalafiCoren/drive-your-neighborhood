# La ficha de una casa

Una por finca: `miradas\fichas\<ref>.json`. La escribe quien mira. `compila.py` la convierte en lo que lee el juego (`datos\fichas\<ref>.json`).

**Privado.** Una casa es forma, color y tapia. En la ficha no va nada de personas, coches, matrículas, nombres, buzones, números de portal, alarmas,
cámaras ni perros, aunque se vean. Las vistas de la calle son solo para mirar y medir: al cerrar la ficha, la captura se vacía (`cierra.py`).

## Cómo se mira
Cada finca tiene su lámina: `miradas\laminas\<ref>.jpg`. Ábrela con Read.
- **Alzado del frente**, con regla. Abajo, metros desde el extremo izquierdo (la línea roja, `x = 0`). A la izquierda, metros de alto sobre la acera.
  La línea roja puede fallar hasta un metro: manda lo que se ve. Si la tapia de esta casa empieza en 0,7, el primer tramo empieza en 0,7.
- **CASA vista desde A**: lo mismo, pero con la regla puesta en la pared de la casa. Solo sale si tiene dos plantas o está pegada a la calle.
- Abajo: la calle tal cual (de hacia 2023), la foto del Catastro (2014) y la aérea. **Manda la de la calle.** La de 2014 sirve para lo que
  tapa un coche y para ver de frente; si la casa ha cambiado, no vale.

**Lee la regla tal como sale.** Lo que está detrás de la tapia (árboles, tejado, chimenea) se ve corrido por la perspectiva; tú apunta la `x` y la `z`
que marca la regla y di en `fondo` cuántos metros por detrás de la tapia está. El programa lo coloca en su sitio.

## El color
Es el color de la pintura **al sol y limpia de sombra**, no el del píxel. Una pared blanca en sombra se ve gris azulada: es blanca.
Usa un nombre de `paleta.json` (míralos en `miradas\paleta.jpg`). Si ninguno se parece, pon un `#rrggbb`. Las muestras de la derecha del alzado
ayudan con el tono, pero no saben si hay sombra.

## Los campos
```
{
 "id": "3279105XG9837G", "calle": "Calle Navalcarnero",
 "seguro": 0.85,                       cuánto te fías de la ficha entera (0 a 1)
 "cambio": "igual|retocada|reformada|nueva",   respecto a la foto de 2014
 "frentes": { "A": {
   "tramos": [ … ],                    la tapia, de izquierda a derecha, sin huecos ni solapes
   "verde":  [ … ],                    plantas que asoman, trepan o cuelgan
   "cosas":  [ … ] } },                lo pequeño que se ve desde el coche
 "casa": { … },
 "nota": "una frase para quien la construye"
}
```
Si un frente sale «sin vista de calle», no lo inventes: `"B": {"sin_dato": true}`. Si se intuye por la aérea o por otra foto, ponlo con `"seguro": 0.4`.

### tramos
`{"de": 0.0, "a": 2.3, "que": …, "alto": 2.1, "color": …, "acabado": …}` (metros; `alto` = lo más alto de la obra, sin plantas)

| `que` | qué es | campos de más |
|---|---|---|
| `muro` | tapia | `base` {`alto`, `color`, `acabado`} = la parte ciega de abajo; `encima` {`que`, `color`} = lo que lleva hasta `alto`. Si es ciega entera, solo `color` y `acabado` |
| `pilar` | pilar o machón de más de 20 cm que sobresale o cambia de color | `remate` |
| `puerta` | puerta de personas | `hoja`, `arco`: true, `tejadillo`: color |
| `cochera` | portón de coche | `hoja`, `hojas`: 1, 2 o 3 (la típica del barrio son 3 hojas en arco), `tejadillo` |
| `seto` | seto sin tapia, o que la tapa entera | `especie` |
| `casa` | no hay tapia: la pared de la casa está en la línea | |
| `hueco` | abierto | |

- `encima.que`: `reja` · `celosia` (bloque calado) · `balaustrada` · `malla` · `brezo` · `canizo` · `lamas` (tablas o lamas, con `rendija`: true si se ve entre ellas) · `cristal` ·
  `chapa` · `lona` (malla de tela verde, blanca…) · `muro_calado` (muro con ventanas abiertas). Si hay dos cosas una sobre otra (celosía y encima reja): `"encima": [{"que": "celosia", "alto": 0.4, "color": …}, {"que": "reja", "color": …}]`, de abajo a arriba.
- `hoja`: `barrotes` · `chapa` · `lamas` · `mixta` (chapa abajo, barrotes arriba) · `malla` · `madera` · `cristal`. Con tela o plástico por detrás: `"forro": color`. `chapa`: hasta qué altura llega la chapa de abajo (en `mixta`). Con `arco`, `alto` es lo más alto del arco.
- `forro_hasta`: si la tela no llega arriba, hasta qué altura llega. `color_chapa`: si la chapa de abajo es de otro color que los barrotes.
- `dibujo` de una reja o de una puerta de barrotes: `puntas` (lo corriente: vertical con punta de lanza; no hace falta decirlo) · `doble` (dos filas de puntas) · `ondas` · `rombos` ·
  `horizontal` · `lisa`. `adorno`: true si lleva en cada paño el rombo de volutas de hierro. De una celosía: `aspas` si no es la de estrella.
- `material` (dentro de `base`, o en el pilar): qué piedra, losa o enlucido es. Los nombres y cómo son, en `miradas\materiales.json`. Si ves uno que no está y se repite, añádelo ahí.
- `panel` {`z0`, `z1`, `color`}: un paño de otro color metido en la tapia.
- `acabado`: `liso` · `rugoso` (gotelé, tirolesa) · `cal` (irregular, cantos redondos) · `bloque` · `ladrillo` · `piedra` (sillares) · `piedra_irregular` · `lajas` · `azulejo` · `mosaico` · `aplacado` · `hormigon`.
- `zocalo` {`alto`, `color`, `acabado`} si abajo hay una franja distinta. `albardilla`: color, si el remate de arriba es de otro color. `tejadillo`: color, si lleva tejas encima.
- `remate` de un pilar: `plano` · `redondo` (cabeza blanda, muy común aquí) · `piramide` · `bola` · `tejadillo` · `pina`.

### verde
`{"que": "buganvilla", "x": 1.2, "ancho": 3.0, "z0": 1.8, "z1": 3.4, "fondo": 0.3, "flor": "fucsia", "denso": 0.9}` · `x` = donde empieza por la izquierda. `z0` = 0 si llega al suelo.
`que`: `buganvilla` `seto` `cipres` `hiedra` `enredadera` `jazmin` `adelfa` `hibisco` `naranjo` `limonero` `olivo` `ficus` `pimentero` `parra` `platanera` `yuca` `cactus` `pino` `araucaria`
`washingtonia` (palmera alta y fina) `canaria` (palmera gorda) `palmito` `arbusto` `arbol` `macetas`. Los árboles de la acera no van aquí (van con la calle).
- `flores` (0 a 1): qué parte de lo que se ve es flor. **Cuéntalo de verdad**: casi todas las buganvillas son hoja parda con un 5 o un 15 % de flor; una seca, 0.
- `follaje`: color de la hoja si no es el corriente de su especie (parda, amarillenta, casi negra). `fruta` (0 a 1) en naranjos y limoneros, si se sale de lo corriente (naranjo .04, limonero .3).
- `denso` (0 a 1): si se ve a través. `seca`, `recortada`, `podado`: true.
- Una planta vista a través de la reja puede ser del vecino o de la medianera: si desde la otra parada cambia mucho de sitio, está al fondo; no la pongas en esta tapia.

### cosas
`{"que": "contador", "x": 0.6, "z": 0.3, "ancho": 0.6, "alto": 0.4, "color": …}` · `que`: `contador` (puertecilla de luz, agua o gas) `farol` `aire` `escalon` `banco`.

### casa
```
"casa": {
 "color": "blanco", "color2": …, "donde2": "planta_alta|recercados|franjas|torre", "acabado": "liso", "zocalo": {…} o nada,
 "cubierta": {"tipo": "teja|plana|mixta", "color": "teja_marron", "aguas": "paralela|perpendicular|cuatro|una", "remate": "blanco", "pretil": 0.5},
 "petos": "blanco",                    los muretes que separan los tejados de dos casas pegadas
 "carpinteria": …, "persiana": …, "reja": …,
 "huecos": [ {"que": "ventana|puerta|balcon|cochera|arco|porche", "x", "z", "ancho", "alto", "frente": "A", "persiana": 0 a 1 (bajada), "reja": true} ],
 "toldos": [ {"x", "z", "ancho", "vuelo", "color", "rayas": color2} ],
 "chimeneas": [ {"x", "z1", "ancho", "color", "fondo", "forma": "torre|tubo|tejadillo"} ],
 "antenas": [ {"x", "z1"} ], "aires": [ {"x", "z"} ], "parabolicas": [ {"x", "z"} ], "placas": 0,
 "igual_que": "<ref>" }
```
`x` y `z`, de la regla del alzado de la CASA si lo hay (entonces `"plano": "casa"` dentro de `casa`); si no, de la del frente, con su `fondo`.
**Casas iguales de una fila:** describe una entera y en las demás pon `"igual_que"` y solo lo que cambia (color de la teja, toldo…).

## Qué importa y qué no
Se pasa conduciendo. Importa, por este orden: qué tapia es (forma, alto, color), la puerta y la cochera, el verde y sus flores, el tejado y su color, el color de la
casa, chimeneas, palmeras. No importa: tiradores, cables sueltos, manchas. Con una precisión de 10-20 cm sobra. Lo que no se ve, no se pone.
