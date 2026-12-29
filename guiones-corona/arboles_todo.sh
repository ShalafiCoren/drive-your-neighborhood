#!/bin/bash
# Las filas de las tres coronas, dos procesos a la vez. Uso: bash arboles_todo.sh 0|1
cd "$(dirname "$0")/.."
P=${PYTHON:-python}
mkdir -p registros
if [ "$1" = 0 ]; then L="3:0:4 3:2:4 2:0:2 1:0:2"; else L="3:1:4 3:3:4 2:1:2 1:1:2"; fi
for q in $L; do
  IFS=: read k p n <<< "$q"
  $P -I guiones-corona/arboles_filas.py $k $p $n > registros/arboles_filas_${k}_${p}.log 2>&1
done
echo "hecho $1 $(date)" >> registros/arboles_todo.log
