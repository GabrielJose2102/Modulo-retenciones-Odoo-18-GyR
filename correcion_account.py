# models/account_move.py
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    # ---------------------------------------------------------
    # CAMPOS EXISTENTES (no tocamos los tuyos) …
    # ---------------------------------------------------------
    rate_usd = fields.Float(
        string='Tasa USD', digits=(16, 8),
        compute='_compute_rate_usd', store=True, default=0.00
    )

    # EXENTO
    exento_usd = fields.Float(string='EXENTO (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    exento_bs  = fields.Float(string='EXENTO (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # GRAVABLE (base imponible)
    big_usd = fields.Float(string='BIG (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    big_bs  = fields.Float(string='BIG (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # IVA (16 %)
    iva_usd = fields.Float(string='IVA (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    iva_bs  = fields.Float(string='IVA (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # RETENCIONES
    ret100_usd = fields.Float(string='RET. IVA 100 % (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    ret100_bs  = fields.Float(string='RET. IVA 100 % (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    ret75_usd  = fields.Float(string='RET. IVA 75 % (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    ret75_bs   = fields.Float(string='RET. IVA 75 % (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    ret8_usd   = fields.Float(string='RET. IVA 8 % (USD)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))
    ret8_bs    = fields.Float(string='RET. IVA 8 % (Bs)',   compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # OTROS IMPUESTOS
    otros_imp_usd = fields.Float(string='OTROS IMPUESTOS (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    otros_imp_bs  = fields.Float(string='OTROS IMPUESTOS (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # TOTALES CONVERTIDOS
    amount_total_usd = fields.Float(string='TOTAL (USD)', compute='_compute_tax_buckets', store=True, digits=(16, 2))
    amount_total_bs  = fields.Float(string='TOTAL (Bs)',  compute='_compute_tax_buckets', store=True, digits=(16, 2))

    # ------------------------------------------------------------------
    # 1) TASA USD (tu función original, sin cambios relevantes)
    # ------------------------------------------------------------------
    @api.depends('currency_id', 'invoice_date')
    def _compute_rate_usd(self):
        company_currency = self.env.user.company_id.currency_id
        for move in self:
            rate = 1.0
            if move.currency_id != company_currency and move.invoice_date:
                rate_record = self.env['res.currency.rate'].search([
                    ('currency_id', '=', move.currency_id.id),
                    ('name', '<=', move.invoice_date)
                ], order='name desc', limit=1)
                rate = rate_record.company_rate if rate_record else 1.0
            move.rate_usd = rate

    # ------------------------------------------------------------------
    # 2) CÁLCULO DE “BOLSILLOS” DE IMPUESTOS Y BASES
    # ------------------------------------------------------------------
    @api.depends('invoice_line_ids', 'rate_usd', 'currency_id')
    def _compute_tax_buckets(self):
        tag_map = {
            'EXENTO':       'exento',
            'GRAVABLE':     'gravable',
            'RETIVAG161':   'ret100',
            'RETIVAG167':   'ret75',
            'RETIVAR100':   'ret8',
        }

        for move in self:
            # Inicializa acumuladores
            buckets_base = {k: 0.0 for k in ['exento', 'gravable']}
            buckets_tax  = {k: 0.0 for k in ['iva', 'ret100', 'ret75', 'ret8', 'otros']}

            for line in move.invoice_line_ids:
                base = line.price_subtotal or 0.0

                # Clasificamos la BASE: exento vs gravable
                is_exento = any(tag.name.upper() == 'EXENTO' for tax in line.tax_ids for tag in tax.tag_ids)
                if is_exento:
                    buckets_base['exento'] += base
                else:
                    buckets_base['gravable'] += base

                # Para cada impuesto en la línea calculamos el importe real
                for tax in line.tax_ids:
                    importe = tax._compute_amount(
                        line.price_unit, line.price_unit, base,
                        line.quantity, line.product_id, line.partner_id
                    )['amount']

                    # Identificamos la etiqueta
                    tag_key = 'otros'
                    for tag in tax.tag_ids:
                        key = tag_map.get(tag.name.upper())
                        if key:
                            tag_key = key
                            break

                    # IVA (positivo) va a 'iva'; retenciones (importe negativo)
                    if tag_key == 'gravable':
                        # este tag se usa solo para base, no para impuesto
                        continue
                    if tag_key.startswith('ret') and importe > 0:
                        # si el impuesto está definido positivo pero su tag es retención
                        importe = -importe
                    buckets_tax[tag_key] += importe

                    # IVA verdadero solo para impuestos positivos y tag GRAVABLE
                    if tag_key == 'otros' and tax.amount > 0 and not is_exento:
                        buckets_tax['iva'] += importe

            # Conversión Bs / USD
            tasa = move.rate_usd or 1.0

            move.exento_usd = buckets_base['exento']
            move.exento_bs  = buckets_base['exento'] * tasa

            move.big_usd = buckets_base['gravable']
            move.big_bs  = buckets_base['gravable'] * tasa

            move.iva_usd = abs(buckets_tax['iva'])
            move.iva_bs  = abs(buckets_tax['iva']) * tasa

            move.ret100_usd = abs(buckets_tax['ret100'])
            move.ret100_bs  = abs(buckets_tax['ret100']) * tasa

            move.ret75_usd  = abs(buckets_tax['ret75'])
            move.ret75_bs   = abs(buckets_tax['ret75']) * tasa

            move.ret8_usd   = abs(buckets_tax['ret8'])
            move.ret8_bs    = abs(buckets_tax['ret8']) * tasa

            move.otros_imp_usd = buckets_tax['otros']
            move.otros_imp_bs  = buckets_tax['otros'] * tasa

            # Totales globales (Odoo ya incluye retenciones en amount_total)
            move.amount_total_usd = move.amount_total or 0.0
            move.amount_total_bs  = (move.amount_total or 0.0) * tasa
