# La gente de «Tu barrio»

Vecinos de día: en las paradas, en los bancos, en la playa, en el agua y paseando por las aceras, algunos con su perro. Se ven 60 a la vez como mucho, los más cercanos a la cámara. Nada de esto entra en el juego público.

| qué | dónde |
|---|---|
| cuerpos, ropa, sombreros, piernas y perros | `mundo/haz_gente.py cuerpos` → `mundo/gente.pack` (13 MB, algo más de 2 minutos) |
| quién está en cada sitio y por dónde pasea | `mundo/haz_gente_sitios.py` → `mundo/gente_sitios.json` (40 s, con el Python de `requirements.txt`) |
| la lógica, sin navegador | `drive-your-tesla/src/barrio/gentio.ts` |
| pintarlos | `drive-your-tesla/src/barrio/vecinos.ts` y `wgsl/vecinos*.wgsl` |
| la prueba | `drive-your-tesla/test/barrio_gente.ts` |

**Si cambia el suelo, una tapia, una casa, un banco o una sombrilla**, hay que rehacer los sitios. Si no, la gente atraviesa lo nuevo:

    python -I rehaz_sitios.py        # está en la carpeta de trabajo del juego, que no se publica

Tarda dos minutos y medio. Reparte a la gente, mira a todos contra el suelo de verdad, y lo reparte otra vez esquivando lo malo (`mundo/gente_estorba.json`). Al final dice cuántos quedan dentro de una casa, en la calzada o dentro de un poste.

## Normas que se comprueban solas

- **A nadie se le puede atropellar.** El juego mira por dónde va a pasar el coche en los próximos segundos. Quien estorba mira hacia el coche, elige un lado una sola vez y se aparta con una carrerita. Si no le da tiempo, se desvanece antes de que llegue. Los sentados y los tumbados no se levantan: se desvanecen. En el agua no hace falta.
- **Ningún niño solo.** `haz_gente_sitios.py` se para si un niño no tiene a un adulto en su grupo. Un grupo aparece, se aparta y se desvanece a la vez.
- **Ningún perro suelto.** Va en el grupo de quien lo lleva, un poco por delante, con su correa.

`node test/barrio_gente.ts` lo prueba con el barrio de verdad: cargas en línea recta, persiguiendo, el robot dando vueltas y el coche subido a la acera a propósito. Con `rompe` se apaga la esquiva, y entonces **tiene que fallar**.

## Lo que hay que saber antes de tocar

- **`s` significa dos cosas.** En quien está quieto, 1 = está en la arena. En quien pasea, los metros de los que sale. Confundirlo dejó a todos los paseantes descalzos y hundidos 12 cm en la acera, y no daba ningún error. Se distinguen porque los quietos tienen `x`.
- **La arena que se pinta no es la que pisa el coche.** `suelo.height()` le suma los 14 cm de la acera. Cada persona y cada cosa de la arena lleva en `p` la altura y la cuesta de la malla pintada.
- **Desvanecerse es un velo, no puntitos.** Con puntitos, una cara a medio irse parece una calavera. Se pinta en dos vueltas: primero lo hondo que está y luego el color con su transparencia. Por eso `VeOut` lleva `@invariant`.
- **Las piernas al aire** son las de los dos modelos descalzos de Rocketbox (`gente_piernas.py`), solo de la rodilla para abajo. Todos los adultos del mismo sexo llevan el mismo esqueleto, así que encajan sin tocarlos. Cada modelo tiene tres listas de triángulos sobre los mismos puntos: como venía, descalzo (la playa) y en pantalón corto con sus zapatos (parte de los que pasean).
- **La ropa no puede ser del color de la piel.** Una camiseta melocotón parecía, de lejos, una mujer sin camiseta. La lista de colores (`ARRIBA` y `ABAJO` en `vecinos.ts`) no lleva ninguno con ese tono.
- **Los perros** llegan sin ninguna animación. Su paso está hecho a mano en `gente_perros.py`: el beagle trota y el pastor anda. La pata que apoya va clavada al suelo.
- **Las gafas de Business_Female_02** tienen su propia lámina, que acaba en `_opacity_color` igual que la del pelo. Una pisaba a la otra y el pelo salía a rayas. Las gafas se quitan al sacar la malla.
