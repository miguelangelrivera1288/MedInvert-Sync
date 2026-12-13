# MedInvert-Sync

Plataforma Web y Móvil de Gestión Logística e Inventarios para MiPyMEs Comercializadoras de Insumos Médicos, desarrollada bajo arquitectura de Programación Orientada a Objetos (POO) en Python.

## Integrantes y Contexto Académico

* **Autores:** María Fernanda Porres Riascos, Miguel Ángel Rivera Torres
* **Docente:** Ana Mosquera
* **Ubicación:** Neiva, Huila, Colombia — Diciembre de 2026

## Características Principales

* **Control de acceso por roles:** Perfiles diferenciados para `Administrador` (`admin / 1234`) y `Operario de Bodega` (`operario / 1234`).
* **Semaforización FEFO de 4 estados:** Clasificación automática según días al vencimiento (`Vencido`, `Crítico`, `Advertencia` y `Óptimo`) con bloqueo estricto de despacho sobre lotes vencidos.
* **Dashboard Ejecutivo:** Indicadores clave de rendimiento (`SKUs Registrados`, `Stock Total Unidades`, `Alertas Críticas FEFO`, `Lotes Saludables`) y matriz trazable ordenada por caducidad.
* **Simulador Móvil de Bodega:** Vista adaptable para consulta por SKU, registro de ingresos y despacho automático FEFO.

## Estructura del Proyecto

```text
MedInvert-Sync/
├── README.md
├── requirements.txt
├── modelos.py
├── app.py
├── tests/
│   └── test_modelos.py
└── docs/
    └── MedInvert_Sync_Documento_Final_Unificado_APA7.pdf
```

## Instalación y Ejecución

1. Crear y activar el entorno virtual:

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # En Windows: .venv\Scripts\activate
   ```
2. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```
3. Ejecutar las 7 pruebas unitarias:

   ```bash
   python -m unittest tests/test_modelos.py -v
   ```
4. Iniciar la aplicación:

   ```bash
   streamlit run app.py
   ```