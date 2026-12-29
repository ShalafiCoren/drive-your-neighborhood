# Mi estudio de capturas (puerto 5398): lo levanta si no esta en pie. Uso: source lejos/guiones/mio.sh
# JUEGO_DIR: el juego (por defecto, drive-your-tesla al lado de esta carpeta). COMO_NORMAL_PY: si lo hay, lo lanza como usuario normal.
export ESTUDIO_URL=http://127.0.0.1:5398
R=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
J=${JUEGO_DIR:-$R/../drive-your-tesla}
mkdir -p "$R/registros"
if ! curl -s -m 3 $ESTUDIO_URL/estado > /dev/null; then
  if [ -n "$COMO_NORMAL_PY" ]; then MSYS_NO_PATHCONV=1 python -I "$COMO_NORMAL_PY" "$R/registros/estudio_lejos.log" 4 -- node "$J/tools/estudio.mjs" --puerto 5398 > /dev/null 2>&1
  else node "$J/tools/estudio.mjs" --puerto 5398 > "$R/registros/estudio_lejos.log" 2>&1 & fi
  for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -m 2 $ESTUDIO_URL/estado > /dev/null && break; sleep 1; done
fi
curl -s -m 3 $ESTUDIO_URL/estado; echo
