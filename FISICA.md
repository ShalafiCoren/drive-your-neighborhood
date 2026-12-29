# El coche y el suelo de «Tu barrio»

Estado del 23-dic-2026 a las 18:30. La web se entregó a las 18:21 y desde entonces no he cambiado nada del juego. Todo lo medido aquí es con ese mapa, salvo donde pone otra hora.

| qué | dónde |
|---|---|
| los números del coche, cada uno con su fuente | `drive-your-tesla/src/physics/params.ts` |
| de dónde sale cada número y qué se probó | `drive-your-tesla/docs/fisica_tesla.md` |
| suelo, muros, puentes y final del mapa | `drive-your-tesla/src/barrio/suelo.ts` |
| el robot, la ayuda para niños y los coches que circulan | `piloto.ts`, `ayuda.ts` y `trafico.ts`, en la misma carpeta |
| destinos, flecha y avisos | `destinos.ts`, `flecha.ts` y `letrero.ts` |
| calles, muros y suelo, en datos | `mundo/haz_suelo.py` → `mundo/suelo/` |
| farolas, señales y coches aparcados | `mundo/haz_cosas.py` → `mundo/cosas/` |
| lo que se pone a mano (13 destinos, farolas, cosas) | `mundo/a_mano.json` |
| pruebas del mapa | `registros/fisica/` |

## Los números del coche

Hay seis coches: el Model 3 de 2024 y el anterior, cada uno en trasera, Gran Autonomía y Performance. El barrio arranca con el Performance de 2024, aceleración «estándar», tope de 50 km/h, golpes flojos y la ayuda para no salirse apagada.

En `params.ts` cada número lleva una marca:

- **Una fuente** (`[T]` Tesla, `[EPA]`, `[AB]`, `[BV]`…): dato publicado. No se toca.
- **`[cal]`**: ajustado para que el coche mida lo que miden los ensayos.
- **`[est]`**: estimado, porque nadie publica el dato. Es lo que se puede afinar.

Medido hoy a las 18:25 en seco, con la batería al 90 % y toda la potencia. Con asterisco, el valor real es una estimación.

| | 0-100, s | real | 100-0, m | real | lateral, g | real | punta, km/h | real |
|---|---|---|---|---|---|---|---|---|
| 2024 trasera | 6,32 | 6,3 | 38,3 | 38,4 | 0,85 | 0,85 | 201 | 201 |
| 2024 Gran Autonomía | 4,50 | 4,5 | 36,8 | 37,0 | 0,87 | 0,88 | 201 | 201 |
| 2024 Performance | 3,31 | 3,2* | 35,7 | 36,0* | 0,95 | 0,95 | 262 | 261 |
| anterior trasera | 6,31 | 6,3 | 34,3 | 34,4 | 0,90 | 0,90* | 224 | 225 |
| anterior Gran Autonomía | 4,53 | 4,5 | 34,5 | 35,3 | 0,90 | 0,90* | 233 | 233 |
| anterior Performance | 3,67 | 3,6 | 34,6 | 35,0 | 0,96 | 0,955 | 260 | 261 |

Qué número se toca para cada cosa:

| para cambiar | número |
|---|---|
| la aceleración | `motors` (par, potencia y caída); los modos, en `ACCEL` |
| la frenada | `tyre.muX`; los discos, `brakeFront` y `brakeRear` |
| el agarre en curva | `tyre.muY` |
| que se vaya de morro o de cola | `tyre.peakY`, delante y detrás |
| cuánto se inclina | `spring` y `bar` |
| cuánto bota | `damperBump`, `damperRebound` y `damperLow` |
| lo que retiene al soltar el pedal | `regenPull` y `regenPower` |
| teclado, mando y volante | `HANDS` y `STEERING` |

Después de tocar algo, desde `drive-your-tesla`: `node test/fisica.medidas.ts nuevo` y `… anterior` (la tabla de arriba, medio minuto), `node test/fisica.aguante.ts` (hoy, 130 bien y 0 mal) y `node test/fisica.mandos.ts` (28 y 0).

## Los números del barrio

| qué | valor |
|---|---|
| robot, `RITMO` | 50 km/h de tope y 30 en los cruces; 2,1 m/s² de lado; acelera a 1,5 y frena a 1,7 |
| ayuda para niños, `AYUDA` | empieza a 5 km/h; frena a 2,2 m/s² para una curva o una acera, y a 4 para un choque |
| coches que circulan, `TRAFICO` | salen a 1,5 m/s², frenan a 2,2 y, si no hay otra, a 7,5; siguen al de delante a 1,3 s |
| calle que aún no ha cargado, `ESPERA` | frena a 1,8 m/s² hasta 20 km/h y espera a 7 m |
| final del mapa, `LINDE` | frena a 2,6 m/s², va al paso desde 13 m antes, y la valla está a 1,5 m del borde |
| teselas, `ALCANCE` | se piden a 260 m y se sueltan a 620 |

## Qué queda por afinar en el coche

1. **La versión del coche.** Es un Model 3 de 2024, pero no se sabe cuál de los tres. Se cambia en `src/barrio/pon.ts`, dentro de `ajustes`, con `version: 'trasera'`, `'autonomia'` o `'performance'`.
2. **La suspensión.** Muelles, estabilizadoras y amortiguadores son estimados. Están puestos para unos 3° de balanceo por g y para que el coche no bote.
3. **Las inercias**, estimadas: 3.050 a 3.180 kg m² al girar.
4. **El mojado.** El agarre sale de pruebas de neumáticos. No hay ensayo del coche en mojado.
5. **El Performance de 2024.** No encontré ensayo europeo: sus 3,2 s y sus 36 m «reales» son estimados. El juego tarda un 3,3 % más en el 0-100.
6. **La Gran Autonomía anterior** hace el 60-100 en 1,99 s. El ADAC midió 2,1 en la de 2024, que lleva los mismos motores. Es la mayor diferencia de todas: 5,5 %.
7. **La ayuda para niños** solo se ha probado con niños simulados. Con niños de verdad, lo primero que habrá que ajustar es `toca` (cuánto volante hace falta para que se aparte) y `terco` (cuánto hay que insistir para que se rinda).

## Lo que falla en el mapa

**Final del mapa.** 168 calles se salen del mapa y 161 tienen más de 12 m dentro. Las recorrí a fondo: en ninguna cae el coche ni pasa la valla. En 147 sale el aviso; en las otras 14, el coche choca antes con algo. Llega a la valla en 132, y en 120 da la vuelta en menos de 40 s con una maniobra fija. En las otras 12 queda la tecla R, que funciona desde todas las calles menos una.

**«Volver a la calle» (tecla R).** 461 veces, 161 de ellas desde el borde:

- Una lo deja 5 m fuera del mapa, en la punta sur de la autopista, (−3021, −4996). No se cae y vuelve a entrar conduciendo hacia dentro. Arreglo: en `carrilDe` de `suelo.ts`, justo después de `p = this.enTramo(q.t, q.s)`, saltar el sitio si `this.fuera(p.x, p.y)`. Sin probar.
- Siete lo dejan entre 0,3 y 1,3 m fuera del asfalto pintado. Arranca igual.

**Freno de «Cargando la calle».** Llega a 4,0 m/s² y `test/barrio_anillo.ts` pide menos de 4: 8 bien, 1 mal. La causa es el −4,5 de `modera`, que comparten la carga y el final del mapa. Arreglo: pasarle el límite, 3,5 para la carga. Sin probar.

**Puentes.** De 29, 25 limpios. Dan golpes o pierden al robot (−3873, 3473), (−3811, 3556), (1766, 3119) y la salida del de (−3930, −1508).

**Calles por debajo de un puente.** De 41, 39 limpias. En (−2439, −138) roza cuatro veces y pasa. En (−1591, 214) se queda parado 40 m antes.

**Escalones.** 833 km de calles mirados metro a metro: ningún sitio sin suelo. Hay 40 escalones de más de 15 cm en medio metro, casi todos en caminos de tierra. El peor, de 61 cm, en (−188, 3077).

**Cruces entre el centro y el anillo, sin terminar.** Son 101 y 4 están cortados. La red entera no da escalones ni huecos en ellos. La prueba de cruzarlos uno a uno (17:39, con el mapa anterior) da 89 pasadas buenas y 53 malas, y no es concluyente: miré en plano 6 de las malas y las 6 están libres. Las otras 47, sin mirar.

**Destinos.** Desde la salida de la web, el robot llega a los 13 sin tocar nada. Desde puntos al azar de todo el mapa llega 63 veces de 65, y el niño simulado, 37 de 39.

**Vistos por `barrio-ojo` y sin tocar:** una zanja junto a la gasolinera, (−184, 482), y una caja lisa junto a los cargadores, (−231, 458).

## Cómo se rehace

Con el Python de `requirements.txt`, desde `mundo`:

    python -I haz_suelo.py

Tarda unos cuatro minutos y llama a `haz_cosas.py`. Va después de las teselas del centro y del anillo: si cambia una casa, una tapia o una calle y no se pasa, el coche choca contra lo de antes. Un candado impide que dos guiones escriban a la vez.

`registros/losas/` (97 MB) guarda el suelo del anillo entre una pasada y otra. Si falta, se rehace solo y la pasada tarda unos cuatro minutos más.

## Lo que hay que saber antes de tocar

- **Ningún fichero de `src/barrio` importa valores de `suelo.ts`, solo tipos.** Los valores están en `vias.ts`. Si no, el juego no arranca.
- **Al lado de un puente hay dos suelos.** Antes de mirar el suelo de una calle se llama a `como(tramo)`, y al acabar, a `como()`.
- **Lo que se pinta y lo que se pisa son datos distintos.** El 23-dic una pared mal guardada tapaba 232 puntos de calle con el coche bien apoyado debajo. Ninguna prueba de conducir lo ve: para eso está `tapado.ts`. Hoy da 0 en 278.855 puntos.
- **Una prueba sin las teselas de alrededor da fallos falsos**, porque el coche espera a que carguen. Antes de medir, `await S.prepara(x, y)`.
- **Dos ficheros comunes llevan un cambio mío para el barrio:** `world/track.ts` (`Libre.frena` y `cargando`) y `game/partida.ts` (llama a `frena` antes de cada paso). En la ciudad no hacen nada.

## Las pruebas del mapa

Están en `registros/fisica/` y se lanzan desde esa carpeta con `node FICHERO base=real`. Las largas se reparten con `parte=0 de=4`.

| fichero | qué contesta |
|---|---|
| `red_entera.ts` y luego `recheca.ts` | escalones y sitios sin suelo en toda la red |
| `borde_mapa.ts` y luego `resume_borde.py` | qué pasa en cada calle que se sale del mapa |
| `volver.ts` | dónde deja el coche la tecla R |
| `tapado.ts` | calles tapadas por algo que se pinta y no se pisa |
| `puente.ts` y `debajo.ts` | por encima y por debajo de cada puente |
| `cruces.ts` | los pasos entre el centro y el anillo |
| `destinos_web.ts` | la flecha, desde la salida de la web a los 13 destinos |
| `por_fuera.ts` y `desde.ts` | el robot al azar por el anillo, o desde un punto |
| `muros_de.ts` y luego `planta.py` | un plano de lo que se pisa y lo que choca alrededor de un punto |
| `hoja.py` | varias fotos del juego en una; necesita el estudio de fotos del puerto 5198 |

Las fijas del proyecto, en `drive-your-tesla/test/`: `barrio_suelo.ts`, `barrio_anillo.ts`, `barrio_destinos.ts`, `barrio_ayuda.ts` y `barrio_trafico.ts`.
