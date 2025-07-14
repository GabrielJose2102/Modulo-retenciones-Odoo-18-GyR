from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    rate_usd = fields.Float(string='Tasa USD', digits=(16, 8), compute='_compute_rate_usd', store=True, default=0.00, readonly=False)

    exento_usd = fields.Float(string='EXENTO (USD)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    exento_bs = fields.Float(string='EXENTO (Bs)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    big_usd = fields.Float(string='BIG (USD)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    big_bs = fields.Float(string='BIG (Bs)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    iva_usd = fields.Float(string='IVA (USD)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    iva_bs = fields.Float(string='IVA (Bs)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    amount_total_usd = fields.Float(string='TOTAL (USD)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))
    amount_total_bs = fields.Float(string='TOTAL (Bs)', compute='_compute_amount_total_usd', store=True, digits=(16, 4))

    @api.depends('currency_id', 'date_order')
    def _compute_rate_usd(self):
        company = self.env.user.company_id
        company_currency = company.currency_id
        for order in self:
            rate = 0.0
            if order.currency_id and order.date_order:
                if order.currency_id.id == company_currency.id:
                    other_currency = self.env['res.currency'].search([('id', '!=', company_currency.id)], limit=1)
                    if other_currency:
                        rate_record = self.env['res.currency.rate'].search([
                            ('currency_id', '=', other_currency.id),
                            ('name', '<=', order.date_order)
                        ], order='name desc', limit=1)
                        rate = rate_record.company_rate if rate_record else 0.0
                else:
                    rate_record = self.env['res.currency.rate'].search([
                        ('currency_id', '=', order.currency_id.id),
                        ('name', '<=', order.date_order)
                    ], order='name desc', limit=1)
                    rate = rate_record.company_rate if rate_record else 0.0
            order.rate_usd = rate

    @api.depends('order_line', 'rate_usd', 'currency_id')
    def _compute_amount_total_usd(self):
        for order in self:
            subtotal_usd = 0.0
            exento_total = 0.0
            iva_total = 0.0
            gravado_total = 0.0
            for line in order.order_line:
                taxes = line.tax_id.mapped('name')
                line_total = line.price_subtotal or 0.0
                if any("EXENTO" in tax.upper() for tax in taxes):
                    exento_total += line_total
                else:
                    gravado_total += line_total
            iva_total = order.amount_tax or 0.0
            tasa = order.rate_usd or 0.0
            order.exento_bs = exento_total * tasa
            order.exento_usd = exento_total
            order.big_bs = gravado_total * tasa
            order.big_usd = gravado_total
            order.iva_bs = iva_total * tasa
            order.iva_usd = iva_total
            order.amount_total_usd = exento_total + gravado_total + iva_total
            order.amount_total_bs = (exento_total + gravado_total + iva_total) * tasa