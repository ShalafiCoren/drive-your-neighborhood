# Drive your neighborhood

![A white Tesla Model 3 at a roundabout of the neighbourhood, in the game](docs/tesla-roundabout.jpg)

A real area of 9 × 9 km on the coast of the Mar Menor (Murcia, Spain), rebuilt in 3D so you can drive a Tesla through it in
the browser. The houses of the centre are made one by one from aerial photos, laser heights, cadastre data and photos taken at
street level. Around them, the outer rings come from the same sources with less detail, and beyond them the land is a
simple mesh.

This repository has the programs that build that world (Python, some Blender and Node), the notes and the small data.
The big data (the built world, the map layers, the downloads and the photos) is in the
[release](https://github.com/ShalafiCoren/drive-your-neighborhood/releases), as .zip files that `get_data.py` downloads.
The game itself, the car and its physics, is the companion project **drive-your-tesla**: its page `calle.html`
(«Paseo por el barrio») loads this world.

## Get the data

Python 3.8 or newer; only the standard library.

```sh
python get_data.py --only world   # only what you need to drive: 765 MB to download, 793 MB on disk
python get_data.py                # everything: 3.2 GB to download, 4.0 GB on disk
python get_data.py --list         # what is already here
```

Each .zip is checked against `SHA256SUMS.txt` before it is unpacked into this folder. A broken download resumes.

| part | download | on disk | files | what it holds |
| --- | ---: | ---: | ---: | --- |
| `world.zip` | 765 MB | 793 MB | 3,712 | `mundo/` (the world the game loads) and `datos/orto/` (the aerial photo of each tile) |
| `map-data.zip` | 177 MB | 265 MB | 11,376 | `datos/`: the map layers the world is built from |
| `downloads.zip` | 1,000 MB | 1,554 MB | 4,586 | `bajado/`: what was downloaded from each source, and its cleaned copies |
| `street-photos.zip` | 915 MB | 926 MB | 4,197 | `miradas/bajado/` and `miradas/laminas/`: the street-level photos, and the strips made from them |
| `extras.zip` | 373 MB | 476 MB | 646 | `coches/bajado/`, `coches/obra/`, `comprobar/`, `ojo/` and the pictures of the notes: not needed to drive or to build |

On Windows, keep this folder at a short path: the longest data path is 180 characters long, and Windows stops at 260
unless long paths are enabled. `get_data.py` itself copes with long paths.

## Drive it

You need [Node.js](https://nodejs.org) and a browser with WebGPU (a recent Chrome or Edge). Put the two projects side by side:

```sh
# drive-your-tesla/              the game
# drive-your-neighborhood/       this repository, with: python get_data.py --only world
cd drive-your-tesla
npm install
BARRIO_DIR=../drive-your-neighborhood npm run dev          # PowerShell: $env:BARRIO_DIR="../drive-your-neighborhood"; npm run dev
```

Then open <http://localhost:5199/calle.html>. The development server of the game maps `/barrio/` to `mundo/`, `/barrio/orto/`
to `datos/orto/` and `/barrio/datos/` to `datos/` of this folder (`vite.config.ts` of drive-your-tesla).

## Build it again

Python 3.12 and `python -m pip install -r requirements.txt`. The order of the steps, and what each one writes, is in
`PLAN.md` (the notebook at the top), `guiones/LEEME.md` (the map layers), `lejos/LEEME.md` (the far ring) and
`FORMATO_MUNDO.md` (what the game reads). The notes are in Spanish, like the code.

| folder | what it does |
| --- | --- |
| `guiones/` | the map layers from the downloads: streets, cadastre, aerial photo, laser → `datos/` |
| `guiones-corona/` | the same for the rings around the centre: ground, trees, water |
| `guiones-lidar/` | the laser data: downloads, ground and heights |
| `guiones-miradas/` | the street-level photos: downloads, strips, and the notes written from them |
| `casas/` | the houses of the centre, wall by wall, and the comparisons with their photos |
| `sitios/` | the landmarks made by hand (church, plane on the roundabout, windmill...), partly in Blender |
| `lejos/` | the far ring (1.2 to 4 km) and its checks |
| `mundo/` | the builders of what the game loads; their output is the data in `world.zip` |
| `coches/` | the parked cars: downloaded models, simplified and repainted |
| `miradas/` | the notes taken from the photos (`calles/*.txt`, `fichas/`, `vistas/`) |
| `ojo/` | a fixed route of screenshots to compare versions |

Some steps need things that are not in this repository:

* the game repository next to this one (`JUEGO_DIR`, by default `../drive-your-tesla`): some builders use its `pipeline/lib`;
* Blender, for `coches/normales.py` and `sitios/guiones/`; `sitios/guiones/obra.py` wants shapely in `sitios/lib313`
  (see `requirements.txt`);
* the cache files (`.pkl`) that `guiones/lee_osm.py`, `guiones/lee_catastro.py` and other readers write in `bajado/limpio/`:
  they are not published, and the readers make them again from `bajado/`;
* the Tesla 3D models (`COCHES3D`), which belong to Tesla, Inc.;
* the fonts of Windows that draw the letters of signs and landmarks (Arial, Arial Black, Impact, Times New Roman).

Optional variables. Without them, each script does the simple thing.

| variable | what it is |
| --- | --- |
| `JUEGO_DIR` | the game repository (default: `../drive-your-tesla`) |
| `JUEGOS_DIR` | the private working folder of the game, only for `mundo/publica_barrio.py` |
| `COCHES3D` | the Tesla 3D models, for `coches/normales.py` |
| `FFMPEG` | the ffmpeg program (default: `ffmpeg`) |
| `PY_CHROME` | a Python with Playwright, for the checks that open the game |
| `TURNO_PY`, `TURNO_QUIEN` | a lock for the graphics card |
| `COMO_NORMAL_PY`, `PLAZO_PY` | helpers that launch a command as a normal user, and with a time limit |
| `PYTHON` | the Python of the shell scripts (default: `python`) |
| `CENTRO_ENCARGO` | `"lat, lon"`, for `guiones/secretos/mira_secretos.py` |

## Sources

The attribution in quotes is the one the project wrote for each source, or the one the source asks for (checked on
29 December 2026). Where neither is known, it says «attribution not checked».

| source | what | where | licence and attribution |
| --- | --- | --- | --- |
| OpenStreetMap | streets, places and names | `bajado/osm`, `bajado/servicios`, `datos/red.json` | «© colaboradores de OpenStreetMap, licencia ODbL 1.0. https://www.openstreetmap.org/copyright» |
| Instituto Geográfico Nacional (IGN) | aerial photos (PNOA), laser (LiDAR-PNOA), terrain (MDT); surface models (MDS) through the IDEE services | `bajado/pnoa*`, `bajado/mdt`, `bajado/lidar/wcs`, `datos/orto` | «Foto aérea, relieve y alturas (PNOA, LiDAR-PNOA y MDT): © Instituto Geográfico Nacional de España, CC BY 4.0. https://www.ign.es». For the MDS files: attribution not checked |
| Dirección General del Catastro | shape and height of the buildings, parcels and addresses | `bajado/catastro`, `datos/edificios`, `datos/parcelas`, `datos/fichas` | «Forma y altura de los edificios: Dirección General del Catastro. https://www.sedecatastro.gob.es» |
| Dirección General del Catastro, facade photos (OVCFotoFachada) | one photo of the facade of each parcel: 3,239 photos | `miradas/bajado/catastro_foto` | «Dirección General del Catastro»: its licence asks to cite it as the source |
| KartaView | one public drive with photos from 2022: 643 photos | `miradas/bajado/kartaview` | «© Grab and KartaView Contributors», CC BY-SA 4.0 (https://kartaview.org/terms). The project says that KartaView already blurred faces and number plates |
| Wikimedia Commons | 89 photos of landmarks | `miradas/bajado/commons` | each photo with its author and licence in `CREDITOS_COMMONS.md` (from the Commons API, not checked one by one) |
| IMIDA, geoportal of the Region of Murcia | laser scene (I3S), building heights (OMM), building parts | `bajado/lidar/imida_*` | «Fuente de los datos: Comunidad Autónoma de la Región de Murcia»: the region publishes its data under CC BY 4.0 unless it says otherwise; not checked for these layers |
| Mapterhorn | terrain tiles | `bajado/lidar/mapterhorn` | «© Mapterhorn», https://mapterhorn.com/attribution |
| Esri LEPCC | source code of the point codec, kept to read the I3S laser scene | `bajado/lidar/lepcc_codigo` | Apache License 2.0, «Copyright 2016 Esri» (https://github.com/Esri/lepcc); the licence text goes with the code |
| Sketchfab | parked and moving cars | `coches/bajado`, `coches/obra`, `mundo/coches.pack`, `coches/creditos.json` | «Coches aparcados y que circulan, de Sketchfab, CC BY 4.0, simplificados y repintados: Ace '11, Urban '10 y Milano '95, de Daniel Zhabotinsky; FedEx van, de memoov; Volkswagen Golf, de ArnaudGaidon; Peugeot 2008, de David_Holiday; Peugeot 405 GLX, de Mehrdad995. https://sketchfab.com» |
| Microsoft Rocketbox | the people, the children, two dogs and their movements | `bajado/gente`, `mundo/gente.pack` | «La gente de la calle: Microsoft Rocketbox Avatar Library (Mar Gonzalez-Franco y otros, Microsoft Research), MIT. https://github.com/microsoft/Microsoft-Rocketbox» |
| Tesla, Inc. | the parked Teslas, from the 3D model the game uses | `mundo/coches.pack`, `coches/obra` | they belong to Tesla, Inc. and are not covered by the licence of this repository |
| Panoramax, datos.gob.es and other portals | answers of their catalogues, kept while looking for data; no photo | `miradas/bajado/fuentes`, `bajado/lidar/sondeos` | attribution not checked |

Street views of Apple were only looked at, to measure; no image of them is kept. Google refused (403) and Mapillary asks
for an account: neither was used. The names and logos of shops that appear on signs belong to their owners.

## Licences

* The code (`.py`, `.sh`, `.mjs`, `.js`) and its notes: MIT, see [LICENSE](LICENSE). Copyright (c) 2026 ShalafiCoren.
* The data of the sources above keeps the licence of its source. The world and the map layers are built from it, so its
  attributions apply to them too.
* The people, the traffic and the number plates of the game are invented.
* The people from Microsoft Rocketbox keep its MIT licence. Its notice is in [LICENSES/Microsoft-Rocketbox-MIT.txt](LICENSES/Microsoft-Rocketbox-MIT.txt),
  and inside the data zips it goes next to its files. The code of LEPCC goes with the text of its Apache licence.

## En español

Una zona real de 9 × 9 km en la costa del Mar Menor (Murcia), hecha en 3D para conducir un Tesla en el navegador. Las casas
del centro están hechas una a una con fotos aéreas, alturas del láser, datos del Catastro y fotos a pie de calle.

* **Los datos:** `python get_data.py --only world` baja lo que hace falta para conducir (765 MB). Sin `--only`, todo (3,2 GB).
  Cada .zip se comprueba con `SHA256SUMS.txt` antes de abrirlo.
* **Conducir:** el juego es el proyecto **drive-your-tesla**. Con las dos carpetas juntas, desde la del juego:
  `npm install` y `BARRIO_DIR=../drive-your-neighborhood npm run dev`. Después, <http://localhost:5199/calle.html>.
* **Rehacerlo:** Python 3.12 y `requirements.txt`. El orden está en `PLAN.md` y en `guiones/LEEME.md`.
* **Fuentes y licencias:** la tabla de arriba nombra cada fuente con la atribución que escribió el proyecto. El código va con
  licencia MIT. Qué va aquí, qué no y por qué: `NOTAS.md`.
