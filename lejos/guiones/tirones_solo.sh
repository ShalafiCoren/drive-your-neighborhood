# con el turno de la tarjeta, si hay quien lo reparte (TURNO_PY): mide y la suelta pase lo que pase. PLAZO_PY, si lo hay, corta a los 280 s
cd "$(dirname "$0")/../.."
PY=${PYTHON:-python}
[ -n "$TURNO_PY" ] && python -I "$TURNO_PY" quien
if [ -z "$TURNO_PY" ] || python -I "$TURNO_PY" toma tu-barrio-lejos 4 3500; then
  date
  ${PLAZO_PY:+python -I "$PLAZO_PY" 280} $PY -I lejos/guiones/tirones.py kmh=90 seg=60
  [ -n "$TURNO_PY" ] && python -I "$TURNO_PY" suelta tu-barrio-lejos
else echo "sin turno"; fi
date
