from odoo import models, fields, api

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    rate_usd = fields.Float(
        string='Tasa Actual',
        related='order_id.rate_usd',
        store=True,
        digits=(16, 8)
    )

    price_unit_usd = fields.Float(
        string='Precio Bs',
        compute='_compute_price_unit_usd',
        store=True,
        digits=(16, 4)
    )

    import_usd = fields.Float(
        string='Importe Bs',
        compute='_compute_import_usd',
        store=True,
        digits=(16, 4)
    )

    @api.depends('price_unit', 'rate_usd')
    def _compute_price_unit_usd(self):
        for line in self:
            line.price_unit_usd = (line.price_unit or 0.0) * (line.rate_usd or 0.0)

    @api.depends('product_qty', 'price_unit_usd')
    def _compute_import_usd(self):
        for line in self:
            line.import_usd = line.product_qty * line.price_unit_usd