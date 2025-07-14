# account_payment
from odoo import models, fields, api
from datetime import datetime

import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.payment'

    rate_usd = fields.Float(
        string='Tasa USD', 
        digits=(16, 8), 
        compute='_compute_rate_usd', 
        store=True, 
        default=0.00,
        readonly=False
    )

    description = fields.Text(string='Descripcio')

    #campo precio unitario en moneda referencia
    amount_pay_ref = fields.Float(
        string='Precio USD',
        compute='_compute_amount_pay_ref',
        store=True,
        digits=(16, 4)
    )

    @api.depends('currency_id', 'date')
    def _compute_rate_usd(self):
        company = self.env.user.company_id
        company_currency = company.currency_id

        for move in self:
            rate = 0.0
            if move.currency_id and move.date:
                # Si la factura está en la moneda principal
                if move.currency_id.id == company_currency.id:
                    # Buscar otra moneda distinta a la principal
                    other_currency = self.env['res.currency'].search([
                        ('id', '!=', company_currency.id)
                    ], limit=1)

                    if other_currency:
                        rate_record = self.env['res.currency.rate'].search([
                            ('currency_id', '=', other_currency.id),
                            ('name', '<=', move.date)
                        ], order='name desc', limit=1)

                        rate = rate_record.company_rate if rate_record else 0.0
                        _logger.info(f"Factura en moneda principal ({company_currency.name}), usando tasa de {other_currency.name}: {rate}")
                    else:
                        _logger.warning("No se encontró una moneda secundaria.")
                else:
                    # Si la factura está en una moneda distinta a la principal, usamos su propia tasa
                    rate_record = self.env['res.currency.rate'].search([
                        ('currency_id', '=', move.currency_id.id),
                        ('name', '<=', move.date)
                    ], order='name desc', limit=1)

                    rate = rate_record.company_rate if rate_record else 0.0
                    _logger.info(f"Factura en moneda secundaria ({move.currency_id.name}), tasa usada: {rate}")

            move.rate_usd = rate


    #funcion multiplica precio unitario por tasa actual
    @api.depends('amount', 'rate_usd')
    def _compute_amount_pay_ref(self):
        for record in self:
            amount = record.amount or 0.0
            rate = record.rate_usd or 0.0
            if amount != 0.0 and rate != 0.0:
                record.amount_pay_ref = amount / rate
            else:
                record.amount_pay_ref = 0.0