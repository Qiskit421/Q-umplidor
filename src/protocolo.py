"""Protocolo de red de Q-umplidor, versión 1.0 (RNF-32).

Especificación completa: docs/technical-guide/Protocolo.md (ADR-0011).

Formato (igual en los dos sentidos): cada mensaje es un objeto JSON en UTF-8
terminado en un salto de línea ("\\n").

Flujo de una conexión:
    servidor -> cliente   {"protocolo": "q-umplidor", "version": "1.0", "servidor": "<host>"}   (saludo)
    cliente -> servidor   {"version": "1.0", "clave": "123456"}
    servidor -> cliente   {"ok": true, "version": "1.0", "servidor": "<host>"}
    cliente -> servidor   {"comando": "queue sleep 5"}
    servidor -> cliente   {"salida": "ID: [1] agregado a la cola\\n"}
    servidor -> cliente   {"codigo": "INACTIVIDAD", "error": "...", "cerrar": true}   (el servidor va a cerrar)

TCP entrega un flujo de bytes, no mensajes: un mensaje puede llegar partido en
varios recv() o pegado con el siguiente. LectorMensajes junta los pedazos hasta
encontrar el "\\n" y guarda lo que sobre para el siguiente mensaje (RF-21).
"""
import json

NOMBRE = "q-umplidor"
# Versión del protocolo: "MAYOR.MENOR". Cambia MENOR al agregar campos opcionales
# (los que no se conocen se ignoran); cambia MAYOR si un cliente anterior dejaría
# de funcionar. Cliente y servidor son compatibles si tienen la misma MAYOR.
VERSION = "1.0"

FIN = b"\n"
MAX_PETICION = 64 * 1024          # cliente -> servidor: un comando nunca necesita más
MAX_MENSAJE = MAX_PETICION        # nombre anterior, lo usan las pruebas de TC-033
MAX_RESPUESTA = 1024 * 1024       # servidor -> cliente: 1 MiB (por ejemplo, salida <id>)
MAX_SALIDA = MAX_RESPUESTA - 4096  # deja lugar para el resto del objeto JSON

# Códigos de error (campo "codigo"). Los programas deciden con el código; el
# texto de "error" es para la persona y puede cambiar sin cambiar la versión.
CLAVE_INCORRECTA = "CLAVE_INCORRECTA"          # se puede reintentar
DEMASIADOS_INTENTOS = "DEMASIADOS_INTENTOS"    # cierra
IP_NO_PERMITIDA = "IP_NO_PERMITIDA"            # cierra (RF-20)
MAX_CLIENTES = "MAX_CLIENTES"                  # cierra (RF-23)
VERSION_INCOMPATIBLE = "VERSION_INCOMPATIBLE"  # cierra (RNF-32)
SIN_AUTENTICAR = "SIN_AUTENTICAR"              # cierra: no mandó la clave a tiempo
PETICION_INVALIDA = "PETICION_INVALIDA"        # la conexión sigue
MENSAJE_GRANDE = "MENSAJE_GRANDE"              # cierra
INACTIVIDAD = "INACTIVIDAD"                    # cierra (RF-22)
SERVICIO_CERRANDO = "SERVICIO_CERRANDO"        # cierra (RF-15)


class MensajeInvalido(Exception):
    """El mensaje llegó completo pero no es UTF-8, no es JSON o no es un objeto.
    Se responde con un error y la conexión sigue."""


class MensajeDemasiadoGrande(Exception):
    """Llegaron más bytes que el máximo sin fin de mensaje. La conexión se cierra."""


class ConexionCerrada(Exception):
    """El otro lado cerró la conexión. 'incompletos' son los bytes de un mensaje
    que quedó a medias; se descartan porque nunca llegó completo."""

    def __init__(self, incompletos=0):
        super().__init__(f"conexión cerrada ({incompletos} bytes de un mensaje incompleto descartados)")
        self.incompletos = incompletos


def enviar_mensaje(conexion, datos):
    """Envía un mensaje completo. sendall repite el envío hasta mandar todos los
    bytes, aunque el sistema operativo solo acepte una parte en cada llamada."""
    conexion.sendall(json.dumps(datos, ensure_ascii=False).encode("utf-8") + FIN)


def decodificar(linea):
    """Convierte los bytes de un mensaje completo (sin el "\\n") en un dict."""
    linea = linea.rstrip(b"\r")  # por si el otro lado manda "\r\n"
    try:
        texto = linea.decode("utf-8")
    except UnicodeDecodeError:
        raise MensajeInvalido("el mensaje no está en UTF-8") from None
    try:
        datos = json.loads(texto)
    except ValueError:
        raise MensajeInvalido("el mensaje no es JSON válido") from None
    if not isinstance(datos, dict):
        raise MensajeInvalido("el mensaje debe ser un objeto JSON")
    return datos


# ------------------------------------------------------------ versión (RNF-32)

def leer_version(texto):
    """'1.0' -> (1, 0). Lanza ValueError si no tiene la forma MAYOR.MENOR."""
    if not isinstance(texto, str):
        raise ValueError("la versión debe ser un texto como \"1.0\"")
    partes = texto.strip().split(".")
    if len(partes) != 2 or not all(p.isdigit() for p in partes):
        raise ValueError(f"versión '{texto}' no válida: se espera MAYOR.MENOR, por ejemplo \"1.0\"")
    return int(partes[0]), int(partes[1])


def es_compatible(version_otro, propia=VERSION):
    """True si las dos versiones tienen la misma MAYOR. Una versión ausente o
    mal escrita no es compatible."""
    try:
        return leer_version(version_otro)[0] == leer_version(propia)[0]
    except ValueError:
        return False


def saludo(servidor):
    """Primer mensaje del servidor en cada conexión: dice qué protocolo y qué versión habla."""
    return {"protocolo": NOMBRE, "version": VERSION, "servidor": servidor}


def error(codigo, texto, cerrar=False, **extra):
    """Mensaje de error del servidor. Con cerrar=True, el servidor cierra después de enviarlo."""
    datos = {"codigo": codigo, "error": texto}
    if cerrar:
        datos["cerrar"] = True
    datos.update(extra)
    return datos


def recortar_salida(texto, maximo=MAX_SALIDA):
    """Devuelve (texto, recortado). Si la salida no cabe en una respuesta, se
    corta (sin partir un carácter UTF-8) y se avisa al final."""
    datos = texto.encode("utf-8")
    if len(datos) <= maximo:
        return texto, False
    aviso = (f"\n[salida recortada: se muestran {maximo // 1024} KiB de {len(datos) // 1024} KiB; "
             "el archivo completo está en el servidor]\n")
    corte = datos[:maximo - len(aviso.encode("utf-8"))].decode("utf-8", "ignore")
    return corte + aviso, True


class LectorMensajes:
    """Lee mensajes completos de un socket, sin importar cómo lleguen partidos."""

    def __init__(self, conexion, max_mensaje=MAX_PETICION):
        self.conexion = conexion
        self.max_mensaje = max_mensaje
        self.pendiente = bytearray()  # bytes recibidos que todavía no forman un mensaje completo

    def leer(self):
        """Devuelve el siguiente mensaje como dict.

        Lanza ConexionCerrada, MensajeDemasiadoGrande o MensajeInvalido; si el
        socket tiene timeout, también socket.timeout (TimeoutError).
        """
        while True:
            fin = self.pendiente.find(FIN)
            if fin != -1:
                linea = bytes(self.pendiente[:fin])
                del self.pendiente[:fin + 1]  # lo que sobra es el inicio del siguiente mensaje
                if len(linea) > self.max_mensaje:
                    raise MensajeDemasiadoGrande(f"mensaje de {len(linea)} bytes (máximo {self.max_mensaje})")
                return decodificar(linea)
            if len(self.pendiente) > self.max_mensaje:
                raise MensajeDemasiadoGrande(f"más de {self.max_mensaje} bytes sin fin de mensaje")
            trozo = self.conexion.recv(65536)
            if not trozo:
                incompletos = len(self.pendiente)
                self.pendiente.clear()
                raise ConexionCerrada(incompletos)
            self.pendiente += trozo
