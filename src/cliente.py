"""Q-umplidor Network Edition: cliente.

Usa la cola de un servidor Q-umplidor desde otra computadora de la misma red.
Los trabajos se ejecutan y se guardan en el servidor; aquí no se guarda nada.

Uso: python cliente.py                 (busca el servidor solo)
     python cliente.py <IP>            (si la búsqueda no lo encuentra)
     python cliente.py <IP>:<PUERTO>   (si el servidor usa otro Q_PUERTO)

Habla el protocolo versionado de protocolo.py (RNF-32): primero lee el saludo
del servidor y no manda la clave si la versión MAYOR no coincide.
"""
import json
import os
import socket
import sys

import protocolo

PUERTO = int(os.environ.get("Q_PUERTO", "5000"))
PUERTO_DESCUBRIMIENTO = 5001
MENSAJE_BUSQUEDA = b"Q-UMPLIDOR?"


def ip_local():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as prueba:
        try:
            prueba.connect(("10.255.255.255", 1))  # no envía nada; solo elige la interfaz de red
            return prueba.getsockname()[0]
        except OSError:
            return None


def buscar_servidor():
    """Pregunta a toda la red si hay un servidor Q-umplidor. Devuelve (ip, puerto, nombre) o None."""
    destinos = ["255.255.255.255", "127.0.0.1"]
    propia = ip_local()
    if propia:
        destinos.append(propia.rsplit(".", 1)[0] + ".255")  # la red local de esta computadora
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        udp.settimeout(2)
        for destino in destinos:
            try:
                udp.sendto(MENSAJE_BUSQUEDA, (destino, PUERTO_DESCUBRIMIENTO))
            except OSError:
                pass  # esa ruta no existe en esta red
        try:
            datos, (ip, _) = udp.recvfrom(1024)
            respuesta = json.loads(datos)
            return ip, int(respuesta["puerto"]), respuesta.get("nombre", ip)
        except (OSError, ValueError, KeyError):
            return None


enviar = protocolo.enviar_mensaje


class ServidorCerro(Exception):
    """El servidor avisó que cierra la conexión (por ejemplo, por inactividad)."""


def recibir(lector):
    """Lee la siguiente respuesta completa, aunque llegue en varios pedazos."""
    respuesta = lector.leer()
    if respuesta.get("cerrar"):
        raise ServidorCerro(respuesta.get("error", "el servidor cerró la conexión"))
    return respuesta


def leer_destino(texto):
    """'192.168.1.10' -> (ip, 5000); '192.168.1.10:6000' -> (ip, 6000)."""
    ip, separador, puerto = texto.rpartition(":")
    if not separador:
        return texto, PUERTO
    if not puerto.isdigit() or not 1 <= int(puerto) <= 65535:
        raise ValueError(f"puerto no válido: '{puerto}'")
    return ip, int(puerto)


def main():
    if len(sys.argv) > 2:
        print("Uso: python cliente.py [IP del servidor]")
        return 1
    if len(sys.argv) == 2:
        try:
            ip, puerto = leer_destino(sys.argv[1])
        except ValueError as error:
            print(f"Uso: python cliente.py [IP[:PUERTO]] ({error})")
            return 1
        nombre = ip
    else:
        print("Buscando un servidor Q-umplidor en la red...")
        encontrado = buscar_servidor()
        if encontrado is None:
            print("No se encontró ningún servidor. Usa la IP que muestra el servidor:")
            print("  python cliente.py <IP del servidor>")
            return 1
        ip, puerto, nombre = encontrado

    try:
        conexion = socket.create_connection((ip, puerto), timeout=5)
    except OSError as error:
        print(f"No se pudo conectar con {ip}:{puerto}: {error.strerror or error}")
        return 1
    conexion.settimeout(None)

    # Las respuestas pueden ser más grandes que las peticiones (salida <id>).
    lector = protocolo.LectorMensajes(conexion, max_mensaje=protocolo.MAX_RESPUESTA)
    with conexion:
        try:
            # RNF-32: el servidor saluda primero con su versión, o con el motivo del rechazo.
            conexion.settimeout(10)
            saludo = recibir(lector)
            conexion.settimeout(None)
            version_servidor = saludo.get("version")
            if saludo.get("protocolo") != protocolo.NOMBRE or not protocolo.es_compatible(version_servidor):
                print(f"Versión de protocolo incompatible: el servidor usa {version_servidor!r} y este "
                      f"cliente {protocolo.VERSION}. Usa el cliente de la misma versión que el servidor.")
                return 1
            nombre = saludo.get("servidor", nombre)

            while True:  # el servidor cierra la conexión al tercer intento fallido
                clave = input(f"Clave de acceso de {nombre}: ").strip()
                enviar(conexion, {"version": protocolo.VERSION, "clave": clave})
                respuesta = recibir(lector)  # DEMASIADOS_INTENTOS llega con cerrar=true
                if respuesta.get("ok"):
                    nombre = respuesta.get("servidor", nombre)
                    break
                restantes = respuesta.get("intentos_restantes")
                print("Clave incorrecta." + (f" Intentos restantes: {restantes}." if restantes else ""))

            print(f"Conectado a Q-umplidor en {nombre} ({ip}), protocolo {version_servidor}.")
            print("Escribe help para ver los comandos o salir para desconectarte.")
            while True:
                entrada = input(f"Q-umplidor@{ip}> ").strip()
                if not entrada:
                    continue
                if entrada in ("salir", "exit"):
                    break
                enviar(conexion, {"comando": entrada})
                respuesta = recibir(lector)
                print(respuesta.get("salida", ""), end="")
        except (KeyboardInterrupt, EOFError):
            print()
        except ServidorCerro as aviso:
            print(f"El servidor cerró la conexión: {aviso}")
            print("Vuelve a ejecutar python cliente.py para reconectarte.")
            return 1
        except socket.timeout:
            print(f"{ip}:{puerto} no respondió con el saludo de Q-umplidor (¿es el puerto correcto?).")
            return 1
        except (protocolo.ConexionCerrada, protocolo.MensajeInvalido, protocolo.MensajeDemasiadoGrande, OSError):
            print("Se perdió la conexión con el servidor.")
            print("Vuelve a ejecutar python cliente.py para reconectarte.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
