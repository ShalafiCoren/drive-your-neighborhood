# Las casas del barrio: resultado

23-dic-2026, 18:10. Lo que dice «en el mapa» está en la versión final de `mundo\`, montada con mi código de las 17:46.

**Abre `antes-despues.png`**: tres vistas de calle, las mismas a los dos lados.

## Hecho, en el mapa

- **Casas copiadas de su foto.** 1.772 fincas miradas en la foto del Catastro, de 2.655 con edificio; 1.678 con la casa entera a la vista. Las demás se visten con lo visto en las casas de alrededor. Los bloques de pisos no usan esa foto (abajo).
- **Fachadas nuevas:** porches hondos, arcos, terrazas metidas, balcones, galerías, contraventanas, toldos, pérgolas, barandillas de azotea, chimeneas, antenas y canalones.
- **Tapias:** 4.584 frentes en 2.371 fincas. En 1.105 fincas la tapia sale de su propia foto (944 del Catastro, 161 de la calle); en el resto es prestada o compuesta. Quité ocho dobles. Las lonas y las mallas ya dejan ver detrás.
- **La torre alta de balcones redondos,** a mano (`torres.py`).
- **Arreglos vistos desde el coche:** la raya de cielo bajo el alero, el alero que cruzaba la pared de al lado, las paredes largas sin ventanas, la tapia que tapaba la plaza de la iglesia.

Revisión final: 17 vistas del camino a la playa, más la iglesia, la torre y la casa del alero. No vi nada roto.

## La prueba a ciegas no se pasa

Ocho casas al azar, foto y juego juntos. Un ayudante que no sabía nada acertó cuál era la falsa **en las ocho**. En cuatro, al momento; en tres, mirando un poco; en una, no lo notaría desde el coche. Llegó con el mapa ya cerrado, así que nada de esto está arreglado. Por orden:

1. **Teja y piedra sin relieve.** Falta canto curvo en alero y cumbrera, y sobra contraste entre tejas. La piedra se repite.
2. **Casas como cajas lisas.** Faltan tejados a dos aguas donde los hay, alero y volúmenes.
3. **Piezas que no encajan con su foto.** El brezo sobresale de los pilares; una farola parece atravesar un balcón; murete con pilares donde la tapia es corrida.
4. **Ventanas y puertas sin fondo.** Rectángulo negro o panel blanco bajo la persiana. Faltan marco, reflejo y tirador.
5. **Todo limpio y de un solo tono.** Faltan suciedad al pie, chorretones, número y buzón (inventados).

Y un fallo de método: **las lamas de los paneles salen siempre tumbadas** y en las tres fotos eran de pie. El vistazo no apunta el sentido. `tapias.py` ya sabe ponerlas de pie (`vertical`); falta decírselo.

## Lo primero, si se retoma

1. **573 tapias ya miradas no están en el mapa.** Se miraron después de la última pasada de `viste.py`. Basta pasar `guiones-miradas\viste.py`, `mundo\haz_frentes.py` y `mundo\haz_teselas.py`: unos siete minutos. En la prueba a ciegas, al menos tres de las ocho casas (02, 05 y 06) llevaban una tapia que no era la suya.
2. **Los bloques de pisos no leen su foto.** `casas.py` se salta lo visto cuando `de_piso`: el bloque de la prueba es de ladrillo ocre con barandillas y sale blanco con balcones de obra. Afecta a los que no tienen ficha a mano.
3. Las lamas de pie, y después los cinco puntos de arriba.

## Otras cosas que no están

- El muro que rodea la esquina del club y el de junto a la iglesia. El arreglo está en `taller\tapias.py`, sin mirar y sin poner: llegó con el mapa cerrado.
- Tejadillo de portada con teja curva, pilastras, frontones, y el porche que vuela por delante de la pared (el Catastro no lo dibuja; el láser sí lo ve).
- Piezas repetidas como instancias y versión sencilla a partir de 60-80 m: hoy el cambio a la sencilla es a 260 m.
- Unos treinta colores de toldos y recercos, puestos a ojo. Dos fincas de la hoja 146 (fotos 4 y 9) están mal apuntadas.

## Medidas

Generador de las 15:53 contra el final, con los mismos datos. 34 teselas alrededor de la salida:

| | antes | ahora |
|---|---|---|
| Peso | 264,8 MB | 269,6 MB (+1,8 %) |
| Triángulos en la salida | 931.139 | 1.006.504 (+8 %) |
| Triángulos en la avenida | 1.082.831 | 1.100.058 (+2 %) |
| Triángulos en una calle | 582.698 | 638.287 (+10 %) |

Milisegundos por imagen, a 1600 × 900, dos pasadas: de 4,5 a 8,7 antes y de 4,3 a 8,6 ahora. La tarjeta tenía otros trabajos: la diferencia no se distingue del ruido.

## Para seguir

1. Se cambia en `taller\`, nunca en `mundo\`.
2. `compara.py casas/taller 0_-2 --guarda casas/teselas` levanta una tesela de prueba. `ver.py` le hace una foto (antes, `servidor.mjs` y `estudio.sh`).
3. `a_ciegas.py 12` monta otros ocho pares a ciegas; `mide_ms.py` repite la medida (antes hay que levantar otra vez `viejas\` con `compara.py casas/antes … --guarda casas/viejas`).
4. `pon.py` pasa el taller a `mundo\` y guarda lo anterior en `antes\<hora>\`.

**No borres `vistazo.json`**: lo leen `mundo\fachadas.py`, `mundo\haz_teselas.py` y `guiones-miradas\viste.py`. Los `vistazo\r_NNN.json` son su original.

Sin lo apuntado en `SOBRA-YA.txt`, la carpeta ocupa 9 MB. No hay ningún modelo.
