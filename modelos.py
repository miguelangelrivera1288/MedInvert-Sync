"""
modelos.py - Capa de Dominio y Lógica de Negocio (POO) de MedInvert-Sync.
Plataforma Web y Móvil de Gestión Logística e Inventarios para MiPyMEs
Comercializadoras de Insumos Médicos.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional

import pandas as pd


class RolUsuario(Enum):
    """Define los roles operativos autorizados dentro de MedInvert-Sync."""

    ADMINISTRADOR = "Administrador"
    OPERARIO = "Operario de Bodega"


class EstadoFEFO(Enum):
    """Clasificación de semaforización según días restantes al vencimiento."""

    VENCIDO = "⚫ Vencido"
    CRITICO = "🔴 Crítico (FEFO Priority)"
    ADVERTENCIA = "🟡 Advertencia (31-90 días)"
    OPTIMO = "🟢 Óptimo (>90 días)"


@dataclass
class Usuario:
    """Representa un usuario autenticado con credenciales y rol asignado."""

    username: str
    password: str
    rol: RolUsuario

    def autenticar(self, clave_ingresada: str) -> bool:
        """Valida la contraseña ingresada contra la credencial del usuario."""
        return self.password == clave_ingresada


@dataclass
class LoteInsumo:
    """Entidad de dominio que modela un lote de insumo médico en bodega."""

    sku: str
    insumo: str
    lote: str
    stock: int
    vencimiento: datetime.date
    ubicacion: str

    def dias_para_vencer(self, fecha_referencia: Optional[datetime.date] = None) -> int:
        """Calcula los días calendario restantes hasta la fecha de expiración."""
        hoy = fecha_referencia or datetime.date.today()
        return (self.vencimiento - hoy).days

    def calcular_semaforo(self, fecha_referencia: Optional[datetime.date] = None) -> EstadoFEFO:
        """Determina el estado FEFO del lote según su cercanía al vencimiento."""
        dias = self.dias_para_vencer(fecha_referencia)
        if dias < 0:
            return EstadoFEFO.VENCIDO
        if dias <= 30:
            return EstadoFEFO.CRITICO
        if dias <= 90:
            return EstadoFEFO.ADVERTENCIA
        return EstadoFEFO.OPTIMO

    def registrar_movimiento(
        self,
        cantidad: int,
        es_salida: bool,
        fecha_referencia: Optional[datetime.date] = None,
    ) -> None:
        """Actualiza el stock validando lotes vencidos y saldos negativos."""
        if cantidad <= 0:
            raise ValueError("La cantidad de movimiento debe ser mayor a cero.")
        if es_salida:
            if self.calcular_semaforo(fecha_referencia) == EstadoFEFO.VENCIDO:
                raise ValueError(
                    f"Operación bloqueada: el lote {self.lote} ({self.sku}) está vencido."
                )
            if cantidad > self.stock:
                raise ValueError(
                    f"Stock insuficiente para {self.sku} (disponible: {self.stock})."
                )
            self.stock -= cantidad
        else:
            self.stock += cantidad

    def to_dict(self) -> Dict[str, object]:
        """Serializa el lote a diccionario para visualización tabular."""
        return {
            "SKU": self.sku,
            "Insumo": self.insumo,
            "Lote": self.lote,
            "Stock": self.stock,
            "Vencimiento": self.vencimiento,
            "Ubicación": self.ubicacion,
            "Estado FEFO": self.calcular_semaforo().value,
        }


class ServicioAutenticacion:
    """Gestiona el catálogo de usuarios y el control de acceso por roles."""

    def __init__(self) -> None:
        self._usuarios: Dict[str, Usuario] = {
            "admin": Usuario("admin", "1234", RolUsuario.ADMINISTRADOR),
            "operario": Usuario("operario", "1234", RolUsuario.OPERARIO),
        }

    def iniciar_sesion(self, username: str, password: str) -> Optional[Usuario]:
        """Verifica credenciales y retorna el objeto Usuario si son válidas."""
        usuario = self._usuarios.get(username.strip().lower())
        if usuario and usuario.autenticar(password):
            return usuario
        return None


class GestorInventario:
    """Repositorio en memoria y lógica de negocio para lotes e indicadores FEFO."""

    def __init__(self, cargar_datos_demo: bool = True) -> None:
        self._lotes: List[LoteInsumo] = []
        if cargar_datos_demo:
            self._lotes = [
                LoteInsumo(
                    "MED-001",
                    "Guantes de Látex Nitrilo (Caja x 100)",
                    "L-2024-50A",
                    450,
                    datetime.date(2026, 12, 15),
                    "Estante A-1",
                ),
                LoteInsumo(
                    "MED-002",
                    "Jeringas 5ml con Aguja Desc.",
                    "L-2025-12B",
                    80,
                    datetime.date(2026, 11, 25),
                    "Estante B-3",
                ),
                LoteInsumo(
                    "MED-003",
                    "Solución Salina 0.9% 500ml",
                    "L-2023-99C",
                    15,
                    datetime.date(2026, 11, 10),
                    "Estante C-2",
                ),
                LoteInsumo(
                    "MED-004",
                    "Catéter Intravenoso 20G",
                    "L-2026-04D",
                    300,
                    datetime.date(2027, 5, 20),
                    "Estante A-4",
                ),
            ]

    def obtener_lotes_ordenados_fefo(self) -> List[LoteInsumo]:
        """Retorna los lotes ordenados ascendentemente por fecha de vencimiento."""
        return sorted(self._lotes, key=lambda lote: lote.vencimiento)

    def obtener_dataframe(self) -> pd.DataFrame:
        """Convierte la colección de lotes en un DataFrame ordenado por FEFO."""
        registros = [lote.to_dict() for lote in self.obtener_lotes_ordenados_fefo()]
        return pd.DataFrame(registros)

    def agregar_lote(self, nuevo_lote: LoteInsumo) -> None:
        """Registra un nuevo lote validando que el SKU no esté vacío."""
        if not nuevo_lote.sku.strip():
            raise ValueError("El código SKU es obligatorio.")
        self._lotes.append(nuevo_lote)

    def buscar_por_sku(self, sku: str) -> Optional[LoteInsumo]:
        """Localiza el primer lote activo por su identificador SKU según orden FEFO."""
        for lote in self.obtener_lotes_ordenados_fefo():
            if lote.sku == sku:
                return lote
        return None

    def despachar_fefo(
        self,
        sku: str,
        cantidad: int,
        fecha_referencia: Optional[datetime.date] = None,
    ) -> LoteInsumo:
        """Despacha unidades del lote vigente con vencimiento más próximo (FEFO)."""
        candidatos = [
            lote
            for lote in self.obtener_lotes_ordenados_fefo()
            if lote.sku == sku
            and lote.calcular_semaforo(fecha_referencia) != EstadoFEFO.VENCIDO
            and lote.stock > 0
        ]
        if not candidatos:
            raise ValueError(f"No hay lotes vigentes disponibles para {sku}.")
        lote_prioritario = candidatos[0]
        lote_prioritario.registrar_movimiento(
            cantidad, es_salida=True, fecha_referencia=fecha_referencia
        )
        return lote_prioritario

    def listar_skus(self) -> List[str]:
        """Retorna la lista de códigos SKU únicos activos en bodega."""
        return list(dict.fromkeys(lote.sku for lote in self._lotes))

    def calcular_kpis(self) -> Dict[str, int]:
        """Calcula métricas agregadas para el tablero ejecutivo."""
        total_skus = len(self._lotes)
        stock_total = sum(lote.stock for lote in self._lotes)
        criticos = sum(
            1
            for lote in self._lotes
            if lote.calcular_semaforo() in (EstadoFEFO.CRITICO, EstadoFEFO.VENCIDO)
        )
        optimos = sum(
            1 for lote in self._lotes if lote.calcular_semaforo() == EstadoFEFO.OPTIMO
        )
        return {
            "total_skus": total_skus,
            "stock_total": stock_total,
            "criticos": criticos,
            "optimos": optimos,
        }