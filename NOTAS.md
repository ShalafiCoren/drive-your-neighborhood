# Notas de la copia

Esta carpeta es una copia limpia del proyecto «Tu barrio», preparada para publicarla en GitHub. Nadie la ha publicado todavía.
La copia tiene dos partes. El repositorio lleva el código, las notas y los datos pequeños. La release lleva los datos grandes
en cinco ficheros .zip. El original no ha cambiado: todo se leyó de él y se escribió aquí.

## Qué va

| parte | ficheros | sin comprimir | .zip |
| --- | ---: | ---: | ---: |
| repositorio | 857 | 7,5 MiB | — |
| `world.zip` | 3.713 | 755,9 MiB | 729,5 MiB |
| `map-data.zip` | 11.376 | 252,9 MiB | 169,3 MiB |
| `downloads.zip` | 4.588 | 1.481,7 MiB | 953,7 MiB |
| `street-photos.zip` | 4.197 | 883,1 MiB | 872,7 MiB |
| `extras.zip` | 646 | 453,9 MiB | 355,8 MiB |

* Al repositorio van el código (`.py`, `.sh`, `.mjs`, `.js`) y las notas (`.md`, `.txt`). También van los JSON de menos de
  1 MiB que no son datos del mapa.
* A la release van `mundo/` sin su código, `datos/` sin sus notas, `bajado/` y las fotos de `miradas/`. También va lo demás
  que es dato: imágenes, tablas de números y JSON grandes.
* Lo que ya va comprimido (fotos, `.pack`, `.npz`, `.laz`, `.glb`, `.webp`) entra en el .zip sin comprimir otra vez.
  Lo demás va con deflate. Ningún .zip llega a 1,9 GiB.
* `SHA256SUMS.txt` lleva la suma de cada .zip. `get_data.py` los baja, los comprueba y los abre en esta carpeta.
  La dirección de la release está en una sola constante, `RELEASES`, al principio de `get_data.py`.

### Qué parte de `mundo` es código

En `mundo/` hay dos cosas: los programas que construyen el mundo y el mundo que construyen. La regla es esta. Lo que
escribió una persona va al repositorio. Lo que escribe un programa va a `world.zip`.

* Al repositorio van los 47 ficheros de código: 46 de Python, con `prueba_vista/inventa.py`, y `todo.sh`. También van los
  dos JSON hechos a mano, `a_mano.json` y `medianas.json`.
* A `world.zip` va todo lo demás:
  * las teselas, el suelo, las cosas, la gente, las plantas y el cielo;
  * los letreros, los materiales y el anillo de lejos;
  * la carpeta intermedia `prov/` y los índices que lee el juego.
* `datos/orto/` también va a `world.zip`, porque el juego pide la foto aérea de cada tesela. Así, `world.zip` basta para
  conducir.
* Las salidas de prueba (`prueba_rejas/`, `prueba_suelo/` y `prueba_vista/` sin `inventa.py`) no van. Las rehacen las pruebas.

## Qué no va, y por qué

| qué | ficheros | tamaño | por qué |
| --- | ---: | ---: | --- |
| `listo/` | 6.555 | 1.361,8 MiB | versiones del juego ya compiladas para este ordenador; las rehace `mundo/publica_barrio.py` |
| `entorno/` | 8.751 | 590,5 MiB | el entorno de Python; lo sustituye `requirements.txt` |
| ficheros `.pkl` | 1.017 | 459,0 MiB | cachés; las rehacen los lectores de `guiones/` a partir de `bajado/` |
| `registros/` | 1.156 | 356,9 MiB | registros de las pruebas y de los trabajos |
| `perfil/` | 613 | 115,7 MiB | perfil del navegador de las pruebas |
| salidas de prueba de `mundo/` | 221 | 69,6 MiB | las rehacen las pruebas |
| `sitios/lib313/` | 318 | 6,8 MiB | shapely para el Python de Blender; se instala con pip (ver `requirements.txt`) |
| `__pycache__` | 124 | 3,4 MiB | se rehace solo |
| `SOBRA-YA.txt` | 4 | 0,1 MiB | listas de borrado de este ordenador; ninguna de sus rutas existe ya |
| ficheros `.log` | 15 | 0,0 MiB | registros |
| el lanzador `.vbs` y `mundo/prueba_vbs.py` | 2 | 0,0 MiB | el lanzador es de este ordenador, y la prueba solo prueba el lanzador |
| `QUIEN.md` y `Si quieres ayudar.html` | 2 | 0,0 MiB | el encargo deja fuera el primero, y no se abrió; el segundo es una página para este ordenador |
| `comprobar/privado/` | — | — | no se abrió ni se copió |
| `fotos-tuyas/` | 0 | 0 | vacía |
| apartados por la norma | 6 | 1,4 MiB | ver «Dudas» |
| capturas sin la lista de dónde se hicieron | 12 | 3,5 MiB | `ojo/v20261223-1821/`: no consta dónde se hicieron, así que no se puede comprobar qué enseñan |
| una clave | 1 | 0,0 MiB | la cookie de sesión de una descarga |

## Cambios en la copia

La copia tiene 144 ficheros cambiados respecto al original, con 542 líneas distintas. Son 112 `.py`, 14 `.md`, 5 `.sh`,
5 `.mjs`, 4 `.txt` y 4 `.json`. Los cambios son estos.

1. **Rutas de este ordenador.** Ahora son rutas relativas a la carpeta del programa, o una variable con valor por defecto.
   * Un programa cambió solo 109 líneas de código en 93 ficheros de Python. Cada uno define ahora `_RAIZ`, esta carpeta.
     Si lo necesita, define también `_JUEGO`: el juego, en `JUEGO_DIR` o junto a esta carpeta.
   * El mismo programa cambió 53 líneas de texto en 8 ficheros. También cambió 37 líneas de notas en 31 ficheros, y un
     comentario.
   * A mano: 31 líneas en 21 ficheros de shell, de Node y de Python. Después aparecieron 2 rutas más en dos notas de uso.
   * Variables nuevas: `JUEGO_DIR`, `JUEGOS_DIR`, `COCHES3D`, `FFMPEG`, `PY_CHROME`, `TURNO_PY`, `TURNO_QUIEN`,
     `COMO_NORMAL_PY`, `PLAZO_PY`, `PYTHON` y `CENTRO_ENCARGO`. Sin ellas, cada programa hace lo sencillo.
   * Las salidas de 5 programas iban a una carpeta del juego. Ahora van a `registros/` de esta carpeta.
2. **El nombre del dueño y sus frases.** En los ficheros que van había 14 menciones en 7 ficheros. Ahora son frases sin
   nombre. Las frases suyas de `PLAN.md` y de otras notas pasaron a frases neutras.
3. **Un punto privado del mapa.** Había 6 ficheros enteros que lo señalaban. Están apartados (ver «Dudas»). Otros 17
   ficheros tenían un trozo que lo señalaba: 15 en el repositorio y 2 en la release. Ese trozo se quitó o pasó a la salida
   de la web. Esa salida ya es pública (`inicio_web` de `mundo/indice.json`), y los dos `inicio.json` van con ella.
4. **Nombres internos de este ordenador** (agentes, herramientas, el panel): se quitaron de las notas.
5. **Cuatro comentarios** decían el nombre corto del hierro forjado. Ahora dicen «hierro forjado».
6. **Herramientas de este ordenador.** Tres herramientas son ahora opcionales en 6 programas. Son el turno de la tarjeta,
   el plazo y el lanzador como usuario normal.
7. **Ficheros nuevos:** `README.md`, `NOTAS.md`, `LICENSE`, `.gitignore`, `requirements.txt`, `get_data.py`,
   `SHA256SUMS.txt` y `CREDITOS_COMMONS.md`. El `.gitignore` sale de la lista de la release.
8. **Versiones limpias en los .zip:** 7 ficheros van distintos del original.
   * los dos `inicio.json`;
   * una nota de `comprobar/` que llevaba una ruta de este ordenador;
   * dos listas de `miradas/laminas/` que llevaban rutas;
   * dos notas de datos que señalaban el punto privado.

## Pruebas

1. **`verifica.py` y `cuenta.py`** (de `repaso-github`). Solo se miraron recuentos, ficheros y líneas, nunca el texto.
   * Repositorio: 81 avisos en 39 ficheros. Ninguno es una ruta de este ordenador, el nombre del dueño, una clave o un correo.
     * 39 avisos en 19 ficheros son el nombre del municipio o de calles.
     * 18 avisos en 15 ficheros son el nombre corto del hierro forjado.
     * 23 avisos en 5 ficheros son palabras dudosas (ver «Dudas»).
     * 1 aviso es el nombre de `guiones/secretos/mira_secretos.py`.
   * Datos sin empaquetar: 635 avisos en 203 de 24.518 ficheros. Ninguno es una ruta de este ordenador ni una clave. La
     pasada fue antes de quitar la cookie, que no dio ningún aviso.
     * 513 avisos en 116 ficheros son el nombre del municipio o de calles.
     * 7 avisos en 7 ficheros son otras personas en respuestas de Commons, o el municipio en una dirección web.
     * 56 avisos en 34 ficheros son correos de contacto de servicios públicos, o letras al azar dentro de binarios.
     * 32 avisos son una ruta de otro ordenador dentro de 32 `.fbx` de Rocketbox, tal como los publica Microsoft.
     * 10 avisos son el hierro forjado, y 2 son una palabra corriente en un documento público de un servicio.
     * 15 avisos son de las dos clases de contenido adulto. Están en binarios, catálogos públicos y dos notas de datos.
   * `cuenta.py`, repositorio: 27 palabras dudosas en 5 ficheros y ninguna clara.
   * `cuenta.py`, datos: 21 palabras claras en 21 ficheros. Veinte están en binarios (fotos, `.npz`, `.webp`, un `.fbx`),
     donde unas letras al azar forman la palabra. La otra está en `bajado/servicios/cap.xml`, un documento público de un
     servicio de mapas. Hay además 450 dudosas en 381 ficheros, casi todas en binarios. No abrí ninguno.
2. **Las pruebas del proyecto**, dos veces seguidas, sobre una copia con los datos de la release. El Python es el del
   proyecto, con las versiones de `requirements.txt`.

   | prueba | 1.ª | 2.ª |
   | --- | --- | --- |
   | `lejos/pruebas/comprueba.py` (anillo de lejos) | 7 de 7 bien | 7 de 7 bien |
   | la misma con `--rompe`, el control | 3 mal, como debe | — |
   | `mundo/prueba_tejados.py` | 2.909 partes con tejado, 2 sin él (tope: 1 %); sale con 0 | lo mismo |
   | `mundo/haz_suelo.py --prueba` | 4 teselas inventadas, 4 hechas; sale con 0 | lo mismo |
   | `guiones-corona/suelos_agua.py --prueba` | no corre: pide `bajado/limpio/suelos_final.pkl`, una caché que no va | — |

   Tres pruebas más no se pueden correr aquí. `guiones/secretos/mira_secretos.py` pide una web ya montada y las cachés.
   `lejos/guiones/mira.py` y `mundo/prueba_barrio.py` piden el servidor del juego, que no se publica. Las pruebas del
   juego (`test/barrio_*.ts`) están en drive-your-tesla.
3. **El juego abre con los datos de la copia.** Un servidor local sirvió el juego ya compilado y los datos de la carpeta
   bajada. Los sirvió con las mismas rutas que el servidor de desarrollo del juego. Chrome sin ventana lo abrió con
   Playwright.
   * La prueba se hizo dos veces: con la primera release y con la final. Los números son iguales salvo el tiempo.
   * La portada salió en 8,4 s y en 7,6 s. Con Intro, el juego pasó a conducir. Con la W, el coche hizo 40,2 m y 40,3 m, y
     llegó a 51 km/h.
   * Cargó 41 teselas. El servidor recibió 356 peticiones, y 299 fueron a los datos de la copia, todas con 200.
   * Hubo 6 respuestas 404, todas de piezas del juego compilado que no están en él: `/vivo`, `/assets/manifest.json`,
     `/assets/veg/veg.pack`, `/assets/ciudad/arboles.pack`, `/assets/ciudad/ciudad.pack` y `/wraps/mini/sin-wrap.webp`.
   * La consola dio 6 errores, los mismos 404. La página no dio ningún fallo.
   * Al acabar, Chrome y el servidor se cerraron por PID con su árbol. Quedaron 0 procesos.
4. **`get_data.py`**, sin red, contra una carpeta local que hace de release.
   * La primera pasada falló: una ruta pasaba de 260 caracteres. Ahora `get_data.py` usa el prefijo largo de Windows.
   * Después, los 24.517 ficheros de la release estaban en su sitio: 0 faltan y 0 tienen otro tamaño.
   * Las 7 versiones limpias quedaron en su sitio. Una segunda pasada no volvió a abrir nada.
   * Una release falsa probó los caminos de error, dos veces: 6 de 6. Una suma que no casa para y no abre nada. Una ruta
     que se sale de la carpeta para. Repetir no vuelve a abrir. La bajada por URL (`file://`) borra el .zip al acabar.
5. **Tamaños.** El mayor fichero del repositorio es `miradas/tipos.json`, de 0,76 MiB, y ninguno llega a 50 MiB. El
   repositorio son 857 ficheros y 7,5 MiB. Los .zip miden 729,5, 169,3, 953,7, 872,7 y 355,8 MiB: ninguno llega a 1,9 GiB.
   El mayor fichero dentro de un .zip mide 134,9 MiB.

## Dudas

Cada línea es una decisión para el dueño.

1. **Ficheros apartados por la norma: 6.** Cada uno es «un fichero apartado por la norma». La lista va fuera del
   repositorio. Dos de ellos son los `inicio.json`: en la release van con la salida de la web en su lugar.
2. **El centro del encargo.** `PLAN.md` lo daba en grados. El comprobador del propio proyecto (`mira_secretos.py`) lo trata
   como secreto. Lo he quitado del texto; `mira_secretos.py` lo lee ahora de `CENTRO_ENCARGO`. Decide si vuelve.
3. **Atribución sin comprobar.** Ningún documento del proyecto dice qué atribución piden estas fuentes:
   * las fotos de fachada del Catastro (3.239 fotos);
   * KartaView (643 fotos; el proyecto solo dice «CC-BY-SA»);
   * IMIDA (escena láser, alturas y partes de edificios);
   * los modelos de superficie (MDS) del IGN que llegaron por los servicios de la IDEE;
   * las respuestas de Panoramax, datos.gob.es y otros portales;
   * la licencia del código de LEPCC, de Esri;
   * las 89 fotos de Commons: `CREDITOS_COMMONS.md` da autor y licencia de cada una, sacados de la API, sin mirar cada página.
   Comprobado el 29-dic, en la red:
   * Catastro: sus datos se pueden reutilizar transformados, citando «Dirección General del Catastro» (licencia de descarga,
     https://www.catastro.hacienda.gob.es/pdf/ovc/licdescargaES.pdf). Sus fotos de fachada no: el 7-jul-2017 contestó a un
     editor de OpenStreetMap que se pueden mirar para leer el número del portal, pero no publicar
     (https://wiki.openstreetmap.org/wiki/File:Autorizacion_fotos_fachadas_catastro.pdf).
   * KartaView: fotos con CC BY-SA 4.0, y su crédito es «© Grab and KartaView Contributors» (https://kartaview.org/terms, §4).
   * LEPCC: Apache License 2.0, «Copyright 2016 Esri», en la cabecera de cada fichero (https://github.com/Esri/lepcc).
     La licencia pide dar también su texto entero.
   * IMIDA: sus respuestas no traen licencia. La Región de Murcia publica sus datos con CC BY 4.0, «Fuente de los datos:
     Comunidad Autónoma de la Región de Murcia», salvo que diga otra cosa; no está comprobado para estas capas.
4. **Las fotos de `miradas`.** El encargo dice «unas 4.000, de KartaView». Son 3.971 fotos: 3.239 del Catastro, 643 de
   KartaView y 89 de Commons. Van todas, sin filtrar, como decidió el dueño.
5. **Resuelto: el aviso de Rocketbox.** Va en `LICENSES/Microsoft-Rocketbox-MIT.txt`, con el texto comprobado el 29-dic
   contra su `LICENSE.md` (en drive-your-tesla). Falta meterlo también en los zips que llevan su gente.
6. **Los Tesla aparcados** de `mundo/coches.pack` y `coches/obra/` salen del modelo 3D de Tesla, Inc. No los cubre la
   licencia del repositorio.
7. **Tres programas abren la vista de calle de Apple** en un navegador, para mirar: `guiones-miradas/mira_calle.py`,
   `mira_sitio.py` y `pasea.py`. No guardan imágenes. Decide si van.
8. **Piezas del juego que no se publican.** Algunos programas piden piezas del juego original que no están en
   drive-your-tesla: `servidor/`, `herramientas/publica.py` o `registros/vecinos/rehaz_sitios.py`. Sin ellas no corren
   `mundo/publica_barrio.py`, `mundo/prueba_barrio.py`, `ojo/guiones/recorre.py` y los que ven el juego desde fuera.
9. **Un módulo que falta en el original.** `guiones-miradas/camara/foto.py calle` importa `cam`, que no existe en el
   proyecto.
10. **Avisos falsos de `verifica.py`**, que no he cambiado:
    * «personal»: el nombre del municipio y de calles, y otras personas en respuestas de Commons;
    * «nombre interno»: el nombre corto del hierro forjado, en notas que describen rejas y puertas;
    * «fichero que no debe ir»: `guiones/secretos/mira_secretos.py`, por llevar «secret» en el nombre; es el comprobador
      de privacidad del proyecto;
    * «adulto» en el repositorio: 27 palabras de la lista de dudosas de `cuenta.py`, y ninguna clara. Una de ellas es el
      campo del género de cada persona del juego, que se queda como decidió el dueño. No he abierto las demás líneas;
    * las dos clases de contenido adulto, en los datos: binarios, catálogos públicos y dos notas de datos (ver «Pruebas»);
    * «correo»: los contactos de servicios públicos, en sus documentos;
    * «ruta del ordenador»: una ruta de otro ordenador dentro de 32 `.fbx` de Rocketbox.
11. **Letras de los letreros.** Se dibujaron con fuentes de Windows (Arial, Arial Black, Impact, Times New Roman). No va
    ningún fichero de fuente. Para rehacerlos fuera de Windows hay que cambiar la ruta de la fuente.
