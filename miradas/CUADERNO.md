# Cuaderno de «Miradas»

Para quien siga. Al día del 23-dic, al parar el proyecto.

## Qué hay

| qué | dónde | cuánto |
|---|---|---|
| Fichas de casa hechas mirando la calle | `datos\fichas\` (las escribe `compila.py`), texto en `miradas\calles\*.txt` | 164 bloques o fincas |
| Tapias copiadas de la foto del Catastro de cada casa | `datos\supuestas\` (`de: "foto"`) | 944 |
| Tapias prestadas de un vecino | `datos\supuestas\` (`de: "supuesta"` y otras) | 728 |
| Suelo de las calles medidas | `datos\calles\` | unos 1,7 km de calle |
| Suelo puesto con la costumbre de la zona | `datos\calles_supuestas\` | 44,3 km, 210 calles |
| Sitios que cualquiera reconoce | `datos\sitios\`, guion de cada uno en `miradas\sitios\<id>.py` | 28 de los 43 de la lista (32 ficheros: las torres del paseo son seis) |
| Fotos de fachada del Catastro (servicio público) | `miradas\bajado\catastro_foto\` | unas 3.200 |

Casas con su tapia de verdad (ficha o foto), por distancia al centro del mapa de fichas: a menos de 300 m, 68 %; de 300 a 600, 68 %; de 600 a 900,
55 %; más allá, 6 %. Es la cuenta que impide que un círculo de detalle señale una calle: se vuelve a hacer cada vez que se añaden fichas.

Cómo se escribe cada cosa: `guiones-miradas\FICHA.md` (casas), `CALLE.md` (suelo), `SITIOS.md` (sitios). La notación corta, en la cabecera de `corta.py`.

## Cómo se rehace todo (siempre con el Python de `requirements.txt`, `-I -X utf8` y `OPENBLAS_NUM_THREADS=4`)

1. `corta.py miradas\calles\<calle>.txt` pasa el texto a `miradas\fichas\<ref>.json`.
2. `fija.py`, y otra vez `corta.py`: coloca las tapias en su línea de verdad.
3. `compila.py`: escribe `datos\fichas\`. Pone antenas y chimeneas encima de su tejado y no deja pasar huecos imposibles.
4. `cosas.py <calle>_extra.txt`: escribe `datos\calles\`.
5. `viste.py` (tres minutos): escribe `datos\supuestas\` con `casas\vistazo.json`. **El vistazo trae ya 1.772 casas, 1.668 con su tapia, y al mapa del 23-dic
   solo entraron las 1.164 primeras**: con volver a pasarlo se ganan cientos de tapias de verdad sin mirar ni una foto más.
6. `viste_calles.py` (dos minutos): **siempre después de `viste.py`**, porque usa las cocheras.

Comprobar: `mira_foto_y_tapia.py SALIDA azar 16 SEMILLA` (foto encima, tapia dibujada debajo), `mira_calles_supuestas.py SALIDA X Y RADIO`,
`comprueba_sitio.py <id>`.

## Lo que falta, por orden

1. Pasar `viste.py` y `viste_calles.py` con el vistazo entero (cinco minutos).
2. Los arreglos de casas de más abajo que no llevan «hecho». Los demás ya están en los textos y pasan `corta.py`, pero **falta pasar `compila.py`**
   (el mapa del 23-dic lleva las fichas de las 16:38, sin ellos) y mirarlos otra vez al lado de su foto.
3. Bajar y mirar las fotos del Catastro del este (el barrio de la playa): se pidieron 450 de 1.554 y se paró. Sigue donde lo dejó:
   `baja_fachadas.py 694 4187 695 4188`, luego `694 4188 695 4189`, `693 4189 694 4190` y `692 4186 693 4187`. Para las calles por las que más
   se pasa en toda la zona de 4 km: `baja_fachadas.py 689 4183 697 4192 --junto primary secondary tertiary` (unas 1.200 fotos).
4. Los quince sitios sin ficha. Lo que ya se sabe de cada uno: `miradas\sitios\falta_norte.txt` y `sin_hacer_sur.txt`. El que más se reconoce y no
   estaba en la lista: el Real Club de Regatas. `academia` se queda sin modelar: es la base aérea, la foto oficial la tapa a propósito y la ficha
   es casi todo suposición.
5. Fichas de casas, repartidas por igual en toda la zona: el paseo y la primera línea, los dos extremos de la avenida, las calles que llevan a
   los sitios y una de cada cuatro calles sueltas. Nunca más densas en un punto que en otro: un círculo de detalle señala una calle.
   Calles que se quedaron a medias al parar: Tabarca (paradas 005 a 013), Cíes sur (005 a 008), Menores, Mauricio y Alborán.
6. En la avenida que baja de la rotonda al mar: acera de cuadros gris y crema a los dos lados, con una tira de tierra de medio metro entre la acera
   y el bordillo, y raya amarilla pálida pegada al bordillo. No está en ningún fichero. Tabarca y Menores: medidas y pasadas a `barrio-datos`.

## Lo que se ve mal en el juego (versión de las 18:14, comparada con la foto en 29 puntos)

Se reconoce casi todo. Lo que señalaría un niño, por orden. Los puntos son metros del juego:
1. Bloques amarillos junto a la rotonda (489,-530 y 539,-558): en las terrazas de esquina se ve el cielo a través del edificio, y barandillas y placas
   blancas flotan. Basta un fondo liso a 1,2 m detrás de cada terraza.
2. El club (869,-928): su edificio ya está, pero la tapia blanca de antes sigue delante y le tapa la puerta y los peldaños.
3. La rotonda de la palmera: faltan el anillo rosa y el bordillo a tramos azules y blancos, que es lo que más la distingue.
4. El paseo (1130,-735): la raya del centro hace una S. En la foto va recta.
5. Una lengua de arena sin bordillo en la esquina de 655,-640.
6. En la avenida del mar no hay farolas ni las palmeras datileras del solar, y la acera es gris lisa (es de cuadros gris y crema).
Cómo se comprobó: `mundo\foto_dentro.py SALIDA.png x,y,rumbo …` y, al lado, la misma vista de la calle.

Antes de dar por buena una versión, la prueba del interior: `guiones-miradas\juego\foto_v.py VERSION SALIDA.png x,y,rumbo …` y `mide.py`. La 18:02
dejaba el salpicadero y la pantalla en negro desde el segundo salto (12 de 12); la 17:40 y la 18:14, nunca (31 y 26 fotos). La primera foto siempre
sale bien: con una sola no se ve el fallo.

## Arreglos de casas

Los encontró quien repasó. **Hechos en el texto el 23-dic** (falta `compila.py`): 4, 5, 7, 9, 10, 13, 20, 22 y 23.
**A medias, con lo que les falta**: 1 (barandilla y pérgola de la azotea), 3 (la persiana de detrás), 6 y 14 (los arcos de hierro), 8 (los cuatro
pilares a la vista), 11 (la puerta), 12 (la banda blanca), 15 (los tejadillos), 17 (el aro), 19 (el dibujo de arcos), 21 (el cenador) y 24 (el
cobertizo). **Sin tocar**: 2, 16 y 18. Casi todo lo que falta pide claves nuevas en `corta.py`. Nadie ha mirado aún estos cambios junto a la foto.

`x` son metros a lo largo del frente y `z` alto sobre la acera, en la regla de su lámina. Se cambian en
`miradas\calles\*.txt`. Las siete cifras son el principio de la referencia.

1. 3576323 B: barandilla de cristal en la azotea (x 1,2–7,7; z 3,75–4,45); pérgola de vigas negras (x 2,4–6,0, hasta z 5,2); dos persianas negras (x 1,8–2,55 y 2,9–3,25; z 2,3–2,9).
2. 3279121 B: la casa es rojo ladrillo con recercos blancos y teja roja.
3. 3279104 A: el portón va de 23,1 a 25,95, con chapa de 0,45 m abajo; detrás, persiana crema de garaje (x 24,85–26,5).
4. 3279121 B: el brezo no es de este frente (va por el lado de la avenida). Aquí, brezo bajo marrón claro en x 8,6–12,3; z 2,0–2,2.
5. 3378515 B, portada: pilares en −1,25…−0,4 y 1,9–2,75, abierta hasta 2,65, dintel de 25 cm y tejadillo rojo de −1,1 a 2,95 (z 2,9–3,35).
6. 3178607 A: limonero en 5,4–7,0 (z 2,3–4,0); buganvilla carmesí x 1,7–4,4 (z 2,1–2,7); doble arco de hierro sobre la cochera, x 3,5–5,6, hasta 2,62.
7. 3279119 A: banda gris parda de 24 cm (x 0,3–2,9 y 5,55–6,75; z 1,88–2,12), teja roja, alto de unos 2,2.
8. 3179307 A: el seto empieza en 1,0 y deja ver la celosía blanca (z 0,5–1,0) y cuatro pilares (x 0,65; 3,55; 6,35; 10,3).
9. 3179307 B: el seto, desde z 0,5; mata sobre la puerta en x 1,6–3,8 (z 2,1–3,1).
10. 3279109 A: la reja de 4,65–6,6 es negra con tela verde rota; buganvilla fucsia con un 15–20 % de flor; alto de unos 2,3.
11. 3178619 A: seto artificial hasta 2,0 con 25 cm de puntas por encima; la puerta, cerrada hasta 0,92 y luego lamas; panel blanco metido en z 0,6–1,07.
12. 3179319 B: el travertino sigue por debajo de los pilares; banda blanca en z 1,27–1,45; balaustres de 0,55–0,6.
13. 3178614 A: celosía de rombos finos de plástico en x 0,3–1,75 y 3,45–5,45 (z 1,0–1,93), y también en la mitad de arriba de la puerta.
14. 3179311 A: doble arco de hierro negro x 2,65–4,3, hasta 2,52; puerta de 1,5–1,82; dos ventanas en x 0,63–1,17 y 1,95–2,5 (z 1,5–2,05).
15. 3577311 A: los dos primeros paños, base de 1,0 y alto 2,35; los tejadillos tapan también los pilares (x −0,2–3,9 y 10,3–13,1; z 2,25–2,8).
16. 3178624 A y 3178619 A: arco de ladrillo sobre la puerta (x 2,3–3,35, z 2,2–2,65; y x 2,1–3,1, z 2,0–2,43).
17. 3179314 B: 45 cm de losa gris clara abajo y crema solo en z 0,2–0,7; doble aro de hierro blanco x 0,28–1,78, hasta 2,43; árbol oliva oscuro.
18. 3577309 A: cuerpo bajo de techo plano x 1,1–3,65, hasta 2,5; bajante negra en x 13,3 (z 1,8–5,9); chimenea baja y dos antenas en x 4,4–5,1.
19. 3178602 A: celosía seguida de 1,1 a 6,4 (z 1,95–2,23), con dibujo de arcos.
20. 3279121 B: los pilares de la puerta, de ladrillo pardo hasta arriba.
21. 3378515 B: cenador de tubo x 13,6–16,0 (z 2,3–2,9); chimenea en 15,0–15,35.
22. 3279114 A: puerta recta con puntas; reja de la derecha de ondas, x 4,5–6,35; ventana de 0,54 × 0,65.
23. Costados de 3178614 (balaustres y celosía hasta 1,9) y de 3178619 (malla con seto artificial).
24. 3279121 A: la antena de 20,4 es la de 11,3 repetida; cobertizo de techo claro x 4,3–7,2 (z 2,1–2,55).

Se repite: los altos salen entre 10 y 30 cm de más (3279119, 3279109, 3279121 B, 3178614, 3279114), y lo que más se reconoce se queda en la nota
porque no hay clave para ello: arcos de ladrillo, aros de hierro sobre la puerta, pérgolas y barandillas de azotea. Merece la pena añadirlas.

## Las fuentes, medidas

- **Foto de fachada del Catastro**: la mejor para casas. Una por finca, servicio público, sin clave. De hacia 2014. Casi todas las fincas la tienen.
- **Foto aérea oficial (PNOA)**: 15 cm por píxel, de 2025. Es la más nueva: si no coincide con otra, manda ella.
- **Vistas de calle de Apple**: solo para mirar y medir, de una en una. Tienen dos pasadas, y se distinguen por el cielo: nublado, la nueva; azul fuerte, la vieja.
- **Láser (LiDAR) de 2016**: altos de los edificios.
- **KartaView**: unas pocas de 2022 en la avenida, con licencia abierta. **Commons**: casi nada de la zona.
- **Avisos al medir**: la cámara de Apple sale corrida hacia 1,3 m al este y 0,4 al norte del Catastro, y `mide_sitio.py` no resta los 1,35° del norte del
  mapa: con dos esquinas del Catastro se encaja. La foto aérea corre los tejados altos hacia el norte (de 7 a 12 m en torres de más de 40 m). El
  Catastro mide a veces el alero o el patio, no la pared, y sus fotos son de 2014: hay torres repintadas después.
- **Lo que mejor mide un edificio**: ajustar varias fotos a la vez con esquinas del Catastro y enderezar la fachada con una regla en metros. Lo hacen
  `guiones-miradas\camara\junta.py` y `foto.py recti`; después, `miradas\sitios\_pinta.py` pone la ficha junto a la foto.
- `planta.py --puntos` solo funciona con el rasterio de `requirements.txt`; con otro dio un error.
- **Google**: contestó que no (403) y no se insistió. **Mapillary** pide cuenta: no se usó.

## Privacidad

En las fichas no hay personas, matrículas, buzones, nombres, alarmas ni perros; `compila.py` no deja pasar esas palabras. Las capturas de mapas de
otros se vacían al cerrar (`cierra.py`). Al parar, 23-dic a las 18:25: ninguna captura con imagen en `miradas\vistas\`. Las cinco fotos
libres de Commons en las que salía gente ya no están (iglesia de San Pedro 01, 02, 03 y 09; Club Náutico 03). No salen a la web ni las fichas ni las referencias.
