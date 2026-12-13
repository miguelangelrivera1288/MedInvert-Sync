"""
app.py - Interfaz Web Administrativa y Simulador Móvil de MedInvert-Sync.
Consume las clases de dominio definidas en modelos.py.
"""

import datetime
import streamlit as st

from modelos import (
    GestorInventario,
    LoteInsumo,
    RolUsuario,
    ServicioAutenticacion,
)


class AplicacionMedInvert:
    """Controlador de interfaz gráfica para MedInvert-Sync en Streamlit."""

    def __init__(self) -> None:
        st.set_page_config(
            page_title="MedInvert-Sync | Gestión Logística",
            page_icon="🏥",
            layout="wide",
        )
        if "auth_service" not in st.session_state:
            st.session_state.auth_service = ServicioAutenticacion()
        if "gestor" not in st.session_state:
            st.session_state.gestor = GestorInventario(cargar_datos_demo=True)
        if "usuario_actual" not in st.session_state:
            st.session_state.usuario_actual = None

    def render_banner(self) -> None:
        """Renderiza el encabezado institucional superior."""
        st.markdown(
            """
            <div style="background: linear-gradient(90deg, #0F3D5E 0%, #0D8A7E 100%);
                        padding: 1.4rem 1.8rem; border-radius: 10px; color: white; margin-bottom: 1rem;">
                <h1 style="margin: 0; font-size: 2rem;">🏥 MedInvert-Sync</h1>
                <p style="margin: 0.3rem 0 0 0; opacity: 0.9;">
                    Gestión Logística e Inventarios Inteligentes para MiPyMEs de Insumos Médicos
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def render_login(self) -> None:
        """Dibuja la pantalla de acceso seguro al sistema."""
        st.subheader("🔐 Acceso Seguro al Sistema")
        st.caption("Ingrese sus credenciales para iniciar sesión.")
        with st.form("form_login"):
            usuario = st.text_input("Usuario", placeholder="admin / operario")
            clave = st.text_input("Contraseña", type="password")
            enviar = st.form_submit_button("Ingresar a la Plataforma")
            if enviar:
                autenticado = st.session_state.auth_service.iniciar_sesion(usuario, clave)
                if autenticado:
                    st.session_state.usuario_actual = autenticado
                    st.rerun()
                else:
                    st.error("Credenciales inválidas. Verifique usuario y contraseña.")

    def render_dashboard(self) -> None:
        """Renderiza los indicadores logísticos y la matriz trazable de inventario."""
        gestor: GestorInventario = st.session_state.gestor
        kpis = gestor.calcular_kpis()
        st.subheader("📊 Indicadores de Rendimiento Logístico")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("SKUs Registrados", kpis["total_skus"])
        c2.metric("Stock Total Unidades", kpis["stock_total"])
        c3.metric("Alertas Críticas FEFO", kpis["criticos"])
        c4.metric("Lotes Saludables", kpis["optimos"])

        st.markdown("---")
        st.subheader("📋 Matriz Trazable de Inventario")
        st.dataframe(gestor.obtener_dataframe(), use_container_width=True)

    def render_control_fefo(self) -> None:
        """Muestra rotación FEFO y el formulario de registro de nuevos lotes."""
        gestor: GestorInventario = st.session_state.gestor
        st.subheader("📦 Rotación FEFO y Registro de Lotes")
        st.dataframe(gestor.obtener_dataframe(), use_container_width=True)
        st.markdown("---")

        with st.expander("➕ Registrar Nuevo Lote de Medicamento / Insumo"):
            with st.form("form_nuevo_lote", clear_on_submit=True):
                col1, col2 = st.columns(2)
                sku = col1.text_input("Código SKU", placeholder="MED-005")
                insumo = col2.text_input("Nombre del Insumo")
                lote = col1.text_input("Número de Lote")
                stock = col2.number_input("Unidades en Stock", min_value=1, step=1)
                vencimiento = col1.date_input(
                    "Fecha de Vencimiento",
                    value=datetime.date.today() + datetime.timedelta(days=180),
                )
                ubicacion = col2.text_input("Ubicación Bodega")
                if st.form_submit_button("Guardar Registro Lote"):
                    if not insumo.strip() or not lote.strip() or not ubicacion.strip():
                        st.error("Todos los campos del lote son obligatorios.")
                        return
                    try:
                        nuevo = LoteInsumo(sku, insumo, lote, int(stock), vencimiento, ubicacion)
                        gestor.agregar_lote(nuevo)
                        st.success(f"Lote {lote} ({sku}) registrado correctamente.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

    def render_simulador_movil(self) -> None:
        """Interfaz móvil para operarios de bodega: consulta, ingresos y despachos."""
        gestor: GestorInventario = st.session_state.gestor
        st.subheader("📱 Interfaz Móvil para Operarios de Bodega")
        st.caption("Simulación de terminales Android portátiles para consultar y registrar movimientos.")
        skus = gestor.listar_skus()
        if not skus:
            st.info("No hay SKUs registrados en bodega.")
            return

        st.markdown("**📷 ESCÁNER QR / BARRAS SIMULADO**")
        sku_sel = st.selectbox("Simular lectura de etiqueta SKU:", skus)
        lote_vista = gestor.buscar_por_sku(sku_sel)
        if lote_vista:
            st.info(
                f"**Insumo:** {lote_vista.insumo} | **Lote prioritario:** {lote_vista.lote} | "
                f"**Ubicación:** {lote_vista.ubicacion} | **Stock:** {lote_vista.stock}"
            )
        tipo_mov = st.radio("Tipo de Movimiento", ["Despacho (Salida FEFO)", "Ingreso (Entrada)"])
        cantidad = st.number_input("Cantidad", min_value=1, step=1)
        if st.button("Confirmar Movimiento en Bodega"):
            try:
                if tipo_mov.startswith("Despacho"):
                    lote_afectado = gestor.despachar_fefo(sku_sel, int(cantidad))
                    st.success(
                        f"Despacho FEFO exitoso del lote {lote_afectado.lote}. "
                        f"Stock restante: {lote_afectado.stock}"
                    )
                else:
                    lote_obj = gestor.buscar_por_sku(sku_sel)
                    if lote_obj:
                        lote_obj.registrar_movimiento(int(cantidad), es_salida=False)
                        st.success(f"Ingreso registrado. Nuevo stock: {lote_obj.stock}")
            except ValueError as err:
                st.error(str(err))

    def ejecutar(self) -> None:
        """Punto de entrada principal con control de permisos por rol."""
        if st.session_state.usuario_actual is None:
            self.render_login()
            return

        usuario = st.session_state.usuario_actual
        st.sidebar.info(f"👤 **{usuario.rol.value}**\n\nSesión Activa - En línea")

        if usuario.rol == RolUsuario.ADMINISTRADOR:
            modulos = [
                "📊 Dashboard Ejecutivo",
                "📦 Control de Inventario (FEFO)",
                "📱 Simulador Móvil Bodega",
            ]
        else:
            modulos = ["📊 Dashboard Ejecutivo", "📱 Simulador Móvil Bodega"]

        opcion = st.sidebar.radio("Navegación del Sistema", modulos)
        if st.sidebar.button("🚪 Cerrar Sesión"):
            st.session_state.usuario_actual = None
            st.rerun()

        self.render_banner()
        if opcion == "📊 Dashboard Ejecutivo":
            self.render_dashboard()
        elif opcion == "📦 Control de Inventario (FEFO)":
            self.render_control_fefo()
        else:
            self.render_simulador_movil()


if __name__ == "__main__":
    AplicacionMedInvert().ejecutar()