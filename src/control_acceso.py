"""Restricción de acceso: localhost, LAN autorizada o VPN (RF-20, RNF-12, RNF-13).

Decisiones: ADR-0008 (filtro por red permitida) y ADR-0013 (alcance de red:
rango de VPN 100.64.0.0/10 e interfaz de escucha).
"""
import ipaddress
import os

# RFC 6598 (espacio compartido, "CGNAT"). No se enruta en Internet; lo usan VPN
# como Tailscale (100.64.0.0/10) para las IP de sus equipos. Python no lo marca
# como is_private, por eso se agrega a mano (ADR-0013).
RED_VPN_COMPARTIDA = ipaddress.ip_network("100.64.0.0/10")

TODAS_LAS_INTERFACES = "0.0.0.0"


def es_red_autorizable(red):
    """True si la red es localhost, privada (RFC 1918 / ULA) o del rango de VPN.
    Cualquier red que incluya direcciones de Internet se rechaza (RNF-13)."""
    if red.is_loopback or red.is_private:
        return True
    return red.version == 4 and red.subnet_of(RED_VPN_COMPARTIDA)


def leer_redes_permitidas():
    """Q_REDES_PERMITIDAS="192.168.1.0/24,127.0.0.1/32"; por defecto solo localhost (RNF-12)."""
    texto = os.environ.get("Q_REDES_PERMITIDAS", "127.0.0.1/32,::1/128")
    redes = []
    for parte in texto.split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            red = ipaddress.ip_network(parte, strict=False)
        except ValueError:
            raise SystemExit(f"Q_REDES_PERMITIDAS: '{parte}' no es una red válida (ejemplo: 192.168.1.0/24)")
        if not es_red_autorizable(red):
            raise SystemExit(f"Q_REDES_PERMITIDAS: '{parte}' no es localhost, una red privada ni "
                             f"una VPN (100.64.0.0/10); el servicio no se expone a Internet (RNF-13)")
        redes.append(red)
    if not redes:
        raise SystemExit("Q_REDES_PERMITIDAS no puede estar vacía")
    return redes


def validar_interfaz(texto):
    """Revisa Q_INTERFAZ antes de abrir el puerto (RNF-12, RNF-13).

    Acepta localhost, una IP privada o de VPN de esta computadora, o 0.0.0.0
    (todas las interfaces; entonces solo el filtro de redes protege). Rechaza
    una IP pública: escuchar en ella expondría el servicio a Internet.
    Devuelve la dirección IPv4 normalizada.
    """
    texto = (texto or "").strip()
    if texto == "localhost":
        return "127.0.0.1"
    try:
        ip = ipaddress.ip_address(texto)
    except ValueError:
        raise SystemExit(f"Q_INTERFAZ: '{texto}' no es una dirección IPv4 (ejemplos: 127.0.0.1, "
                         f"192.168.1.10, 0.0.0.0)")
    if ip.version != 4:
        raise SystemExit("Q_INTERFAZ: el servidor solo escucha en IPv4 (ejemplos: 127.0.0.1, 192.168.1.10)")
    if str(ip) == TODAS_LAS_INTERFACES:
        return TODAS_LAS_INTERFACES
    if not es_red_autorizable(ipaddress.ip_network(f"{ip}/32")):
        raise SystemExit(f"Q_INTERFAZ: {ip} es una dirección pública; el servicio no debe "
                         f"exponerse a Internet (RNF-13). Usa la IP de la LAN o de la VPN.")
    return str(ip)


class AccessPolicy:
    def __init__(self, redes):
        self._redes = list(redes)

    @property
    def redes(self):
        return list(self._redes)

    def is_allowed(self, ip_str):
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        return any(ip.version == red.version and ip in red for red in self._redes)
