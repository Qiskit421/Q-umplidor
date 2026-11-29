#!/usr/bin/env bash
# Pruebas TC-005 (cancelar en cola y en ejecución, RF-10) y
# TC-016 (rechazo explícito con cola llena, RF-25 / RNF-29).
# Uso, desde la raíz del repositorio:  bash verif/scripts/prueba_cola.sh
# Usa una carpeta de datos temporal (Q_DIRECTORIO_DATOS): no toca data/ del
# repositorio. Termina con código 1 si algún caso falla.
set -u
# Estos casos se escribieron para una cola que corre un trabajo a la vez. Desde
# el límite de concurrencia (RF-05, ADR-0004) eso se fija con
# Q_LIMITE_CONCURRENCIA=1; sin esto, con el límite por defecto (2) el trabajo 2
# ya estaría corriendo y no se podría probar la cancelación en cola.
export Q_LIMITE_CONCURRENCIA=1
cd "$(dirname "$0")/../.."
FECHA=$(date +%Y%m%d)
COMMIT=$(git rev-parse --short HEAD)
ENTORNO="$(uname -sr), $(python3 --version 2>&1)"
DATOS=$(mktemp -d)
export Q_DIRECTORIO_DATOS="$DATOS"
trap 'rm -rf "$DATOS"' EXIT
FALLAS=0

encabezado() {  # $1 = caso, $2 = requisitos, $3 = carpeta
    {
        echo "Caso: $1 ($2)"
        echo "Fecha: $(date)"
        echo "Commit: $COMMIT"
        echo "Entorno: $ENTORNO"
    } > "$3/entorno.txt"
}

# ---------- TC-005: cancelar en cola y en ejecución ----------
# Cancela el 2 y el 4 mientras esperan con "queue cancelar" (que no debe
# formarse como trabajo nuevo), y el 1 mientras se ejecuta. Desde el PR #155
# "cancelar <id>" es solo para los trabajos de fuera de la cola.
R=verif/results/TC-005-$FECHA; mkdir -p "$R"; encabezado TC-005 "RF-10" "$R"
rm -rf "$DATOS"/*
{
    printf 'queue sleep 2\nqueue sleep 2\nqueue sleep 2\nqueue sleep 2\n'
    sleep 0.5
    printf 'queue cancelar 2\nqueue cancelar 4\nqueue cancelar 1\n'
    sleep 3
    printf 'queue\n'
} | python3 src/main.py > "$R/salida_consola.txt" 2>&1
INICIO_2=$(python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print([t for t in d["trabajos"] if t["id"]==2][0]["inicio"])' "$DATOS/trabajos.json")
echo "inicio del trabajo 2 en trabajos.json: $INICIO_2" >> "$R/salida_consola.txt"
if grep -q 'Trabajo \[2\] cancelado (estaba en cola' "$R/salida_consola.txt" \
   && grep -qE '^2 +CANCELED' "$R/salida_consola.txt" \
   && grep -q 'Trabajo \[4\] cancelado (estaba en cola' "$R/salida_consola.txt" \
   && ! grep -q 'ID: \[5\]' "$R/salida_consola.txt" \
   && grep -q 'Trabajo \[1\] cancelado' "$R/salida_consola.txt" \
   && grep -qE '^3 +SUCCEEDED' "$R/salida_consola.txt" \
   && [ "$INICIO_2" = "None" ]; then
    echo "Resultado: PASS" >> "$R/entorno.txt"
    echo "[PASS] TC-005 Cancelar en cola y en ejecución"
else
    echo "Resultado: FAIL" >> "$R/entorno.txt"
    echo "[FAIL] TC-005 Cancelar en cola y en ejecución"; FALLAS=$((FALLAS + 1))
fi

# ---------- TC-016: cola llena con capacidad 2 ----------
R=verif/results/TC-016-$FECHA; mkdir -p "$R"; encabezado TC-016 "RF-25, RNF-29" "$R"
echo "Configuración: Q_CAPACIDAD_COLA=2, Q_LIMITE_CONCURRENCIA=1" >> "$R/entorno.txt"
rm -rf "$DATOS"/*
{
    printf 'queue sleep 3\n'
    sleep 0.5
    printf 'queue sleep 1\nqueue sleep 1\nqueue sleep 1\n'
    sleep 5
    printf 'queue echo ya hay lugar\n'
    sleep 1
    printf 'queue\n'
} | Q_CAPACIDAD_COLA=2 python3 src/main.py > "$R/salida_consola.txt" 2>&1
if grep -q 'cola llena (2/2 en espera), trabajo rechazado' "$R/salida_consola.txt" \
   && grep -q 'ID: \[4\] agregado a la cola' "$R/salida_consola.txt" \
   && ! grep -q 'ID: \[5\]' "$R/salida_consola.txt"; then
    echo "Resultado: PASS" >> "$R/entorno.txt"
    echo "[PASS] TC-016 Rechazo explícito con la cola llena"
else
    echo "Resultado: FAIL" >> "$R/entorno.txt"
    echo "[FAIL] TC-016 Rechazo explícito con la cola llena"; FALLAS=$((FALLAS + 1))
fi

for c in verif/results/TC-005-"$FECHA" verif/results/TC-016-"$FECHA"; do
    echo "== $c"; cat "$c/entorno.txt"; echo
done
exit $((FALLAS > 0))
