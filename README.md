# 📊 Odoo Financial KPI ETL

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)
![Odoo](https://img.shields.io/badge/Odoo-XML--RPC%20API-714B67?style=flat&logo=odoo&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-ETL%20%26%20KPIs-150458?style=flat&logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-lightgrey?style=flat)

Script ligero y modular en Python conectado a la **API nativa XML-RPC de Odoo** (`account.move`) para extraer facturación de clientes, calcular KPIs financieros clave con Pandas y exportar informes ejecutivos automáticos en **Excel** y **Markdown**.

Incluye un **Modo Demo automático** con datos sintéticos que replica la estructura real de Odoo, permitiendo probar el flujo completo sin necesidad de tener un servidor ERP desplegado.

---

## 🔄 Arquitectura y Flujo de Datos

```mermaid
flowchart LR
    A[Odoo ERP<br/>account.move] -->|XML-RPC API| B(Extractor Python)
    C[Modo Demo<br/>Datos Sintéticos] -.->|Fallback / --demo| B
    B --> D[Transformación Pandas<br/>Cálculo de KPIs]
    D --> E[output/kpi_report.xlsx<br/>3 pestañas]
    D --> F[output/kpi_summary.md<br/>Resumen Ejecutivo]
