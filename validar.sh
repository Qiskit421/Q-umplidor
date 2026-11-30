#!/usr/bin/env bash
# Validación final de Q-umplidor: corre todas las pruebas y deja el resultado
# PASS/FAIL de cada caso en verif/results/FINAL-<fecha>/resumen.md
# (copia en verif/results/resultados-finales.md).
#
# Uso, desde la raíz del repositorio, con Q-umplidor cerrado (puertos 5000 y 5100 libres):
#   bash validar.sh                  todas las suites (unos 5 minutos)
#   bash validar.sh red acceso       solo algunas suites
#
# Detalle: verif/verification-plan/plan-de-verificacion.md
set -u
cd "$(dirname "$0")"
exec "${PYTHON:-python3}" verif/scripts/validar.py "$@"
