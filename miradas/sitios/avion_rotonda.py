import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
AZUL, BLANCO = "#2a5cae", "#efeee8"
f = {
 "id": "avion_rotonda", "nombre": "El avión de la rotonda", "tipo": "escultura", "zona": "cerca", "orden": 1, "seguro": 0.95,
 "sitio": [-406.2, 362.0], "fincas": [], "sustituye": False,
 "inconfundible": "Un avión de la academia de verdad, gris plata con el morro, las puntas de las alas y la cola naranjas, clavado en un brazo de acero curvo y ladeado como si girara, sobre césped con olivos podados en bolas y un bordillo azul y blanco.",
 "colores": {"plata": "#c9cdd1", "naranja": "#ee6a22", "acero": "#4a2f2a", "cesped": "#6f9440", "azul": AZUL, "blanco": BLANCO, "adoquin": "#5fb4e6", "piedra": "#a89a83", "pedestal": "#dfe1e2"},
 "volumenes": [{"que": "monton", "poligono": [[-406.2 + 17.0 * c, 362.0 + 17.0 * s] for c, s in [(1, 0), (.707, .707), (0, 1), (-.707, .707), (-1, 0), (-.707, -.707), (0, -1), (.707, -.707)]], "z": [0.15, 1.1], "color": "cesped",
                "nota": "loma muy suave: 15 cm en el bordillo, 1,1 m en el centro. Es un círculo de 17 m de radio"}],
 "caras": [],
 "sueltos": [
  {"que": "avion", "modelo": "CASA C-101EB Aviojet (E.25-10, «79-10»)", "largo": 12.5, "ala": 10.6, "sitio": [-405.4, 362.0], "sitio_es": "el punto donde el brazo toca la panza, a la altura del ala",
   "z": 5.6, "rumbo": 191, "morro_arriba": 4, "alabeo": 13, "alabeo_es": "grados: el ala izquierda (la del este) baja y la derecha (la del oeste) sube", "tren": "recogido",
   "punta_cola_z": 8.9, "morro_z": 6.3,
   "pintura": "todo gris plata brillante. Naranja: el morro desde el parabrisas (con el cono de la punta negro), el último metro y medio de cada ala por arriba y por abajo, y la cola entera con el estabilizador. Raya negra fina antes de la cola. «79-10» en negro a cada lado del morro. Escarapela roja, amarilla y roja en el lateral de atrás, y otra en la punta de cada ala. En lo alto del timón, un aspa negra sobre blanco. Triángulos rojos pequeños bajo la cabina"},
  {"que": "brazo", "z": [1.0, 5.6], "de": [-404.6, 365.6], "a": [-405.4, 362.0], "color": "acero",
   "nota": "cajón de acero de una pieza: sale casi derecho del césped, se dobla en el primer metro y sube recto e inclinado hacia el morro. 0,9 x 0,8 m abajo, 0,45 x 0,4 arriba"},
  {"que": "pedestal", "sitio": [-411.3, 346.9], "alto": 1.0, "ancho": 1.25, "fondo": 1.0, "rumbo": 195, "color": "pedestal", "nota": "cajón blanco con tapa gris que vuela 8 cm y una placa oscura de 40 x 35 cm (el texto no se copia)"}],
 "plantas": [
  {"que": "olivo en bolas", "sitio": s, "alto": h, "nota": "tronco retorcido que se abre en tres o cuatro ramas; cada una acaba en una bola gris verdosa de 0,9 m"}
  for s, h in [([-413.6, 351.0], 3.2), ([-406.6, 350.6], 3.4), ([-398.2, 351.6], 3.0), ([-393.6, 361.2], 3.2), ([-394.6, 365.8], 3.4), ([-396.6, 370.8], 3.2), ([-404.0, 373.4], 2.8), ([-416.8, 366.4], 3.4), ([-418.6, 361.6], 3.2), ([-417.6, 355.0], 2.8)]] + [
  {"que": "palmera enana", "sitio": s, "alto": 2.4, "nota": "dos o tres juntas, hojas arqueadas verde claro amarillento, dentro de un arco de piedra seca de 35 cm de alto"}
  for s in [[-414.9, 357.6], [-409.6, 371.6], [-398.9, 356.4], [-392.6, 357.8]]],
 "suelo": [
  {"que": "bordillo", "centro": [-406.2, 362.0], "radio": 17.2, "ancho": 0.25, "alto": 0.18, "color": "azul", "color2": "blanco", "cada": 1.05, "nota": "a tramos: dos piezas azules, dos blancas"},
  {"que": "adoquin", "centro": [-406.2, 362.0], "radio": [17.45, 18.75], "color": "adoquin", "pieza": [0.2, 0.1], "nota": "corona de adoquín azul claro, algo inclinada hacia la calzada"},
  {"que": "bordillo", "centro": [-406.2, 362.0], "radio": 18.9, "ancho": 0.25, "alto": 0.06, "color": "azul", "color2": "blanco", "cada": 1.05, "nota": "el de fuera, a ras de calzada, también azul y blanco"}],
 "carteles": [{"texto": "BIENVENIDOS A SAN JAVIER", "que": "letras de bulto, sueltas, blancas (#dfe3e6), gruesas y sin adornos, una detrás de otra sobre un zócalo de 10 cm", "alto": 1.25, "grueso": 0.25,
               "centro": [-406.2, 362.0], "radio": 16.9, "de": 349, "a": 298, "nota": "siguen la curva del bordillo por dentro. `de` y `a`: rumbo desde el centro (0 norte, horario). Se leen desde fuera, viniendo del noroeste: la B está al norte y la R al oeste. Desde el otro lado se ven del revés"},
              {"que": "señal redonda azul de rotonda con tres flechas blancas", "sitio": [-420.0, 374.6], "alto": 2.7, "rumbo": 312}],
 "vistas": [
  {"desde": [-384.0, 362.0], "rumbo": 270, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "el avión de lado, morro a la izquierda; detrás, los mástiles de las hamburgueserías"},
  {"desde": [-405.7, 339.0], "rumbo": 0, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "el avión casi de frente, con el ala del este más baja; detrás, una nave larga de tejado marrón y un edificio blanco redondeado"},
  {"desde": [-430.5, 384.0], "rumbo": 120, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "las letras de bienvenida en primer plano y el avión encima, por detrás de su cola"},
  {"desde": [-428.6, 361.0], "rumbo": 90, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "el otro lado, con la panza y el ala levantada"}],
 "fotos": [{"ruta": "miradas/bajado/commons/fotos/Patrulla Águila (1985) Aviojets CASA C-101 span Kunstflugstaffel Airport San Javier Mar Menor Regio Murcia Spanien Foto Wolfgang Pehlemann P1120863.jpg", "de": "Wikimedia Commons, CC BY-SA 3.0 de", "sirve_para": "la forma del avión (con otra pintura)"},
           {"ruta": "miradas/bajado/commons/fotos/CMSJ Foto del primer avion monumento (que yo sepa) en la zona de San Pedro y San Javier (5876733684).jpg", "de": "Wikimedia Commons, CC BY-SA 2.0, 2011", "sirve_para": "el mismo avión en su sitio, desde el sureste: la forma, el brazo y cuánto se ladea. Es de 2011: el bordillo ya no es amarillo, los olivos están podados y la valla y la caseta azul no están"}],
 "sin_dato": ["los tornillos y la placa de la base del brazo"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/avion_rotonda.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
