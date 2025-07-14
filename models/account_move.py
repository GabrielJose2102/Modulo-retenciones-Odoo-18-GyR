# models/account_move.py
from odoo import models, fields, api
from datetime import datetime

import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    rate_usd = fields.Float(string='Tasa USD', digits=(16, 8), compute='_compute_rate_usd', store=True, default=0.00, readonly=False)

    # Campos para Iva (usd y bs)
    iva_usd = fields.Float(
        string='IVA (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    iva_bs = fields.Float(
        string='IVA (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    # Campos para exento (usd y bs)
    exento_usd = fields.Float(
        string='EXENTO (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    exento_bs = fields.Float(
        string='EXENTO (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    # Campos para gravado (usd y bs)
    big_usd = fields.Float(
        string='BIG (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    big_bs = fields.Float(
        string='BIG (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    # Campos para total (usd y bs)
    amount_total_usd = fields.Float(
        string='TOTAL (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    amount_total_bs = fields.Float(
        string='TOTAL (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    


    @api.depends('currency_id', 'invoice_date')
    def _compute_rate_usd(self):
        company = self.env.user.company_id
        company_currency = company.currency_id

        for move in self:
            rate = 0.0
            if move.currency_id and move.invoice_date:
                # Si la factura está en la moneda principal
                if move.currency_id.id == company_currency.id:
                    # Buscar otra moneda distinta a la principal
                    other_currency = self.env['res.currency'].search([
                        ('id', '!=', company_currency.id)
                    ], limit=1)

                    if other_currency:
                        rate_record = self.env['res.currency.rate'].search([
                            ('currency_id', '=', other_currency.id),
                            ('name', '<=', move.invoice_date)
                        ], order='name desc', limit=1)

                        rate = rate_record.company_rate if rate_record else 0.0
                        _logger.info(f"Factura en moneda principal ({company_currency.name}), usando tasa de {other_currency.name}: {rate}")
                    else:
                        _logger.warning("No se encontró una moneda secundaria.")
                else:
                    # Si la factura está en una moneda distinta a la principal, usamos su propia tasa
                    rate_record = self.env['res.currency.rate'].search([
                        ('currency_id', '=', move.currency_id.id),
                        ('name', '<=', move.invoice_date)
                    ], order='name desc', limit=1)

                    rate = rate_record.company_rate if rate_record else 0.0
                    _logger.info(f"Factura en moneda secundaria ({move.currency_id.name}), tasa usada: {rate}")

            move.rate_usd = rate


    """ @api.depends('amount_total', 'rate_usd')
    def _compute_amount_total_usd(self):
        for move in self:
            move.amount_total_usd = (move.amount_untaxed or 0.0) * (move.rate_usd or 0.0) """


    @api.depends('invoice_line_ids', 'rate_usd', 'currency_id')
    def _compute_amount_total_usd(self):
        for move in self:
            subtotal_usd = 0.0
            exento_total = 0.0
            iva_total = 0.0
            gravado_total = 0.0

            for line in move.invoice_line_ids:
                taxes = line.tax_ids.mapped('name')
                line_total = line.price_subtotal or 0.0

                # Verifica si la línea es EXENTA
                if any("EXENTO" in tax.upper() for tax in taxes):
                    exento_total += line_total
                else:
                    gravado_total += line_total

            # Suma de IVA (solo para líneas con impuestos que no sean EXENTO)
            iva_total = move.amount_tax or 0.0

            # Cálculo de valores en USD
            tasa = move.rate_usd or 0.0
            move.amount_total_usd = move.amount_total or 0.0 
            move.amount_total_bs = (move.amount_total or 0.0) * tasa

            move.exento_bs = exento_total * tasa
            move.exento_usd = exento_total

            move.big_bs = gravado_total * tasa
            move.big_usd = gravado_total

            move.iva_bs = iva_total * tasa
            move.iva_usd = iva_total
            

    """ @api.depends('currency_id', 'date')
    def _compute_rate_usd(self):
        for move in self:
            rate = 0.0
            if move.currency_id and move.date:
                rate_record = self.env['res.currency.rate'].search([
                    ('currency_id', '=', move.currency_id.id),
                    ('name', '<=', move.date)
                ], order='name desc', limit=1)

                rate = rate_record.company_rate if rate_record else 0.0

            move.rate_usd = rate """