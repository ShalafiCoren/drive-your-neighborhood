# -*- coding: utf-8 -*-
"""Lista exacta de ficheros de la 3.ª cobertura que una persona puede bajar a mano del CNIG para el rectángulo."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
import numpy as np
import rasterio
sys.stdout.reconfigure(encoding="utf-8")
L = sys.argv[1]
with rasterio.open(os.path.join(L, "listo", "terreno_1m_9x9km.tif")) as r:
    T = r.read(1)
e0, n1 = 689, 4192
def tierra(e, n):                                                                 # kilómetro con esquina suroeste (e, n)
    a = T[(n1 - n - 1) * 1000:(n1 - n) * 1000, (e - e0) * 1000:(e - e0 + 1) * 1000]
    return float((a > .25).mean())
nom = lambda e, n: "PNOA_2023_MUR_%d-%d_H30_NPC02.laz" % (e, n + 1)               # el nombre lleva la esquina NOROESTE
core = [(e, n) for n in (4187, 4188) for e in (692, 693)]
anillo = [(e, n) for n in range(4186, 4190) for e in range(691, 695) if (e, n) not in core]
resto = [(e, n) for n in range(4183, 4192) for e in range(689, 698) if (e, n) not in core and (e, n) not in anillo]
s = ["LISTA PARA BAJAR A MANO DEL CENTRO DE DESCARGAS DEL CNIG", "",
     "A) NUBE DE PUNTOS LiDAR 3.ª COBERTURA (vuelo de ago-2023 a may-2024, 5 puntos/m2 de pliego; una hoja vecina mide 7,3).",
     "   Página: https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura", "   Ficheros de 1 x 1 km. El nombre lleva la esquina NOROESTE en km (UTM 30N, ETRS89). Unos 40 MB cada uno.", ""]
for t, z in (("1. Los 2 x 2 km que más importan (con estos 4 basta para empezar):", core), ("2. Un kilómetro más alrededor:", anillo), ("3. Lo que falta para los 9 x 9 km:", resto)):
    q = [(e, n) for e, n in z if tierra(e, n) > .01]
    s += ["   " + t + "  (%d ficheros)" % len(q)] + ["      %s   E %d-%d  N %d-%d%s" % (nom(e, n), e, e + 1, n, n + 1, "   casi todo mar" if tierra(e, n) < .15 else "") for e, n in q] + [""]
s += ["B) MODELO DIGITAL DE SUPERFICIES MDS50cm 3.ª COBERTURA (0,5 m, GeoTIFF COG). Más cómodo si solo se quieren alturas; no trae clases.",
      "   Página: https://centrodedescargas.cnig.es/CentroDescargas/modelo-digital-superficies-mds50cm-tercera-cobertura",
      "   Va por cortes 1:5.000: la hoja 0956 (San Javier) del MTN50 partida en 8 x 8. Hacen falta los 4 de la esquina noroeste de la hoja:",
      "      fila 1 columna 1   E 688,8-692,6  N 4187,2-4189,6", "      fila 1 columna 2   E 692,5-696,2  N 4187,3-4189,7   <- el principal",
      "      fila 2 columna 1   E 688,9-692,6  N 4184,9-4187,3   (solo la franja sur)", "      fila 2 columna 2   E 692,6-696,3  N 4185,0-4187,4   (solo la franja sur)", "",
      "Comprobado: el patrón del nombre sale de un fichero real de Murcia citado en público (PNOA_2023_MUR_612-4222_H30_NPC02.laz) y la esquina,",
      "de la cabecera de una hoja vecina (680-4220 cubre N 4219-4220). Sin comprobar: que en esta zona el año del nombre sea 2023 y no 2024."]
open(os.path.join(L, "listo", "lista_cnig_a_mano.txt"), "w", encoding="utf-8").write("\n".join(s) + "\n")
print("\n".join(s[:14]), "\n…", len(s), "líneas;", sum("H30_NPC02.laz   E" in x for x in s), "ficheros")
