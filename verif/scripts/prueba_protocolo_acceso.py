#!/usr/bin/env python3
"""Pruebas del protocolo versionado, múltiples clientes y restricción de acceso.

Casos (definidos en verif/test-cases/casos-de-prueba.md, sección "Avance final"):
  Protocolo versionado (RNF-32, ADR-0011)
    TC-038  El servidor saluda primero con protocolo y versión
    TC-039  Versión compatible (misma MAYOR, otra MENOR) se acepta
    TC-040  Versión incompatible (otra MAYOR) se rechaza antes de revisar la clave
    TC-041  Versión ausente o mal escrita se rechaza
    TC-042  Clave incorrecta: código, intentos restantes y cierre al tercero
    TC-043  Respuesta más grande que 1 MiB se recorta y la conexión sigue
    TC-044  cliente.py: sesión completa con el protocolo 1.0
    TC-045  cliente.py muestra el motivo real de un rechazo
  Múltiples clientes (RF-23, RNF-29, RF-19, ADR-0012)
    TC-046  Cinco clientes enviando a la vez: IDs únicos y sin respuestas cruzadas
    TC-047  Límite de clientes (Q_MAX_CLIENTES): rechazo explícito y lugar liberado
    TC-048  Un cliente lento o en espera no bloquea a los demás
    TC-049  La caída abrupta de un cliente (RST) no afecta a los demás
  Restricción de acceso (RF-20, RNF-12, RNF-13, ADR-0008, ADR-0013)
    TC-050  Por defecto escucha solo en localhost (TCP y búsqueda UDP)
    TC-051  IP fuera de Q_REDES_PERMITIDAS: rechazo con motivo y bitácora
    TC-052  Una red pública en Q_REDES_PERMITIDAS impide arrancar
    TC-053  Una IP pública en Q_INTERFAZ impide arrancar
    TC-054  Redes de VPN (100.64.0.0/10) y LAN privadas se aceptan
    TC-055  LAN: la misma computadora vista desde su IP de red se filtra por red

Uso, desde la raíz del repositorio (Linux o WSL):
  python3 verif/scripts/prueba_protocolo_acceso.py            # todos
  python3 verif/scripts/prueba_protocolo_acceso.py TC-046     # algunos

Cada caso arranca su propio servidor con una copia de src/ en una carpeta
temporal (no toca data/ del repositorio) en el puerto Q_PUERTO=5100. La
evidencia queda en verif/results/TC-038-055-<fecha>/. Termina con 0 solo si
todos los casos ejecutados pasan; un caso que este equipo no puede ejecutar
(por ejemplo, sin IP privada además de localhost) se marca SKIP con el motivo.
"""
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
import protocolo  # noqa: E402

PUERTO = 5100
PUERTO_BUSQUEDA = 5001


class Saltar(Exception):
    """El caso no se puede ejecutar en este equipo (se reporta SKIP con el motivo)."""


# ----------------------------------------------------------------- servidor

class Servidor:
    """Un servidor de Q-umplidor con su propia copia de src/ y su configuración."""

    def __init__(self, **env):
        self.dir = Path(tempfile.mkdtemp(prefix="q-umplidor-acceso-"))
        shutil.copytree(REPO / "src", self.dir / "src", ignore=shutil.ignore_patterns("__pycache__"))
        self.env = {"Q_PUERTO": str(PUERTO), "Q_INACTIVIDAD": "30", **env}
        self.log = self.dir / "pantalla.log"
        self.proc = subprocess.Popen(
            [sys.executable, "-u", "src/servidor.py"], cwd=self.dir, stdin=subprocess.PIPE,
            stdout=open(self.log, "w"), stderr=subprocess.STDOUT, env={**os.environ, **self.env})
        self.clave = None
        for _ in range(60):
            time.sleep(0.1)
            m = re.search(r"Clave de acceso: (\d+)", self.pantalla())
            if m:
                self.clave = m.group(1)
                break
            if self.proc.poll() is not None:
                break

    def pantalla(self):
        return self.log.read_text(encoding="utf-8", errors="replace") if self.log.exists() else ""

    def vivo(self):
        return self.proc.poll() is None

    def eventos(self, tipo=None):
        archivo = self.dir / "data" / "events.jsonl"
        if not archivo.exists():
            return []
        todos = [json.loads(x) for x in archivo.read_text(encoding="utf-8").splitlines() if x.strip()]
        return [e for e in todos if tipo is None or e.get("event") == tipo]

    def detener(self):
        if self.vivo():
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        shutil.rmtree(self.dir, ignore_errors=True)

    def __enter__(self):
        if not self.clave:
            texto = self.pantalla().strip().splitlines()
            self.detener()
            raise AssertionError("el servidor no arrancó: " + (texto[-1] if texto else "sin salida"))
        return self

    def __exit__(self, *_):
        self.detener()


def arranque_fallido(**env):
    """Arranca el servidor con esa configuración y devuelve (código de salida, pantalla)."""
    carpeta = Path(tempfile.mkdtemp(prefix="q-umplidor-acceso-"))
    shutil.copytree(REPO / "src", carpeta / "src", ignore=shutil.ignore_patterns("__pycache__"))
    try:
        r = subprocess.run([sys.executable, "src/servidor.py"], cwd=carpeta, input="", capture_output=True,
                           text=True, timeout=15, env={**os.environ, "Q_PUERTO": str(PUERTO), **env})
        return r.returncode, (r.stdout + r.stderr).strip()
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


# ------------------------------------------------------------------ cliente

class Conexion:
    """Cliente mínimo del protocolo 1.0 para las pruebas."""

    def __init__(self, ip="127.0.0.1", origen=None, timeout=10):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        if origen:
            self.s.bind((origen, 0))  # sale desde esa IP: el servidor la ve como la del cliente
        self.s.connect((ip, PUERTO))
        self.lector = protocolo.LectorMensajes(self.s, max_mensaje=protocolo.MAX_RESPUESTA)
        self.saludo = self.lector.leer()

    def enviar(self, datos):
        protocolo.enviar_mensaje(self.s, datos)

    def leer(self):
        return self.lector.leer()

    def entrar(self, clave, version=protocolo.VERSION):
        self.enviar({"version": version, "clave": clave})
        return self.leer()

    def comando(self, texto):
        self.enviar({"comando": texto})
        return self.leer()

    def cerrada(self):
        """True si el servidor cerró la conexión (lee hasta el final)."""
        try:
            while self.s.recv(4096):
                pass
            return True
        except socket.timeout:
            return False  # sigue abierta: no llegó el cierre a tiempo
        except OSError:
            return True   # reiniciada (RST): también está cerrada

    def close(self):
        self.s.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def autenticado(srv, **kw):
    c = Conexion(**kw)
    r = c.entrar(srv.clave)
    assert r.get("ok"), f"no se pudo autenticar: {r}"
    return c


def ip_de_red():
    """Una IPv4 privada de esta computadora que no sea localhost, o None."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
        except OSError:
            return None
    import ipaddress
    return ip if ip and not ip.startswith("127.") and ipaddress.ip_address(ip).is_private else None


def escuchando(protocolo_red, puerto):
    """Direcciones IPv4 locales donde hay un socket en ese puerto (lee /proc/net/tcp|udp)."""
    direcciones = []
    for linea in Path(f"/proc/net/{protocolo_red}").read_text().splitlines()[1:]:
        campos = linea.split()
        ip_hex, puerto_hex = campos[1].split(":")
        if int(puerto_hex, 16) != puerto:
            continue
        if protocolo_red == "tcp" and campos[3] != "0A":  # 0A = LISTEN
            continue
        direcciones.append(socket.inet_ntoa(struct.pack("<I", int(ip_hex, 16))))
    return direcciones


# -------------------------------------------------------------------- casos

def tc038():
    with Servidor(), Conexion() as c:
        # El saludo llega sin que el cliente haya escrito nada.
        s = c.saludo
        ok = s.get("protocolo") == "q-umplidor" and s.get("version") == protocolo.VERSION and s.get("servidor")
        return ok, f"saludo={s}"


def tc039():
    with Servidor() as srv, Conexion() as c:
        r = c.entrar(srv.clave, version="1.7")  # misma MAYOR: compatible
        sigue = "concurrencia" in c.comando("limite").get("salida", "")
        ok = r.get("ok") is True and r.get("version") == protocolo.VERSION and sigue
        return ok, f"cliente 1.7 -> {r}; luego 'limite' respondió: {sigue}"


def tc040():
    with Servidor() as srv, Conexion() as c:
        r = c.entrar(srv.clave, version="2.0")  # la clave es correcta, pero la versión no
        cerrada = c.cerrada()
        evento = srv.eventos("ACCESS_DENIED")
        conectados = srv.eventos("CLIENT_CONNECTED")
        ok = (r.get("codigo") == protocolo.VERSION_INCOMPATIBLE and r.get("cerrar") is True and cerrada
              and any(e["details"].get("motivo") == "VERSION_INCOMPATIBLE" for e in evento) and not conectados)
        return ok, f"respuesta={r.get('codigo')}, cerrada={cerrada}, ACCESS_DENIED={len(evento)}, sesiones abiertas={len(conectados)}"


def tc041():
    resultados = []
    with Servidor() as srv:
        for version in (None, "uno", "1", 1.0):
            with Conexion() as c:
                peticion = {"clave": srv.clave} if version is None else {"version": version, "clave": srv.clave}
                c.enviar(peticion)
                r = c.leer()
                resultados.append((version, r.get("codigo"), c.cerrada()))
    ok = all(cod == protocolo.VERSION_INCOMPATIBLE and cerr for _, cod, cerr in resultados)
    return ok, "; ".join(f"{v!r}->{cod}" for v, cod, _ in resultados)


def tc042():
    with Servidor() as srv, Conexion() as c:
        r1, r2, r3 = c.entrar("000000"), c.entrar("111111"), c.entrar("222222")
        cerrada = c.cerrada()
        clave_en_bitacora = srv.clave in (srv.dir / "data" / "events.jsonl").read_text()
        ok = (r1.get("codigo") == r2.get("codigo") == protocolo.CLAVE_INCORRECTA
              and (r1.get("intentos_restantes"), r2.get("intentos_restantes")) == (2, 1)
              and r3.get("codigo") == protocolo.DEMASIADOS_INTENTOS and r3.get("cerrar") is True
              and cerrada and not clave_en_bitacora)
        return ok, (f"intentos restantes {r1.get('intentos_restantes')}, {r2.get('intentos_restantes')}; "
                    f"tercero={r3.get('codigo')}; cerrada={cerrada}; clave en bitácora={clave_en_bitacora}")


def tc043():
    with Servidor() as srv:
        c = autenticado(srv)
        c.comando("queue python3 -c \"print('x' * 3000000)\"")
        time.sleep(1.5)
        c.enviar({"comando": "salida 1"})
        crudo = b""
        while not crudo.endswith(b"\n"):  # se lee en crudo para medir el tamaño real del mensaje
            crudo += c.s.recv(1 << 20)
        r = json.loads(crudo)
        sigue = "concurrencia" in c.comando("limite").get("salida", "")
        c.close()
        ok = (len(crudo) <= protocolo.MAX_RESPUESTA and r.get("recortada") is True
              and "salida recortada" in r["salida"] and sigue)
        return ok, f"mensaje de {len(crudo) // 1024} KiB (máximo {protocolo.MAX_RESPUESTA // 1024}), recortada={r.get('recortada')}, la conexión sigue={sigue}"


def correr_cliente(entrada, destino=None):
    destino = destino or f"127.0.0.1:{PUERTO}"
    r = subprocess.run([sys.executable, str(REPO / "src" / "cliente.py"), destino], input=entrada,
                       capture_output=True, text=True, timeout=30)
    return r.returncode, r.stdout + r.stderr


def tc044():
    with Servidor() as srv:
        codigo, salida = correr_cliente(f"{srv.clave}\nqueue echo hola-remoto\nsleep 1\nsalida 1\nsalud\nsalir\n")
    ok = (codigo == 0 and "protocolo 1.0" in salida and "ID: [1] agregado a la cola" in salida
          and "hola-remoto" in salida and "protocolo 1.0)" in salida)
    return ok, f"código {codigo}; " + " | ".join(l for l in salida.splitlines() if "Conectado" in l or "protocolo" in l)[:120]


def tc045():
    with Servidor(Q_MAX_CLIENTES="1") as srv:
        ocupa = autenticado(srv)
        codigo, salida = correr_cliente("")  # no hace falta escribir nada: el rechazo llega como saludo
        ocupa.close()
    ok = codigo != 0 and "servidor ocupado" in salida and "Clave incorrecta" not in salida
    return ok, salida.strip().splitlines()[0][:110] if salida.strip() else "sin salida"


def tc046():
    n, por_cliente = 5, 5
    with Servidor(Q_LIMITE_CONCURRENCIA="5", Q_CAPACIDAD_COLA="50") as srv:
        clientes = [autenticado(srv) for _ in range(n)]
        inicio = threading.Barrier(n)
        ids, errores = {}, []

        def trabajar(i):
            c = clientes[i]
            inicio.wait()
            for k in range(por_cliente):
                texto = f"c{i}-t{k}"
                r = c.comando(f"queue echo {texto}").get("salida", "")
                m = re.search(r"ID: \[(\d+)\] agregado", r)
                if not m:
                    errores.append((texto, r))
                    continue
                ids[texto] = int(m.group(1))

        hilos = [threading.Thread(target=trabajar, args=(i,)) for i in range(n)]
        [h.start() for h in hilos]
        [h.join(60) for h in hilos]
        time.sleep(1.5)
        cruzadas = []
        for texto, id_trabajo in ids.items():  # cada cliente pide la salida de SUS trabajos
            i = int(texto[1:texto.index("-")])
            salida = clientes[i].comando(f"salida {id_trabajo}").get("salida", "").strip()
            if salida != texto:
                cruzadas.append((texto, id_trabajo, salida[:30]))
        vista = clientes[0].comando("queue").get("salida", "")
        [c.close() for c in clientes]
        conectados = len(srv.eventos("CLIENT_CONNECTED"))
    unicos = len(set(ids.values())) == len(ids) == n * por_cliente
    ok = unicos and not errores and not cruzadas and all(t in vista for t in ids) and conectados == n
    return ok, (f"{len(ids)} trabajos de {n} clientes a la vez, IDs únicos={unicos}, sin respuesta={len(errores)}, "
                f"respuestas cruzadas={len(cruzadas)}, cola compartida={all(t in vista for t in ids)}")


def tc047():
    with Servidor(Q_MAX_CLIENTES="3") as srv:
        dentro = [autenticado(srv) for _ in range(3)]
        with Conexion() as cuarto:
            r = cuarto.saludo
            cuarto_cerrado = cuarto.cerrada()
        dentro.pop().close()
        time.sleep(0.5)
        with Conexion() as otra:
            entra = otra.entrar(srv.clave).get("ok") is True
        salud = dentro[0].comando("salud").get("salida", "")
        [c.close() for c in dentro]
        negados = [e for e in srv.eventos("ACCESS_DENIED") if e["details"].get("motivo") == "MAX_CLIENTES"]
    ok = (r.get("codigo") == protocolo.MAX_CLIENTES and r.get("cerrar") and cuarto_cerrado and entra
          and len(negados) == 1 and "máximo 3 clientes" in salud)
    return ok, f"4.º cliente -> {r.get('codigo')}; tras salir uno, entra otro={entra}; ACCESS_DENIED MAX_CLIENTES={len(negados)}"


def tc048():
    with Servidor() as srv:
        lento = autenticado(srv)
        lento.s.sendall(b'{"comando": "queue sl')   # medio mensaje, y se queda callado
        dormido = autenticado(srv)
        dormido.enviar({"comando": "sleep 4"})       # sleep en primer plano: solo espera ese cliente
        time.sleep(0.3)
        rapido = autenticado(srv)
        tiempos = []
        for _ in range(5):
            t0 = time.time()
            rapido.comando("limite")
            tiempos.append(time.time() - t0)
        respuesta_dormido = dormido.leer()            # llega cuando terminan sus 4 s
        lento.s.sendall(b'eep 1"}\n')                 # termina su mensaje: se atiende normal
        r_lento = lento.leer().get("salida", "")
        [c.close() for c in (lento, dormido, rapido)]
    peor = max(tiempos)
    ok = peor < 0.5 and "salida" in respuesta_dormido and "agregado a la cola" in r_lento
    return ok, f"respuesta más lenta del tercer cliente: {peor * 1000:.0f} ms (otro a medio mensaje y otro en sleep 4)"


def tc049():
    with Servidor() as srv:
        a = autenticado(srv)
        b = autenticado(srv)
        a.s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        a.enviar({"comando": "queue sleep 2"})
        a.close()                                     # cierre abrupto: el sistema manda RST
        time.sleep(0.5)
        r = b.comando("queue").get("salida", "")
        b.close()
        vivo = srv.vivo()
        traceback = "Traceback" in srv.pantalla()
    ok = vivo and not traceback and "sleep 2" in r
    return ok, f"servidor vivo={vivo}, Traceback={traceback}, el otro cliente sigue y ve el trabajo={('sleep 2' in r)}"


def tc050():
    with Servidor() as srv:
        time.sleep(0.5)
        tcp, udp = escuchando("tcp", PUERTO), escuchando("udp", PUERTO_BUSQUEDA)
        ip = ip_de_red()
        rechazada = None
        if ip:
            try:
                socket.create_connection((ip, PUERTO), timeout=2).close()
                rechazada = False
            except OSError:
                rechazada = True
        salud = autenticado(srv).comando("salud").get("salida", "")
    ok = tcp == ["127.0.0.1"] and udp in ([], ["127.0.0.1"]) and rechazada is not False and "127.0.0.1:5100" in salud
    return ok, f"TCP en {tcp}, UDP {PUERTO_BUSQUEDA} en {udp or 'ninguna'}; conexión a {ip or '(sin IP de red)'}:{PUERTO} rechazada={rechazada}"


def tc051():
    with Servidor(Q_REDES_PERMITIDAS="10.0.0.0/8") as srv:  # 127.0.0.1 queda fuera
        with Conexion() as c:
            r, cerrada = c.saludo, c.cerrada()
        negados = [e for e in srv.eventos("ACCESS_DENIED") if e["details"].get("motivo") == "IP_NO_PERMITIDA"]
        vivo = srv.vivo()
    ok = r.get("codigo") == protocolo.IP_NO_PERMITIDA and r.get("cerrar") and cerrada and len(negados) == 1 and vivo
    return ok, f"saludo={r.get('codigo')}: {r.get('error', '')[:50]}; ACCESS_DENIED ip={negados[0]['details'].get('ip') if negados else None}"


def tc052():
    resultados = [(red, *arranque_fallido(Q_REDES_PERMITIDAS=red)) for red in ("8.8.8.0/24", "0.0.0.0/0", "127.0.0.1/32,1.1.1.1")]
    ok = all(codigo != 0 and "RNF-13" in texto for _, codigo, texto in resultados)
    return ok, "; ".join(f"{red} -> código {codigo}" for red, codigo, _ in resultados)


def tc053():
    resultados = [(ip, *arranque_fallido(Q_INTERFAZ=ip)) for ip in ("8.8.8.8", "100.128.0.1")]
    ok = all(codigo != 0 and "pública" in texto for _, codigo, texto in resultados)
    return ok, "; ".join(f"{ip} -> código {codigo}" for ip, codigo, _ in resultados)


def tc054():
    redes = "100.64.0.0/10,192.168.0.0/16,10.8.0.0/24,127.0.0.1/32"
    with Servidor(Q_REDES_PERMITIDAS=redes) as srv:
        pantalla = srv.pantalla()
        entra = autenticado(srv).comando("limite").get("salida", "")
    ok = "100.64.0.0/10" in pantalla and "192.168.0.0/16" in pantalla and "concurrencia" in entra
    return ok, f"arrancó con {redes}; localhost sigue entrando={'concurrencia' in entra}"


def tc055():
    ip = ip_de_red()
    if not ip:
        raise Saltar("este equipo no tiene una IPv4 privada además de localhost")
    red = ".".join(ip.split(".")[:3]) + ".0/24"
    # 1) Escucha en todas, pero solo se admite localhost: desde la IP de red se rechaza.
    with Servidor(Q_INTERFAZ="0.0.0.0", Q_REDES_PERMITIDAS="127.0.0.1/32") as srv:
        with Conexion(ip=ip, origen=ip) as c:
            fuera = c.saludo.get("codigo")
        local_ok = autenticado(srv).comando("limite").get("salida", "")
    # 2) Se autoriza la LAN: la misma IP ya entra.
    with Servidor(Q_INTERFAZ=ip, Q_REDES_PERMITIDAS=red) as srv:
        dentro = autenticado(srv, ip=ip, origen=ip).comando("limite").get("salida", "")
        try:
            socket.create_connection(("127.0.0.1", PUERTO), timeout=2).close()
            loopback_cerrado = False
        except OSError:
            loopback_cerrado = True
    ok = fuera == protocolo.IP_NO_PERMITIDA and "concurrencia" in local_ok and "concurrencia" in dentro and loopback_cerrado
    return ok, (f"desde {ip} sin autorizar -> {fuera}; con Q_REDES_PERMITIDAS={red} y Q_INTERFAZ={ip} -> entra; "
                f"localhost ya no llega={loopback_cerrado}")


CASOS = {
    "TC-038": ("Saludo con protocolo y versión", tc038),
    "TC-039": ("Versión compatible (otra MENOR)", tc039),
    "TC-040": ("Versión incompatible (otra MAYOR)", tc040),
    "TC-041": ("Versión ausente o mal escrita", tc041),
    "TC-042": ("Clave incorrecta con códigos e intentos", tc042),
    "TC-043": ("Respuesta grande recortada", tc043),
    "TC-044": ("cliente.py: sesión completa", tc044),
    "TC-045": ("cliente.py muestra el motivo del rechazo", tc045),
    "TC-046": ("Cinco clientes a la vez", tc046),
    "TC-047": ("Límite de clientes y lugar liberado", tc047),
    "TC-048": ("Cliente lento no bloquea a los demás", tc048),
    "TC-049": ("Caída abrupta de un cliente", tc049),
    "TC-050": ("Por defecto solo localhost", tc050),
    "TC-051": ("IP fuera de las redes permitidas", tc051),
    "TC-052": ("Red pública impide arrancar", tc052),
    "TC-053": ("Interfaz pública impide arrancar", tc053),
    "TC-054": ("VPN y LAN privadas aceptadas", tc054),
    "TC-055": ("LAN: filtro por red desde la IP de red", tc055),
}


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


class Copia:
    """Escribe en pantalla y guarda una copia para la evidencia."""

    def __init__(self, real):
        self.real, self.texto = real, []

    def write(self, t):
        self.texto.append(t)
        return self.real.write(t)

    def flush(self):
        self.real.flush()


def guardar_evidencia(texto):
    carpeta = REPO / "verif" / "results" / f"TC-038-055-{time.strftime('%Y%m%d')}"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "salida_consola.txt").write_text(texto, encoding="utf-8")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    sucio = subprocess.run(["git", "status", "--porcelain", "src"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    (carpeta / "entorno.txt").write_text("\n".join([
        f"Fecha: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Python: {sys.version.split()[0]}",
        f"Sistema: {' '.join(os.uname()[i] for i in (0, 2, 4))}",
        f"Commit: {commit or '(sin git)'}{' (con cambios sin commit en src/)' if sucio else ''}",
        f"Protocolo: {protocolo.NOMBRE} {protocolo.VERSION}",
        f"IP de red usada en TC-050/TC-055: {ip_de_red() or 'ninguna'}",
        f"Comando: python3 verif/scripts/prueba_protocolo_acceso.py {' '.join(sys.argv[1:])}".rstrip(),
    ]) + "\n", encoding="utf-8")
    return carpeta


def main():
    if os.name != "posix" or not Path("/proc/net/tcp").exists():
        sys.exit("Esta verificación necesita Linux (o WSL): usa /proc/net.")
    pedidos = [a.upper() for a in sys.argv[1:]] or list(CASOS)
    desconocidos = [p for p in pedidos if p not in CASOS]
    if desconocidos:
        sys.exit(f"Casos desconocidos: {', '.join(desconocidos)}. Disponibles: {', '.join(CASOS)}")
    if not puerto_libre():
        sys.exit(f"El puerto {PUERTO} está ocupado: cierra lo que lo use y vuelve a intentar.")
    sys.stdout = Copia(sys.stdout)
    print(f"Protocolo {protocolo.NOMBRE} {protocolo.VERSION}; servidores de prueba en el puerto {PUERTO}\n")
    fallas = saltados = 0
    for tc in pedidos:
        nombre, funcion = CASOS[tc]
        try:
            ok, detalle = funcion()
            resultado = "PASS" if ok else "FAIL"
        except Saltar as motivo:
            resultado, detalle = "SKIP", str(motivo)
        except Exception as e:
            resultado, detalle = "FAIL", f"excepción {type(e).__name__}: {e}"
        fallas += resultado == "FAIL"
        saltados += resultado == "SKIP"
        print(f"[{resultado}] {tc} {nombre}: {detalle}", flush=True)
        time.sleep(0.3)  # deja libre el puerto entre servidores
    ejecutados = len(pedidos) - saltados
    print(f"\nResultado: {'PASS' if not fallas else 'FAIL'} ({ejecutados - fallas}/{ejecutados} PASS"
          + (f", {saltados} SKIP" if saltados else "") + ")")
    carpeta = guardar_evidencia("".join(sys.stdout.texto))
    print(f"Evidencia: {carpeta.relative_to(REPO)}/")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
