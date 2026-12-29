# Una calle, de principio a fin

Para quien mira una calle. Hay 138 fincas hechas así. Antes de empezar lee: el principio de `corta.py` (la notación, entera) y dos calles ya escritas, que son tu modelo:
`miradas\calles\mostoles_este.txt` (hileras de casas estrechas) y `miradas\calles\mirador_este.txt` (casas anchas, sueltas y nuevas). Las cosas de la calle: `mostoles_extra.txt`
y `navalcarnero_extra.txt`. Si te falta un campo, `FICHA.md`.

## Las reglas, primero
- **Es un barrio donde vive gente.** No escribas personas, coches concretos, matrículas, nombres, buzones, números de portal, alarmas, cámaras ni
  perros, aunque se vean. Ni nombres de empresas, ni teléfonos: un anuncio se describe por su forma y su color.
- La vista de la calle (`pasea.py`) es para mirar y medir, a ritmo de persona: **como mucho cuatro paradas cada vez; las miras, escribes sus fichas y entonces pides las cuatro
  siguientes.** Nunca un bucle, nunca una calle entera de golpe. Si dice que otro está paseando, espera. Si un servicio dice que no, no se rodea: se deja y se apunta.
- Todas las casas valen lo mismo: de un extremo a otro, al mismo paso.
- Escribe solo `miradas\calles\<calle>.txt` y `miradas\calles\<calle>_extra.txt`, y láminas en `miradas\laminas\` con un prefijo tuyo. No toques guiones ni textos de otras calles, ni
  `datos\`. No compiles (`compila.py` lo pasa quien te lanzó). Nada de borrar. No escribas a otros agentes: todo va en tu respuesta final.
- Bash desde la carpeta del proyecto, con `export OPENBLAS_NUM_THREADS=4 PYTHONUTF8=1 MSYS_NO_PATHCONV=1` y `P="python -I"`. Solo para `pasea.py`:
  un Python con Playwright y `-I`, en segundo plano. Nada en pantalla. Si necesitas un guion de usar y tirar, a tu carpeta temporal.

## Los pasos
`CALLE` es el nombre corto de `paradas.json` (cies, mauricio, tabarca…).

1. `$P guiones-miradas/lista.py CALLE` — las casas en orden, con sus frentes, su línea del mapa y desde qué parada se ven. Metros del mapa: x al este, y al norte.
2. `pasea.py miradas/vistas/paradas.json CALLE 1-4` — cuatro paradas, cuatro miradas cada una (`d1 d2` a un lado, `i1 i2` al otro). Tarda minuto y medio.
   `hoja_miradas.py miradas/laminas/X_h1.jpg 2 800 CALLE_001_d1 CALLE_001_d2 …` las junta para verlas con Read. Míralas primero: te dicen qué hay.
3. `tiras.py X_n "x0,y0;x1,y1" 11 100 -.5:5.2` — el alzado con regla de una fila de casas: la línea va del principio del primer frente al final del último, **de izquierda a derecha visto
   desde la calle** (como sale en `lista.py`). Salen hojas de dos tiras de 11 m; `s` es metros desde el principio de la línea y `z` el alto. Léelas todas: de aquí sale la ficha.
   Lo que en la línea larga empieza en `s0` se escribe tal cual, con `r s0` detrás de `f X` (s0 = donde empieza ese frente en la línea larga).
4. Por dónde va la tapia de verdad: `aerea.py miradas/laminas/X_a.jpg x0,y0 x1,y1 -2:44 -3:4 32` gira la foto aérea de 2025 con tu línea en rojo (la calle, abajo; `d` + es hacia la
   calle). La foto está inclinada: lo alto sale corrido. Por cada metro de alto hay que quitar (este, norte): (0,04 −0,19) si x está entre 0 y 250; (−0,14 −0,20) entre 250 y 500;
   (−0,19 −0,19) entre 500 y 750; (0,15 −0,18) entre −250 y 0. Mide por el pie. Segunda prueba, en la tira: si el pie de la tapia sale por debajo de z = −0,1, la tapia está más cerca
   que la línea. Si se aparta más de 0,3 m, `corre.py 3276414:A=.5` escribe la línea buena (`L`). Hazlo **después** de escribir la ficha y de pasar `fija.py`.
5. Escribe la calle en `miradas\calles\CALLE.txt` y pásale `corta.py miradas/calles/CALLE.txt`: dice qué no entiende. Cada ficha lleva su línea `k` y su nota `n`.
   Después `fija.py` (guarda desde dónde se leyó) y otra vez `corta.py`.
6. Compara: `ficha.py mira 3276414 3276413 --junta miradas/laminas/X_f1.jpg` pone la foto arriba y tu ficha dibujada debajo. Míralas todas y corrige: un tramo que falta, un alto, un
   color, una planta. Los desfases a lo ancho de menos de un metro son de la foto y no importan.
7. Colores: la foto sale oscura y azulada. `tonos.py LAMINA s0 z1 ppm blanco:s0,s1,z0,z1,p90 nombre:s0,s1,z0,z1 …` compara con algo blanco que tenga la misma luz y da el color de
   verdad. En la tira de abajo de una hoja, z1 = 10.92 si mediste con −.5:5.2. Una pared blanca es `blanco`; lo que no esté en la paleta (`paleta.py`), en `#rrggbb`.
8. El suelo y lo suelto: `pie.py miradas/laminas/X_p.jpg "x0,y0;x1,y1" 0:30 6.5 50` da la calle vista desde arriba junto a esa línea (`d` = metros desde la línea hacia la calle).
   Con eso escribe `miradas\calles\CALLE_extra.txt` con la forma de `mostoles_extra.txt`: la cabecera `#h`, las líneas `#l`, el corte de la calle `#p` (ancho y color de acera, bordillo,
   aparcamiento, raya, carril…) y las cosas: farolas, postes, cables, señales, tapas, contenedores, árboles de la acera, parches. `cosas.py miradas/calles/CALLE_extra.txt CALLE` lo prueba.
   Los pasos de cebra, los ejes y los bordes pintados ya están: no los repitas.

## Qué se nota desde el coche
Por orden: la forma y el alto de la tapia, su color y su piedra; la puerta y la cochera; el verde y sus flores; la tela o la chapa de detrás de la reja; el tejado; el color de la
casa; toldos, chimeneas, palmeras (las altas se ven desde tres calles más allá: con `P`, por su sitio en el mapa, sacado de la aérea o de dos miradas). Donde no hay tapia que tape, la
fachada entera: ventanas, balcones, persianas, con su sitio y su tamaño.
Lo que no se ve no se inventa: `sin B`, o el número de seguro más bajo. Si un número sale de un coche que tapa, dilo en la nota.
La nota `n` es para quien la construye: una o dos frases con lo que hace distinta a esa casa.

## Al acabar
Di en menos de quince líneas: cuántas casas, cuáles con poca seguridad y por qué, qué no se veía, qué has tenido que inventar en la notación, y qué se reconoce más de esa calle.
Y la lista de tus láminas y de las capturas de tu calle que ya no hacen falta.
