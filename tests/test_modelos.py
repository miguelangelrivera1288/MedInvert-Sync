"""Pruebas unitarias para la lógica orientada a objetos de MedInvert-Sync."""

import datetime
import unittest

from modelos import EstadoFEFO, GestorInventario, LoteInsumo


class PruebasInventario(unittest.TestCase):
    """Valida registro, consulta, orden FEFO, ingresos, despachos y restricciones."""

    def setUp(self) -> None:
        self.hoy = datetime.date(2026, 12, 12)
        self.gestor = GestorInventario(cargar_datos_demo=False)

    def test_registrar_producto(self) -> None:
        lote = LoteInsumo(
            "MED-010",
            "Tapabocas N95",
            "L-2026-01",
            100,
            self.hoy + datetime.timedelta(days=120),
            "Estante A-1",
        )
        self.gestor.agregar_lote(lote)
        self.assertEqual(self.gestor.buscar_por_sku("MED-010").stock, 100)

    def test_consultar_stock(self) -> None:
        self.gestor.agregar_lote(
            LoteInsumo("MED-001", "Guantes", "L-1", 450, self.hoy + datetime.timedelta(days=60), "A-1")
        )
        self.assertEqual(self.gestor.calcular_kpis()["stock_total"], 450)

    def test_orden_fefo(self) -> None:
        lote_lejano = LoteInsumo("MED-001", "Guantes", "L-LEJ", 50, self.hoy + datetime.timedelta(days=120), "A-1")
        lote_cercano = LoteInsumo("MED-001", "Guantes", "L-CER", 30, self.hoy + datetime.timedelta(days=15), "A-2")
        self.gestor.agregar_lote(lote_lejano)
        self.gestor.agregar_lote(lote_cercano)
        ordenados = self.gestor.obtener_lotes_ordenados_fefo()
        self.assertEqual(ordenados[0].lote, "L-CER")

    def test_despacho_fefo(self) -> None:
        lote_cercano = LoteInsumo("MED-001", "Guantes", "L-CER", 30, self.hoy + datetime.timedelta(days=15), "A-2")
        lote_lejano = LoteInsumo("MED-001", "Guantes", "L-LEJ", 50, self.hoy + datetime.timedelta(days=120), "A-1")
        self.gestor.agregar_lote(lote_lejano)
        self.gestor.agregar_lote(lote_cercano)
        despachado = self.gestor.despachar_fefo("MED-001", 10, fecha_referencia=self.hoy)
        self.assertEqual(despachado.lote, "L-CER")
        self.assertEqual(despachado.stock, 20)

    def test_ingresar_stock(self) -> None:
        lote = LoteInsumo("MED-002", "Jeringas", "L-2", 80, self.hoy + datetime.timedelta(days=50), "B-3")
        lote.registrar_movimiento(20, es_salida=False, fecha_referencia=self.hoy)
        self.assertEqual(lote.stock, 100)

    def test_no_permitir_stock_insuficiente(self) -> None:
        lote = LoteInsumo("MED-002", "Jeringas", "L-2", 20, self.hoy + datetime.timedelta(days=50), "B-3")
        with self.assertRaises(ValueError):
            lote.registrar_movimiento(100, es_salida=True, fecha_referencia=self.hoy)

    def test_no_permitir_despacho_de_lote_vencido(self) -> None:
        lote_vencido = LoteInsumo("MED-003", "Solución Salina", "L-VEN", 15, self.hoy - datetime.timedelta(days=5), "C-2")
        self.assertEqual(lote_vencido.calcular_semaforo(self.hoy), EstadoFEFO.VENCIDO)
        with self.assertRaises(ValueError):
            lote_vencido.registrar_movimiento(5, es_salida=True, fecha_referencia=self.hoy)


if __name__ == "__main__":
    unittest.main()