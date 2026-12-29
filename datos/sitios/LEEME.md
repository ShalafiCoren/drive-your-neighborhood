# Fichas de los sitios que cualquiera reconoce

Las escribe «barrio-miradas» (y sus ayudantes) desde `miradas\sitios\<id>.txt` con `guiones-miradas\sitio.py`. No se editan a mano.
Una por sitio: `datos\sitios\<id>.json`. La lista entera, con lo que falta: `miradas\sitios\lista.txt`.
De 0 a 1,2 km las monta Mundo; de 1,2 a 4 km, barrio-lejos.

Metros del mapa, los de `datos\origen.json`: X este, Y norte. `z` es altura sobre el suelo del sitio. Colores de pintura (lo que se pone en el material), no los del píxel de una foto al sol.

| campo | qué es |
|---|---|
| `id`, `nombre`, `tipo`, `zona`, `orden` | `zona`: cerca o lejos. `orden`: 1 lo que más se reconoce |
| `sitio` | centro, [x, y] |
| `fincas` | referencias del Catastro que ocupa |
| `sustituye` | true: sobran los volúmenes del Catastro de esas fincas. false: la ficha solo añade piezas encima |
| `inconfundible` | una frase: lo que hay que ver desde el coche. Si solo da tiempo a una cosa, esta |
| `colores` | nombre: color |
| `volumenes` | los cuerpos, en metros del mapa (abajo) |
| `caras` | las fachadas, con el idioma de piezas de `datos\tipos_casa.json` (abajo) |
| `sueltos` | lo que no es pared: cruz, campana, reloj, aspas, mástil, bandera, escultura, avión, barco, palmera, farola, banco, torre de luz… |
| `carteles` | texto de verdad del rótulo, con su letra y colores |
| `suelo` | plazas y pavimentos: `poligono`, `color`, `dibujo` |
| `vistas` | desde dónde se compara: `desde` [x, y], `rumbo` (0 norte, horario), `se_ve` |
| `fotos` | rutas para mirar. Son para mirar, no van de textura en el juego |
| `seguro` | 0 a 1. Lo que no se ha visto va en `sin_dato` |

## volumenes
Todos llevan `color` y, si hace falta, `acabado` y `techo` (color de la tapa).
- `prisma`: `poligono` [[x, y]…], `z` [abajo, arriba]
- `cilindro`, `cono`: `centro`, `radio` (y `radio_arriba` si se estrecha), `z`
- `cupula`: `centro`, `radio`, `z` [arranque, cima]
- `piramide`, `cuatro_aguas`: `poligono`, `z` [alero, cima]; `cuatro_aguas` puede traer `cumbrera` [[x, y], [x, y]]
- `dos_aguas`: `poligono`, `z` [alero, cima], `cumbrera`
- `monton`: `poligono` del pie, `z` [0, cima], para sal o tierra
Los tejados traen `teja` (color) y `alero` (cuánto vuela).

## caras
`linea` [[x, y], [x, y]]: el pie de la fachada, de izquierda a derecha mirándola desde fuera. `piezas`: igual que en `tipos_casa.json`.
`x` a lo largo de la línea desde la izquierda, `d` hacia dentro (negativo: sale hacia fuera), `z` desde el suelo.
