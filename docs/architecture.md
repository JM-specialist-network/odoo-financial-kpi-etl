# Arquitectura Técnica simple + Diccionario de Datos

## Modelo de consulta en Odoo
- **Modelo:** `account.move`
- **En el dominio aplicado:** `[['move_type', '=', 'out_invoice'], ['state', '=', 'posted']]`
  - Garantiza que solo se procesen facturas de cliente confirmadas, excluyendo borradores, rectificativas o facturas de proveedor.

## Campos extraídos
| Campo Odoo | Tipo | Uso en el ETL |
| :--- | :--- | :--- |
| `name` | `str` | Número identificador de la factura. |
| `partner_id` | `list` | Tupla `[id, nombre]` transformada a `client_name`. |
| `invoice_date` | `date` | Fecha de emisión de la factura. |
| `invoice_date_due` | `date` | Fecha límite de cobro (usada para detectar impagos). |
| `amount_total` | `float` | Importe total facturado (impuestos incluidos). |
| `amount_residual` | `float` | Importe pendiente de cobro. |
| `payment_state` | `str` | Estado de pago (`paid`, `partial`, `not_paid`). |
