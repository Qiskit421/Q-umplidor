#!/usr/bin/env python3
"""Script de validación final de Q-umplidor: corre todas las pruebas y deja el
resultado PASS/FAIL de cada caso con su evidencia.

Uso, desde la raíz del repositorio (Linux o WSL, con Q-umplidor cerrado):
  bash validar.sh                      # todo (unos 5 minutos)
  python3 verif/scripts/validar.py     # lo mismo
  python3 verif/scripts/validar.py red acceso    # solo algunas suites

Suites, en orden (plan: verif/verification-plan/plan-de-verificacion.md):
  construccion  construir.sh: Python, dependencias, compilación, pyflakes, unitarias
  unitarias     python3 -m unittest discover -s verif/test-cases (cada prueba)
  avance01      CP-001..CP-008  test_avance1_completo.py
  cola          TC-005, TC-016  prueba_cola.sh
  avance02      TC-020..TC-027  prueba_avance02_ruy.py
  red           TC-028..TC-037  prueba_red.py
  acceso        TC-038..TC-055  prueba_protocolo_acceso.py

Resultado:
  verif/results/FINAL-<fecha>/resumen.md      tabla PASS/FAIL por caso y requisito
  verif/results/FINAL-<fecha>/resultados.json lo mismo para programas
  verif/results/FINAL-<fecha>/logs/<suite>.log salida completa de cada suite
  verif/results/resultados-finales.md         copia del último resumen
Cada suite deja además su propia evidencia en verif/results/<caso>-<fecha>/.
Termina con 0 solo si no hay ningún FAIL.
"""
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FECHA = datetime.now().strftime("%Y%m%d")
SALIDA = RAIZ / "verif" / "results" / f"FINAL-{FECHA}"
PY = sys.executable

# Requisitos que cubre cada caso (verif/test-cases/casos-de-prueba.md y matriz).
REQUISITOS = {
    "BUILD": "Construcción desde un clon limpio (doc. 04), ADR-0001",
    "CP-001": "MT-01 Enviar un trabajo", "CP-002": "MT-02 ID único", "CP-003": "MT-03 Proceso separado",
    "CP-004": "MT-04 Consultar estado", "CP-005": "MT-05 Listar", "CP-006": "MT-06 Cancelar",
    "CP-007": "MT-07 Código de salida", "CP-008": "MT-08 Comando inválido",
    "TC-005": "RF-10", "TC-016": "RF-25, RNF-29",
    "TC-020": "RF-05", "TC-021": "RF-06", "TC-022": "RF-30, RF-10", "TC-023": "RF-30",
    "TC-024": "RF-06 (robustez)", "TC-025": "RF-12, RF-13, RNF-10", "TC-026": "RF-13",
    "TC-027": "RF-25, RF-05, RNF-29",
    "TC-028": "RF-21", "TC-029": "RF-21", "TC-030": "RF-21", "TC-031": "RF-21", "TC-032": "RF-21",
    "TC-033": "RF-21, RF-22", "TC-034": "RF-22, RF-28", "TC-035": "RF-21, RF-22", "TC-036": "RF-22",
    "TC-037": "RF-22, RF-15",
    "TC-038": "RNF-32", "TC-039": "RNF-32", "TC-040": "RNF-32, RF-02", "TC-041": "RNF-32, RF-02",
    "TC-042": "RF-02, RNF-15, RNF-32", "TC-043": "RNF-32, RF-21", "TC-044": "RF-19, RNF-32",
    "TC-045": "RNF-21, RF-23", "TC-046": "RF-23, RF-19, RNF-29", "TC-047": "RF-23, RNF-29",
    "TC-048": "RF-23, RNF-29", "TC-049": "RF-22, RF-23", "TC-050": "RNF-12, RF-20",
    "TC-051": "RF-20, RNF-13", "TC-052": "RNF-13", "TC-053": "RNF-12, RNF-13", "TC-054": "RF-20, RNF-13",
    "TC-055": "RF-20, RNF-13",
}

TITULOS_AVANCE02 = {
    "TC-020": "Límite configurable de concurrencia", "TC-021": "Estados y tiempos coherentes",
    "TC-022": "Escalamiento SIGTERM -> SIGKILL sin huérfanos", "TC-023": "Tiempo máximo por trabajo",
    "TC-024": "Proceso hijo terminado desde fuera", "TC-025": "Caída abrupta (kill -9) y recuperación",
    "TC-026": "Cierre por SIGTERM / SIGHUP sin huérfanos", "TC-027": "Saturación de la cola con el límite lleno",
}

AVANCE01 = {"1": "CP-001", "2": "CP-002", "3": "CP-003", "4": "CP-004",
            "5": "CP-005", "6": "CP-006", "7": "CP-007", "8": "CP-008"}


def correr(comando, env=None, limite=900):
    """Corre una suite y devuelve (código de salida, texto, segundos)."""
    inicio = time.time()
    try:
        r = subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True, timeout=limite,
                           env={**os.environ, **(env or {})})
        codigo, texto = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        codigo, texto = -1, (e.stdout or "") + f"\n[validar] la suite superó {limite} s y se detuvo\n"
        if isinstance(texto, bytes):
            texto = texto.decode("utf-8", "replace")
    return codigo, texto, time.time() - inicio


# Cada función devuelve [(id, título, resultado, detalle)] a partir de la salida.

def casos_corchetes(texto):
    """Líneas '[PASS] TC-028 Título: detalle' de prueba_red, prueba_cola y prueba_protocolo_acceso."""
    casos = []
    for m in re.finditer(r"^\[(PASS|FAIL|SKIP)\] (TC-\d+) ([^:\n]+?)(?::\s*(.*))?$", texto, re.M):
        casos.append((m.group(2), m.group(3).strip(), m.group(1), (m.group(4) or "").strip()))
    return casos


def suite_construccion():
    codigo, texto, seg = correr(["bash", "construir.sh"])
    ok = codigo == 0 and "CONSTRUCCIÓN: OK" in texto
    pasos = re.findall(r"^\s+(OK|FALLA|OMITIDO)\s+(.*)$", texto, re.M)
    detalle = "; ".join(f"{estado} {t[:40]}" for estado, t in pasos)
    return [("BUILD", "construir.sh", "PASS" if ok else "FAIL", detalle)], texto, seg


def suite_unitarias():
    codigo, texto, seg = correr([PY, "-m", "unittest", "discover", "-s", "verif/test-cases", "-v"])
    por_modulo = {}
    # "test_x (modulo.Clase.test_x) ... ok"; si la prueba tiene docstring, el "... ok" va en la línea siguiente.
    for m in re.finditer(r"^(test_\w+) \((test_\w+)\.[\w.]+\)(?: \.\.\.|\n[^\n]*? \.\.\.) (ok|FAIL|ERROR|skipped)",
                         texto, re.M):
        modulo, resultado = m.group(2), m.group(3)
        tot = por_modulo.setdefault(modulo, [0, 0])
        tot[0] += 1
        tot[1] += resultado in ("FAIL", "ERROR")
    total = re.search(r"Ran (\d+) tests?", texto)
    casos = [(f"UT-{mod}", f"{mod}.py", "PASS" if fallas == 0 else "FAIL", f"{n - fallas}/{n} pruebas")
             for mod, (n, fallas) in sorted(por_modulo.items())]
    if codigo != 0 and all(r == "PASS" for _, _, r, _ in casos):
        casos.append(("UT", "unittest", "FAIL", "unittest terminó con error"))
    return casos, texto + f"\n[validar] {total.group(1) if total else '?'} pruebas unitarias\n", seg


def suite_avance01():
    datos = tempfile.mkdtemp(prefix="q-umplidor-validar-")
    try:  # carpeta de datos temporal: no toca data/ del repositorio
        codigo, texto, seg = correr([PY, "verif/scripts/test_avance1_completo.py"],
                                    env={"Q_DIRECTORIO_DATOS": datos})
    finally:
        shutil.rmtree(datos, ignore_errors=True)
    casos = []
    for m in re.finditer(r"^\[(PASS|FAIL|NO IMPLEMENTADO)\] (\d)\. ([^—\n]+?)(?: — (.*))?$", texto, re.M):
        resultado = "PASS" if m.group(1) == "PASS" else "FAIL"
        casos.append((AVANCE01[m.group(2)], m.group(3).strip(), resultado, (m.group(4) or "").strip()))
    return casos, texto, seg


def suite_cola():
    codigo, texto, seg = correr(["bash", "verif/scripts/prueba_cola.sh"])
    return casos_corchetes(texto), texto, seg


def suite_avance02():
    codigo, texto, seg = correr([PY, "verif/scripts/prueba_avance02_ruy.py"])
    casos = []
    for bloque in re.split(r"^== ", texto, flags=re.M)[1:]:
        caso = bloque.split()[0]
        fin = re.search(r"^\s+(PASS|FAIL) -> (\S+)", bloque, re.M)
        fallas = re.findall(r"^\s+FAIL\s+(.+)$", bloque, re.M)
        resultado = fin.group(1) if fin else "FAIL"
        detalle = ("; ".join(f[:70] for f in fallas) if fallas else
                   f"{len(re.findall(r'^\s+PASS\s', bloque, re.M))} comprobaciones")
        casos.append((caso, TITULOS_AVANCE02.get(caso, ""), resultado, detalle))
    return casos, texto, seg


def suite_red():
    codigo, texto, seg = correr([PY, "verif/scripts/prueba_red.py"])
    casos = casos_corchetes(texto)
    if "Traceback en la pantalla del servidor: SÍ" in texto or "Servidor vivo al terminar: NO" in texto:
        casos.append(("TC-028..037", "servidor sano al terminar", "FAIL", "Traceback o servidor caído"))
    return casos, texto, seg


def suite_acceso():
    codigo, texto, seg = correr([PY, "verif/scripts/prueba_protocolo_acceso.py"])
    return casos_corchetes(texto), texto, seg


SUITES = {
    "construccion": ("Construcción", suite_construccion),
    "unitarias": ("Pruebas unitarias", suite_unitarias),
    "avance01": ("Avance 01: operación local básica", suite_avance01),
    "cola": ("Cola: cancelación y saturación", suite_cola),
    "avance02": ("Avance 02: concurrencia, estados, escalamiento y recuperación", suite_avance02),
    "red": ("Red: mensajes fragmentados y desconexiones", suite_red),
    "acceso": ("Protocolo versionado, múltiples clientes y acceso", suite_acceso),
}


def puertos_ocupados():
    ocupados = []
    for puerto in (5000, 5100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", puerto)) == 0:
                ocupados.append(puerto)
    return ocupados


def git(*args):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True).stdout.strip()


def escribir_resumen(resultados, inicio, total_seg):
    commit, rama = git("rev-parse", "--short", "HEAD") or "(sin git)", git("rev-parse", "--abbrev-ref", "HEAD")
    etiqueta = git("describe", "--tags", "--always")
    sucio = git("status", "--porcelain", "src")
    casos = [c for r in resultados for c in r["casos"]]
    cuenta = {k: sum(c["resultado"] == k for c in casos) for k in ("PASS", "FAIL", "SKIP")}
    veredicto = "PASS" if cuenta["FAIL"] == 0 and casos else "FAIL"

    lineas = [
        "# Resultados finales de verificación — Q-umplidor", "",
        f"**Veredicto: {veredicto}** — {cuenta['PASS']} PASS, {cuenta['FAIL']} FAIL, {cuenta['SKIP']} SKIP "
        f"({len(casos)} casos, {total_seg / 60:.1f} min).", "",
        "Generado por `verif/scripts/validar.py` (plan: "
        "[plan-de-verificacion.md](../../verification-plan/plan-de-verificacion.md)). "
        "Criterio: un caso es PASS solo si todas sus comprobaciones pasan; SKIP = no se pudo ejecutar en este equipo, "
        "con el motivo.", "",
        "## Entorno", "",
        "| Dato | Valor |", "|---|---|",
        f"| Fecha | {inicio.isoformat(timespec='seconds')} |",
        f"| Commit | `{commit}` ({etiqueta}){' — con cambios sin commit en src/' if sucio else ''} |",
        f"| Rama | `{rama}` |",
        f"| Sistema | {platform.system()} {platform.release()} ({platform.machine()}) |",
        f"| Python | {platform.python_version()} |",
        f"| Comando | `python3 verif/scripts/validar.py {' '.join(sys.argv[1:])}`".rstrip() + " |", "",
        "## Resumen por suite", "",
        "| Suite | Script | PASS | FAIL | SKIP | Tiempo | Registro |", "|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        c = {k: sum(x["resultado"] == k for x in r["casos"]) for k in ("PASS", "FAIL", "SKIP")}
        lineas.append(f"| {r['titulo']} | `{r['clave']}` | {c['PASS']} | {c['FAIL']} | {c['SKIP']} | "
                      f"{r['segundos']:.0f} s | [log](logs/{r['clave']}.log) |")
    lineas += ["", "## Resultado por caso", "",
               "| Caso | Requisitos | Resultado | Detalle |", "|---|---|---|---|"]
    for c in casos:
        detalle = c["detalle"].replace("|", "\\|")[:160]
        req = REQUISITOS.get(c["id"], "pruebas unitarias" if c["id"].startswith("UT") else "")
        marca = {"PASS": "✅ PASS", "FAIL": "❌ FAIL", "SKIP": "⚪ SKIP"}[c["resultado"]]
        lineas.append(f"| {c['id']} {c['titulo']} | {req} | {marca} | {detalle} |")
    fallados = [c for c in casos if c["resultado"] == "FAIL"]
    if fallados:
        lineas += ["", "## Casos en FAIL", ""] + [f"- **{c['id']}**: {c['detalle']}" for c in fallados]
    lineas += ["", "## Evidencia", "",
               "- Registro completo de cada suite: `logs/`.",
               "- Evidencia por caso: `verif/results/<caso>-<fecha>/` (entorno, salida de consola, verificación, "
               "`trabajos.json`) y `verif/results/TC-028-037-<fecha>/`, `TC-038-055-<fecha>/` para la red.",
               "- Defectos y limitaciones conocidos: "
               "[defectos-y-limitaciones.md](../../../docs/Versions/defectos-y-limitaciones.md).", ""]
    texto = "\n".join(lineas)
    (SALIDA / "resumen.md").write_text(texto, encoding="utf-8")
    (SALIDA / "resultados.json").write_text(json.dumps({
        "veredicto": veredicto, "fecha": inicio.isoformat(timespec="seconds"), "commit": commit,
        "conteo": cuenta, "suites": resultados}, ensure_ascii=False, indent=2), encoding="utf-8")
    # Copia estable del último resumen, con los enlaces ajustados a su carpeta.
    estable = texto.replace("](logs/", f"](FINAL-{FECHA}/logs/").replace("](../../", "](../")
    (RAIZ / "verif" / "results" / "resultados-finales.md").write_text(estable, encoding="utf-8")
    return veredicto, cuenta


def main():
    if os.name != "posix" or not Path("/proc").exists():
        sys.exit("La validación necesita Linux (o WSL 2): usa /proc, señales POSIX y ps.")
    pedidas = sys.argv[1:] or list(SUITES)
    desconocidas = [s for s in pedidas if s not in SUITES]
    if desconocidas:
        sys.exit(f"Suites desconocidas: {', '.join(desconocidas)}. Disponibles: {', '.join(SUITES)}")
    ocupados = puertos_ocupados()
    if ocupados:
        sys.exit(f"Puerto(s) {ocupados} ocupados: cierra Q-umplidor (servidor.py) antes de validar.")

    shutil.rmtree(SALIDA, ignore_errors=True)
    (SALIDA / "logs").mkdir(parents=True)
    inicio, t0, resultados = datetime.now(), time.time(), []
    print(f"Validación de Q-umplidor — commit {git('rev-parse', '--short', 'HEAD')}, Python {platform.python_version()}\n")
    for clave in pedidas:
        titulo, funcion = SUITES[clave]
        print(f"== {titulo} ({clave})", flush=True)
        casos, texto, seg = funcion()
        (SALIDA / "logs" / f"{clave}.log").write_text(texto, encoding="utf-8")
        if not casos:  # la suite no reportó casos: algo la rompió antes de empezar
            casos = [(clave.upper(), titulo, "FAIL", "la suite no reportó resultados; ver el log")]
        for id_caso, titulo_caso, resultado, detalle in casos:
            print(f"   [{resultado}] {id_caso} {titulo_caso}".rstrip())
        resultados.append({"clave": clave, "titulo": titulo, "segundos": round(seg, 1),
                           "casos": [{"id": i, "titulo": t, "resultado": r, "detalle": d} for i, t, r, d in casos]})
        print(f"   ({seg:.0f} s)\n", flush=True)
    veredicto, cuenta = escribir_resumen(resultados, inicio, time.time() - t0)
    print(f"VALIDACIÓN: {veredicto} — {cuenta['PASS']} PASS, {cuenta['FAIL']} FAIL, {cuenta['SKIP']} SKIP")
    print(f"Resumen: {(SALIDA / 'resumen.md').relative_to(RAIZ)}")
    sys.exit(0 if veredicto == "PASS" else 1)


if __name__ == "__main__":
    main()
