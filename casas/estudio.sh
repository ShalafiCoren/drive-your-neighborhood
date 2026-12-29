# Mi estudio de capturas: servidor 5497 (mis teselas delante de las del mapa) y estudio 5498.  source casas/estudio.sh
# JUEGO_DIR: el juego (por defecto, drive-your-tesla al lado de esta carpeta). COMO_NORMAL_PY: si lo hay, lanza los dos servidores como usuario normal.
export ESTUDIO_URL=http://127.0.0.1:5498
C=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
J=${JUEGO_DIR:-$C/../../drive-your-tesla}
lanza() { if [ -n "$COMO_NORMAL_PY" ]; then MSYS_NO_PATHCONV=1 python -I "$COMO_NORMAL_PY" "$1" 4 -- "${@:2}"; else "${@:2}" > "$1" 2>&1 & fi; }
if ! curl -s -m 3 http://127.0.0.1:5497/quien > /dev/null; then
  lanza $C/servidor.log node $C/servidor.mjs > /dev/null 2>&1
  for i in $(seq 1 60); do curl -s -m 2 http://127.0.0.1:5497/quien > /dev/null && break; sleep 1; done
fi
if ! curl -s -m 3 $ESTUDIO_URL/estado > /dev/null; then
  lanza $C/estudio.log node $J/tools/estudio.mjs --puerto 5498 --base http://127.0.0.1:5497 > /dev/null 2>&1
  for i in $(seq 1 20); do curl -s -m 2 $ESTUDIO_URL/estado > /dev/null && break; sleep 1; done
fi
curl -s -m 3 http://127.0.0.1:5497/quien; curl -s -m 3 $ESTUDIO_URL/estado; echo
