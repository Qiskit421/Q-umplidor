"""Pruebas unitarias del protocolo versionado (RNF-32, ADR-0011), sin red.

Se corren con: python3 -m unittest discover -s verif/test-cases -v
"""
import socket
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import protocolo  # noqa: E402


class TestVersion(unittest.TestCase):
    def test_version_actual_tiene_forma_mayor_menor(self):
        self.assertEqual(protocolo.leer_version(protocolo.VERSION), (1, 0))

    def test_misma_mayor_es_compatible(self):
        for version in ("1.0", "1.1", "1.25"):
            self.assertTrue(protocolo.es_compatible(version), version)

    def test_otra_mayor_no_es_compatible(self):
        for version in ("0.9", "2.0", "10.0"):
            self.assertFalse(protocolo.es_compatible(version), version)

    def test_version_ausente_o_mal_escrita_no_es_compatible(self):
        for version in (None, "", "1", "1.0.0", "uno.cero", "v1.0", 1.0, 1, ["1.0"]):
            self.assertFalse(protocolo.es_compatible(version), repr(version))

    def test_leer_version_rechaza_formatos_invalidos(self):
        for version in ("1", "1.", ".1", "1.0.2", "a.b", " ", 1.0):
            with self.assertRaises(ValueError, msg=repr(version)):
                protocolo.leer_version(version)


class TestMensajes(unittest.TestCase):
    def test_saludo_dice_protocolo_y_version(self):
        self.assertEqual(protocolo.saludo("srv"),
                         {"protocolo": "q-umplidor", "version": protocolo.VERSION, "servidor": "srv"})

    def test_error_sin_cierre(self):
        self.assertEqual(protocolo.error(protocolo.PETICION_INVALIDA, "x"),
                         {"codigo": "PETICION_INVALIDA", "error": "x"})

    def test_error_con_cierre_y_extra(self):
        datos = protocolo.error(protocolo.CLAVE_INCORRECTA, "clave", cerrar=True, intentos_restantes=1)
        self.assertEqual(datos, {"codigo": "CLAVE_INCORRECTA", "error": "clave", "cerrar": True,
                                 "intentos_restantes": 1})

    def test_codigos_son_distintos(self):
        codigos = [protocolo.CLAVE_INCORRECTA, protocolo.DEMASIADOS_INTENTOS, protocolo.IP_NO_PERMITIDA,
                   protocolo.MAX_CLIENTES, protocolo.VERSION_INCOMPATIBLE, protocolo.SIN_AUTENTICAR,
                   protocolo.PETICION_INVALIDA, protocolo.MENSAJE_GRANDE, protocolo.INACTIVIDAD,
                   protocolo.SERVICIO_CERRANDO]
        self.assertEqual(len(codigos), len(set(codigos)))

    def test_respuesta_cabe_aunque_supere_la_peticion(self):
        self.assertGreater(protocolo.MAX_RESPUESTA, protocolo.MAX_PETICION)
        self.assertLess(protocolo.MAX_SALIDA, protocolo.MAX_RESPUESTA)


class TestRecorte(unittest.TestCase):
    def test_salida_corta_no_se_toca(self):
        self.assertEqual(protocolo.recortar_salida("hola\n"), ("hola\n", False))

    def test_salida_larga_se_recorta_con_aviso(self):
        texto, recortada = protocolo.recortar_salida("x" * 5000, maximo=1000)
        self.assertTrue(recortada)
        self.assertLessEqual(len(texto.encode("utf-8")), 1000)
        self.assertIn("salida recortada", texto)

    def test_no_parte_un_caracter_utf8(self):
        texto, recortada = protocolo.recortar_salida("ñ" * 3000, maximo=1001)
        self.assertTrue(recortada)
        texto.encode("utf-8").decode("utf-8")  # sigue siendo UTF-8 válido
        self.assertLessEqual(len(texto.encode("utf-8")), 1001)

    def test_respuesta_recortada_viaja_completa(self):
        """Una respuesta del tamaño máximo pasa por un lector de respuestas."""
        a, b = socket.socketpair()
        try:
            b.settimeout(5)
            salida, _ = protocolo.recortar_salida("y" * (2 * protocolo.MAX_RESPUESTA))
            hilo_envio = __import__("threading").Thread(
                target=protocolo.enviar_mensaje, args=(a, {"salida": salida, "recortada": True}))
            hilo_envio.start()
            leido = protocolo.LectorMensajes(b, max_mensaje=protocolo.MAX_RESPUESTA).leer()
            hilo_envio.join(5)
            self.assertTrue(leido["recortada"])
            self.assertEqual(leido["salida"], salida)
        finally:
            a.close()
            b.close()


if __name__ == "__main__":
    unittest.main()
