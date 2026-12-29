# El vistazo: cómo es cada casa, en una línea

Miras hojas con doce fotos de fachada (las del Catastro, de 2012 a 2023) y de cada una apuntas cómo es la casa y su tapia. Con eso se levanta
una calle en 3D para conducir: importa lo que se ve desde un coche. Una casa, medio minuto. No es un inventario: si dudas, `null` y a otra.

**Privado.** Es donde vive gente. Nada de personas, coches, matrículas, nombres, buzones, números de portal, alarmas ni perros, tampoco en notas.

## Qué escribes
Por cada hoja `casas\vistazo\hoja_NNN.jpg`, un fichero `casas\vistazo\r_NNN.json`: una lista JSON con un objeto por foto (doce, o las que traiga), en el orden de la hoja.
`i` = el número que sale en la esquina de la foto. Luego: `python -I casas/valida_vistazo.py NNN` y arreglas lo que diga.

```
{"i": 1, "que": "casa", "ve": 2,
 "casa": {"plantas": 1, "pared": "blanco", "acabado": "rugoso", "pared2": null, "donde2": null, "recerco": null, "zocalo": null,
          "bajo": "porche", "toldo": ["verde_oscuro", "blanco"], "tejadillo": null, "alta": "", "peto": null, "color_peto": null, "toldo_alto": null,
          "contraventana": null, "persiana": "blanco", "reja": "negro", "cubierta": "teja", "teja": "teja_marron", "frontones": 0, "chimeneas": 1, "chimenea": "corta",
          "pergola": null, "aires": 0},
 "tapia": {"se_ve": true, "alto": 1.9, "base": {"alto": 0.9, "color": "blanco", "acabado": "liso"},
           "encima": [{"que": "celosia", "color": "blanco", "alto": 0.5}], "tela": null, "pilares": {"color": "blanco", "remate": "plano"},
           "puerta": {"donde": 0.4, "tipo": "barrotes", "color": "negro", "portada": null}, "cochera": null,
           "plantas": [{"que": "naranjo", "donde": 0.7, "ancho": 3, "alto": 3, "flor": null}]}}
```

## La casa
- `que`: `casa` · `bloque` (pisos) · `local` (tienda, bar) · `nave` · `otro` (solar, caseta, iglesia…). `ve`: 0 = no se ve nada útil · 1 = solo la tapia (`casa`: null) · 2 = se ve la casa, aunque sea la parte de arriba.
- Si en la foto salen varias casas pegadas, la que cuenta es **la del centro**.
- `plantas`: las que se ven en la foto (no las del rótulo). `pared`: el color de la mayor parte. `acabado`: `liso` · `rugoso` (gotelé, tirolesa) · `ladrillo` · `piedra` · `azulejo`.
- `pared2` y `donde2`, si hay un segundo color que se nota: `planta_alta` · `bandas` (franjas entre plantas) · `pilastras` (tiras de arriba abajo entre casa y casa) · `recuadros` · `frente` (un cuerpo entero).
- `recerco`: color del marco de obra o pintado alrededor de puertas y ventanas. `zocalo`: `{"color": …, "acabado": "liso|azulejo|piedra|ladrillo"}`, la franja de abajo de la casa.
- `bajo`, la planta baja: `cerrado` (puerta y ventanas a ras de pared) · `porche` (hueco hondo y recto, a la sombra, bajo el tejado o bajo la planta alta) · `arcos` (porche con arcos) ·
  `pilares` (porche que sale hacia delante, sobre pilares) · `garaje` (abierta para el coche) · `local`.
- `toldo`: `[color, color de las rayas o null]`, el del porche o de la planta baja. `toldo_alto`: el de la planta alta.
- `tejadillo`: color de teja, si hay un faldón corto de tejas entre la planta baja y la alta o sobre la puerta.
- `alta`: lo que tiene la planta alta **de izquierda a derecha**, una letra por hueco: `v` ventana · `b` balcón que vuela · `t` terraza metida en la fachada · `a` lo mismo con arco ·
  `g` galería cerrada con cristales. `"vtv"`. Si la casa es de una planta, `""`. Si no se ve, null.
- `peto` de balcones y terrazas: `balaustres` · `barrotes` · `obra` · `cristal`, y su `color_peto`.
- `contraventana`: color, si las ventanas llevan hojas de lamas o de madera por fuera. `persiana`: color, si se ven bajadas. `reja`: color de las rejas de las ventanas.
- `cubierta`: `teja` · `plana` · `mixta`. `teja`: `teja_marron` `teja_vieja` `teja_naranja` `teja_rojiza` `teja_clara` `teja_roja` o `antracita` (casi negra).
- `frontones`: cuántas puntas (tejaditos a dos aguas) asoman en el borde del tejado. `chimeneas`: cuántas, y `chimenea`: `torre` (alta, de obra) · `corta` · `tubo`.
- `pergola`: color, si delante hay una estructura de barras para toldo o parra (`blanco`, `negro`, `madera`…). `aires`: aparatos de aire en la fachada.

## La tapia (lo que hay entre la casa y la acera)
- `alto`: el total, en metros, sin plantas (lo corriente es 1.8 a 2.1; una puerta de personas mide unos 2). `base`: la parte ciega de abajo, con su `alto`, su `color` y su
  `acabado`: `liso` · `rugoso` · `ladrillo` · `losa` (placas lisas grandes) · `laja` (piedra en tiras) · `mamposteria` (piedra irregular) · `azulejo` · `bloque`.
- `encima`, de abajo arriba: `celosia` (bloque calado) · `balaustrada` · `reja` · `malla` (alambre) · `lamas` · `chapa` · `cristal` · `brezo`; cada una con `color` y `alto`. `[]` si es ciega.
- `tela`: color de la lona o seto artificial que tapa la reja. `pilares`: su `color` y su `remate`: `plano` · `redondo` · `piramide` · `bola` · `teja`; o null.
- `puerta` y `cochera`: `donde` = de 0 (izquierda) a 1 (derecha); `tipo`: `barrotes` · `chapa` · `mixta` (chapa abajo, barrotes arriba) · `lamas` · `madera` (`lamas` = tablas o lamas
  metálicas, casi siempre blancas); `portada`: `arco` · `recta` · `teja` si tiene marco de obra o tejadillo encima. La cochera lleva además `ancho`.
- `plantas` que asoman o cuelgan: `buganvilla` `hiedra` `seto` `naranjo` `limonero` `palmera` `cipres` `olivo` `arbol` `arbusto`. `donde` = su centro. `flor`: `fucsia` `morada` `roja` `naranja` `rosa` `blanca` `amarilla`.

## Los colores
Solo estos nombres. **A ojo salen oscuros: casi todas las fotos están a contraluz. Lo que parece gris claro suele ser cal blanca.**
`blanco` `blanco_roto` `blanco_sucio` `crema` `vainilla` `beige` `arena` `amarillo` `albero` `ocre` `naranja` `salmon` `salmon_claro` `rosa` `rosado` `terracota` `rojo` `rojo_ingles` `granate` `marron_claro` `marron`
`marron_oscuro` `gris_claro` `gris` `gris_oscuro` `antracita` `negro` `azul_claro` `azul` `azul_oscuro` `verde_agua` `verde` `verde_oscuro` `hormigon` `bloque` `piedra_clara` `piedra_dorada` `piedra_gris` `ladrillo`
`ladrillo_vario` `madera_clara` `madera` `madera_oscura` `brezo` `canizo` `azulejo_azul` `cristal_mate` `lona_verde` `lona_blanca` `galvanizado` `seto_artificial` `seto_artificial_oscuro` `pizarra` `teja_marron` `teja_vieja`
`teja_naranja` `teja_rojiza` `teja_clara` `teja_roja` `gres_rojo`
