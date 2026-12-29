# Cómo se hace la ficha de un sitio que todos reconocen

Un niño de aquí tiene que verlo desde el coche y decir «¡es eso!». La ficha la lee «barrio-sitios», que lo modela a mano. Tú le das medidas, colores y qué lo hace inconfundible.
La lista: `miradas\sitios\lista.txt`. Los campos: `datos\sitios\LEEME.md`. Un ejemplo hecho: `datos\sitios\avion_rotonda.json`.

Todo se lanza desde la carpeta del proyecto con `export OPENBLAS_NUM_THREADS=4 PYTHONUTF8=1 MSYS_NO_PATHCONV=1` y
`P="python -I -X utf8"`. Las vistas de calle, con un Python con Playwright y `-I -X utf8`.

1. **Planta y altura.** `$P guiones-miradas/sitios_busca.py "nombre=x,y"` da la finca del Catastro. `$P guiones-miradas/planta.py --puntos REF` escribe sus partes: plantas, alto del láser y puntos.
   `$P guiones-miradas/planta.py miradas/laminas/sitios/<id>_aire.jpg X Y RADIO` pinta la foto aérea con regla. Ábrela con Read.
2. **Fotos libres** (Commons, ya hay índice de 1.705): `$P guiones-miradas/commons.py baja "Casa del Reloj" mas=8`. Se guardan en `miradas\bajado\commons\fotos`. Pon en `fotos` las que sirvan: esas sí las puede mirar otro. Mira la fecha: manda lo de ahora.
   **Foto del Catastro**: `$P guiones-miradas/baja_fachadas.py REF` (mira su cabecera para el uso) y queda en `miradas\bajado\catastro_foto\<REF>.jpg`.
3. **Vista de calle** (Apple, sin cuenta): `… mira_sitio.py <id> "X,Y>AX,AY,CABECEO" …`, de una a cuatro cada vez. Se mira, se mide y se pide la tanda siguiente. Cabeceo 0 de frente, -8 si es alto, 4 hacia el suelo.
   Hay un cerrojo: si otro está mirando, el tuyo espera solo. No lo quites ni abras otro navegador. Lánzalo con `run_in_background` y sigue con otra cosa.
   Mide con `$P guiones-miradas/mide_sitio.py <id> 01 pared X0,Y0 X1,Y1 PX,PY …` (metros a lo largo de la pared y altura). El sitio de la cámara falla hasta metro y medio: comprueba con dos esquinas del Catastro y corrige.
4. **Colores.** `$P guiones-miradas/tono.py` (mira su cabecera) sobre una zona al sol. Se apunta el color de la pintura, no el de la sombra. Nunca a ojo.
5. **Escribe** `datos\sitios\<id>.json`. Si hay ventanas repetidas, hazlo con un guion corto de Python en `miradas\sitios\<id>.py` que lo genere: así se corrige bien.
6. **Comprueba**: `$P guiones-miradas/comprueba_sitio.py <id>` y abre la hoja que saca. Ponla al lado de la foto. Si no se reconoce, no está.

## Qué tiene que llevar
- `inconfundible`: una frase con lo que se ve desde el coche. Es lo primero que se modela.
- Lo que se reconoce por su forma (avión, molino, barco, escultura): tipo exacto, medida total, rumbo hacia el que mira (0 norte, horario) y sitio.
- `vistas`: dos o tres, desde donde de verdad se pasa, con `desde`, `rumbo`, `cabeceo`, `campo` (75 si es la vista de calle) y, si hay foto libre desde ahí, `foto`.
- Rótulos de sitios públicos y comercios: texto, letra, colores, medida y dónde.
- Lo que rodea: tapia, reja, farolas, palmeras, bancos, pavimento. Con su sitio.
- Lo que no se vea, a `sin_dato`. No se inventa.

## Normas (sin excepción)
- Nada de personas, matrículas, nombres de particulares, buzones ni teléfonos, ni guardados ni escritos.
- La vista de Apple es para mirar y medir, a ritmo de persona. Sus capturas no van en `fotos`, ni al juego, ni al panel, y se borran al cerrar: `rm miradas/vistas/sitios/<id>/NN.jpg`, fichero a fichero. Google no: a este ordenador le dice que no, y no se rodea.
- Si una web o un servicio dice que no, se deja. Una petición por segundo como mucho.
- Nada de `rm -r`, `rm -f` ni comodines. No borres ni muevas lo que no sea tuyo. Nada en pantalla. No publiques ni hagas commits.
- Sitios de la base: solo lo que se ve desde la calle, la puerta y los aviones expuestos. Nada de dentro.
- No escribas a otros agentes. Tu respuesta final: una línea por sitio (id, seguro, qué falta) y nada más.
