"""
Odoo Financial KPI ETL
----------------------
Extrae facturas de cliente (account.move) desde Odoo mediante XML-RPC,
calcula KPIs financieros clave con Pandas y exporta reportes en Markdown y Excel.
Incluye un modo demo automático con datos sintéticos si no hay credenciales.
"""

import os
import sys
import xmlrpc.client
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv

# Configuración de rutas
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def fetch_odoo_invoices() -> pd.DataFrame:
    """Conecta a Odoo vía XML-RPC y extrae facturas de cliente confirmadas."""
    load_dotenv(BASE_DIR / ".env")

    url = os.getenv("ODOO_URL")
    db = os.getenv("ODOO_DB")
    username = os.getenv("ODOO_USERNAME")
    api_key = os.getenv("ODOO_API_KEY")

    if not all([url, db, username, api_key]):
        print("[INFO] Credenciales de Odoo no detectadas en .env. Activando MODO DEMO...")
        return generate_demo_data()

    try:
        common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        uid = common.authenticate(db, username, api_key, {})

        if not uid:
            raise PermissionError("Autenticación fallida en Odoo. Revisa tus credenciales.")

        models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

        # Filtro: facturas de cliente ('out_invoice') publicadas ('posted')
        domain = [["move_type", "=", "out_invoice"], ["state", "=", "posted"]]
        fields = [
            "name",
            "partner_id",
            "invoice_date",
            "invoice_date_due",
            "amount_total",
            "amount_residual",
            "payment_state",
        ]

        records = models.execute_kw(
            db, uid, api_key, "account.move", "search_read", [domain], {"fields": fields}
        )

        if not records:
            print("[WARN] No se encontraron facturas en Odoo. Usando datos demo.")
            return generate_demo_data()

        df = pd.DataFrame(records)
        # Odoo devuelve partner_id como [id, "Nombre Cliente"]
        df["client_name"] = df["partner_id"].apply(
            lambda x: x[1] if isinstance(x, list) and len(x) > 1 else "Desconocido"
        )
        return df.drop(columns=["partner_id", "id"], errors="ignore")

    except Exception as e:
        print(f"[ERROR] Fallo en la conexión con Odoo ({e}). Activando MODO DEMO...")
        return generate_demo_data()


def generate_demo_data() -> pd.DataFrame:
    """Genera un dataset sintético que replica el modelo account.move de Odoo."""
    today = datetime.today().date()
    demo_records = [
        {"name": "INV/2027/0001", "client_name": "TechNova Solutions S.L.", "invoice_date": str(today - timedelta(days=45)), "invoice_date_due": str(today - timedelta(days=15)), "amount_total": 4500.00, "amount_residual": 4500.00, "payment_state": "not_paid"},
        {"name": "INV/2027/0002", "client_name": "AgroMurcia Export S.A.", "invoice_date": str(today - timedelta(days=30)), "invoice_date_due": str(today - timedelta(days=5)), "amount_total": 12800.50, "amount_residual": 0.00, "payment_state": "paid"},
        {"name": "INV/2027/0003", "client_name": "Logística Levante S.L.", "invoice_date": str(today - timedelta(days=25)), "invoice_date_due": str(today + timedelta(days=5)), "amount_total": 3200.00, "amount_residual": 3200.00, "payment_state": "not_paid"},
        {"name": "INV/2027/0004", "client_name": "AgroMurcia Export S.A.", "invoice_date": str(today - timedelta(days=20)), "invoice_date_due": str(today - timedelta(days=2)), "amount_total": 8900.00, "amount_residual": 4000.00, "payment_state": "partial"},
        {"name": "INV/2027/0005", "client_name": "Retail Mediterráneo S.L.", "invoice_date": str(today - timedelta(days=10)), "invoice_date_due": str(today + timedelta(days=20)), "amount_total": 1750.25, "amount_residual": 0.00, "payment_state": "paid"},
        {"name": "INV/2027/0006", "client_name": "TechNova Solutions S.L.", "invoice_date": str(today - timedelta(days=5)), "invoice_date_due": str(today + timedelta(days=25)), "amount_total": 6100.00, "amount_residual": 6100.00, "payment_state": "not_paid"},
    ]
    return pd.DataFrame(demo_records)


def calculate_kpis(df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Calcula KPIs financieros clave y el ranking de Top Clientes."""
    df["invoice_date"] = pd.to_datetime(df["invoice_date"])
    df["invoice_date_due"] = pd.to_datetime(df["invoice_date_due"])
    today = pd.Timestamp.today().normalize()

    # Facturas vencidas: fecha de vencimiento pasada y saldo pendiente > 0
    overdue_mask = (df["invoice_date_due"] < today) & (df["amount_residual"] > 0)
    overdue_df = df[overdue_mask]

    kpis = {
        "total_invoiced": round(df["amount_total"].sum(), 2),
        "total_invoices": len(df),
        "avg_ticket": round(df["amount_total"].mean(), 2),
        "overdue_amount": round(overdue_df["amount_residual"].sum(), 2),
        "overdue_count": len(overdue_df),
        "collection_rate_pct": round(
            ((df["amount_total"].sum() - df["amount_residual"].sum()) / df["amount_total"].sum()) * 100, 2
        ),
    }

    top_clients = (
        df.groupby("client_name", as_index=False)
        .agg(
            total_facturado=("amount_total", "sum"),
            pendiente_cobro=("amount_residual", "sum"),
            num_facturas=("name", "count"),
        )
        .sort_values(by="total_facturado", ascending=False)
    )

    return kpis, top_clients


def export_reports(df: pd.DataFrame, kpis: dict, top_clients: pd.DataFrame) -> None:
    """Exporta el resumen ejecutivo a Markdown y los datos estructurados a Excel."""
    # 1. Exportar a Excel (múltiples pestañas)
    excel_path = OUTPUT_DIR / "kpi_report.xlsx"
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        pd.DataFrame([kpis]).to_excel(writer, sheet_name="KPIs_Resumen", index=False)
        top_clients.to_excel(writer, sheet_name="Top_Clientes", index=False)
        df.to_excel(writer, sheet_name="Facturas_Detalle", index=False)

    # 2. Exportar a Markdown
    md_path = OUTPUT_DIR / "kpi_summary.md"
    md_content = f"""# Resumen Financiero de Facturación (Odoo ETL)
*Generado automáticamente el {datetime.now().strftime('%Y-%m-%d %H:%M')}*

## KPIs Principales
| Indicador | Valor |
| :--- | :---: |
| **Facturación Total** | {kpis['total_invoiced']:,.2f} € |
| **Número de Facturas** | {kpis['total_invoices']} |
| **Ticket Medio** | {kpis['avg_ticket']:,.2f} € |
| **Importe Vencido (Impagado)** | {kpis['overdue_amount']:,.2f} € ({kpis['overdue_count']} facturas) |
| **Tasa de Cobro Efectiva** | {kpis['collection_rate_pct']} % |

## Top Clientes por Facturación
{top_clients.to_markdown(index=False)}
"""
    md_path.write_text(md_content, encoding="utf-8")
    print(f"[OK] Reportes generados con éxito en: {OUTPUT_DIR}")


def main():
    force_demo = "--demo" in sys.argv
    df = generate_demo_data() if force_demo else fetch_odoo_invoices()
    kpis, top_clients = calculate_kpis(df)
    export_reports(df, kpis, top_clients)


if __name__ == "__main__":
    main()
