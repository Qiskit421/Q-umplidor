"""Pruebas unitarias del alcance de red (RF-20, RNF-12, RNF-13, ADR-0013), sin red.

Complementan test_control_acceso.py (ADR-0008) con el rango de VPN
100.64.0.0/10 y la validación de Q_INTERFAZ.
Se corren con: python3 -m unittest discover -s verif/test-cases -v
"""
import ipaddress
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import control_acceso  # noqa: E402


def red(texto):
    return ipaddress.ip_network(texto, strict=False)


class TestRedesAutorizables(unittest.TestCase):
    def test_localhost_y_privadas(self):
        for texto in ("127.0.0.1/32", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.1.0/24", "fd00::/8"):
            self.assertTrue(control_acceso.es_red_autorizable(red(texto)), texto)

    def test_vpn_rango_compartido(self):
        for texto in ("100.64.0.0/10", "100.100.0.0/16", "100.101.102.103/32"):
            self.assertTrue(control_acceso.es_red_autorizable(red(texto)), texto)

    def test_publicas_o_que_incluyen_internet(self):
        for texto in ("8.8.8.0/24", "0.0.0.0/0", "100.128.0.0/16", "100.0.0.0/8", "1.1.1.1/32", "2001:4860::/32"):
            self.assertFalse(control_acceso.es_red_autorizable(red(texto)), texto)

    def test_q_redes_permitidas_acepta_vpn(self):
        with mock.patch.dict(os.environ, {"Q_REDES_PERMITIDAS": "100.64.0.0/10, 192.168.0.0/16"}):
            redes = control_acceso.leer_redes_permitidas()
        politica = control_acceso.AccessPolicy(redes)
        self.assertTrue(politica.is_allowed("100.90.1.2"))
        self.assertTrue(politica.is_allowed("192.168.50.7"))
        self.assertFalse(politica.is_allowed("100.128.0.1"))
        self.assertFalse(politica.is_allowed("127.0.0.1"))

    def test_q_redes_permitidas_rechaza_publica(self):
        with mock.patch.dict(os.environ, {"Q_REDES_PERMITIDAS": "127.0.0.1/32,8.8.8.8"}):
            with self.assertRaises(SystemExit) as error:
                control_acceso.leer_redes_permitidas()
        self.assertIn("RNF-13", str(error.exception))

    def test_ipv4_no_coincide_con_red_ipv6(self):
        politica = control_acceso.AccessPolicy([red("::1/128")])
        self.assertFalse(politica.is_allowed("127.0.0.1"))


class TestInterfaz(unittest.TestCase):
    def test_validas(self):
        casos = {"127.0.0.1": "127.0.0.1", "localhost": "127.0.0.1", " 192.168.1.10 ": "192.168.1.10",
                 "10.8.0.1": "10.8.0.1", "100.101.1.2": "100.101.1.2", "0.0.0.0": "0.0.0.0"}
        for entrada, esperado in casos.items():
            self.assertEqual(control_acceso.validar_interfaz(entrada), esperado, entrada)

    def test_publica_se_rechaza(self):
        for entrada in ("8.8.8.8", "100.128.0.1", "1.2.3.4"):
            with self.assertRaises(SystemExit, msg=entrada) as error:
                control_acceso.validar_interfaz(entrada)
            self.assertIn("pública", str(error.exception))

    def test_texto_invalido_o_ipv6_se_rechaza(self):
        for entrada in ("", "mi-servidor", "::1", "300.1.1.1"):
            with self.assertRaises(SystemExit, msg=entrada):
                control_acceso.validar_interfaz(entrada)


if __name__ == "__main__":
    unittest.main()
