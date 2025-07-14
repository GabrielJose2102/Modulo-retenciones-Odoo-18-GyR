from odoo import models, fields, api

# models/account_move_line.py


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    #campo tasa actual de la moneda
    rate_usd = fields.Float(
        string='Tasa Actual',
        related='move_id.rate_usd',
        store=True,
        digits=(16, 8)
    )

    #campo precio unitario en moneda referencia
    price_unit_usd = fields.Float(
        string='Precio Bs',
        compute='_compute_price_unit_usd',
        store=True,
        digits=(16, 4)
    )

    #campo importe en moneda referencia
    import_usd = fields.Float(
        string='Importe Bs',
        compute='_compute_import_usd',
        store=True,
        digits=(16, 4)
    )


    #funcion multiplica precio unitario por tasa actual
    @api.depends('price_unit', 'rate_usd')
    def _compute_price_unit_usd(self):
        for line in self:
            line.price_unit_usd = (line.price_unit or 0.0) * (line.rate_usd or 0.0)

    #funcion multiplica importe por tasa actual
    @api.depends('quantity', 'price_unit_usd')
    def _compute_import_usd(self):
        for line in self:
            line.import_usd = line.quantity * line.price_unit_usd