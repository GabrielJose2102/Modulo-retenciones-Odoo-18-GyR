from odoo import models, fields, api
from datetime import date

class IslrRetentionLine(models.Model):
    _name = "islr.retention.line"
    _description = "Detalle de Retención ISLR"

    retention_id = fields.Many2one("islr.retention", string="Comprobante", ondelete="cascade", tracking=True)
    
    invoice_id = fields.Many2one("account.move", string="Factura relacionada", tracking=True)
    invoice_date = fields.Date(string="Fecha factura", tracking=True)
    concepto = fields.Char(string="Concepto de retención", help="Ej: Honorarios, comisiones")
    base_imponible = fields.Float(string="Base imponible", digits=(16, 4))
    porcentaje_retencion = fields.Float(string="Porcentaje (%)", digits=(16, 4), tracking=True)
    sustraendo = fields.Float(string="Sustraendo", digits=(16, 4), tracking=True)
    monto_retenido = fields.Float(string="Monto retenido", compute="_compute_monto", store=True, digits=(16, 4), tracking=True)
    base_imponible_bs = fields.Float(string="Base imponible (USD)", compute="_compute_bs_fields", store=True, digits=(16, 4))
    monto_retenido_bs = fields.Float(string="Monto retenido (USD)", compute="_compute_bs_fields", store=True, digits=(16, 4))

    nro_control = fields.Char(
        string="Nro. control",
        help="Número de control de la retención ISLR",
        tracking=True
    )

    nro_factura_proveedor = fields.Char(
        string="Nro. factura proveedor",
        help="Número de factura del proveedor relacionado con la retención ISLR",
        tracking=True
    )

    condicion_id = fields.Many2one(
        "retention.condition",
        string="Condición aplicada",
        help="Condición que se utilizó para aplicar esta línea de retención",
        tracking=True
    )

    account_second = fields.Many2one(
        'account.account',
        string='Cuenta Contable',
        store=True,
        readonly=False,
    )

    nro_control = fields.Char(
        string="Nro. control",
        help="Número de control de la retención ISLR",
        tracking=True
    )

    nro_factura_proveedor = fields.Char(
        string="Nro. factura proveedor",
        help="Número de factura del proveedor relacionado con la retención ISLR",
        tracking=True
    )

    @api.depends("base_imponible", "porcentaje_retencion", "sustraendo")
    def _compute_monto(self):
        for rec in self:
            rec.monto_retenido = max((rec.base_imponible * rec.porcentaje_retencion / 100.0) - rec.sustraendo, 0.0)


    @api.depends("base_imponible", "monto_retenido", "retention_id.rate_usd", "retention_id.currency_id")
    def _compute_bs_fields(self):
        for rec in self:
            tasa = rec.retention_id.rate_usd or 1.0  # evitar división entre cero
            moneda = rec.retention_id.currency_id

            if moneda and moneda.name == "USD":
                # Si la moneda es USD, se convierte a VES multiplicando por la tasa
                rec.base_imponible_bs = rec.base_imponible * tasa
                rec.monto_retenido_bs = rec.monto_retenido * tasa
            elif moneda and moneda.name == "VES":
                # Si la moneda es VES, se convierte a USD dividiendo entre la tasa
                rec.base_imponible_bs = rec.base_imponible
                rec.monto_retenido_bs = rec.monto_retenido 
            else:
                # Si no se especifica moneda, asumimos que es VES
                rec.base_imponible_bs = rec.base_imponible
                rec.monto_retenido_bs = rec.monto_retenido