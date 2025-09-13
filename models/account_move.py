# models/account_move.py
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_round
""" from contextlib import contextmanager
from odoo.exceptions import UserError
from odoo.tools import format_amount  """



from datetime import datetime


import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'


    retencion_comprobante_iva = fields.Char(
        string='Nro. Comprobante Retención IVA',
        readonly=True
    )

    peso = fields.Float(
        string='Peso',
        digits=(16, 4),
        store=True,
    )

    retencion_comprobante_islr = fields.Char(
        string='Nro. Comprobante Retención ISLR',
        readonly=True
    )

    rate_usd = fields.Float(string='Tasa USD', digits=(16, 8), compute='_compute_rate_usd', store=True, default=0.00, readonly=False)

    ##############################################################  CAMPOS SUMATORIAL TOTAL LINEAS 4 DECIMALES
    price_subtotal_calcule_total = fields.Float(
        string="Subtotal Calculado Total",
        readonly=True,
        store=True,
        digits=(16, 4),  # 4 decimales
        compute="_compute_price_subtotal_calcule_total"
    )

    @api.depends('line_ids.price_subtotal_calcule')
    def _compute_price_subtotal_calcule_total(self):
        for move in self:
            total = sum(line.price_subtotal_calcule for line in move.line_ids)
            move.price_subtotal_calcule_total = float_round(total, precision_digits=4)
    ##############################################################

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
        string='TOTAL FACTURA CON RETENCIONES (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    amount_total_bs = fields.Float(
        string='TOTAL FACTURA CON RETENCIONES (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    # Campos para total (usd y bs)
    amount_total_invoice_usd = fields.Float(
        string='TOTAL FACTURA (USD)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )


    amount_total_invoice_bs = fields.Float(
        string='TOTAL FACTURA (Bs)',
        compute='_compute_amount_total_usd',
        store=True,
        digits=(16, 4)
    )

    ret_iva_bs = fields.Float(
        string='Retención IVA (Bs)',
        store=True,
        digits=(16, 4)
    )

    ret_iva_usd = fields.Float(
        string='Retención IVA (USD)',
        store=True,
        digits=(16, 4)
    )

    currency_id = fields.Many2one('res.currency', string='Moneda')
    is_usd = fields.Boolean(string="¿Es USD?", compute='_compute_is_usd')

    @api.depends('currency_id')
    def _compute_is_usd(self):
        for record in self:
            record.is_usd = record.currency_id and record.currency_id.name == 'USD'
    


    ####################################################################################
        # Función de depuración para verificar el balance de débitos y créditos
    def debug_balance(self):
        for move in self:
            total_debit = sum(move.line_ids.mapped('debit'))
            total_credit = sum(move.line_ids.mapped('credit'))
            diff = total_debit - total_credit

            print("="*60)
            print(f"DEBUG MOVE: {move.name} (ID {move.id})")
            print(f"Estado: {move.state}")
            print(f"Débito total : {total_debit}")
            print(f"Crédito total: {total_credit}")
            print(f"Diferencia   : {diff}")
            print("-"*60)

            for line in move.line_ids:
                print(f"[{line.id}] Cuenta: {line.account_id.code} "
                      f"Débito: {line.debit} Crédito: {line.credit} "
                      f"Moneda: {line.amount_currency} "
                      f"Partner: {line.partner_id.name or 'N/A'}")

            print("="*60)

    #########################################################################################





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


    @api.depends('invoice_line_ids', 'rate_usd', 'currency_id')
    def _compute_amount_total_usd(self):
        for move in self:
            subtotal_usd = 0.0
            exento_total = 0.0
            gravado_total = 0.0
            otros_impuestos = 0.0
            iva_total = 0.0

            for line in move.invoice_line_ids:
                taxes = line.tax_ids.mapped('name')
                line_total = line.price_subtotal_calcule or 0.0



                # Verifica si la línea es EXENTA
                if not taxes or any("EXENTO" in tax.upper() for tax in taxes):
                    exento_total += line_total

                elif any("GRAVABLE" in tax.upper() for tax in taxes):
                    gravado_total += line_total
                    iva_total += line_total * 0.16  # Asumiendo una tasa del 16% para el IVA, ajustar según sea necesario
                else:
                    otros_impuestos += line_total



            # Suma de IVA (solo para líneas con impuestos que no sean EXENTO)
            #iva_total = move.amount_tax or 0.0

            # Cálculo de valores en USD
            tasa = move.rate_usd or 1.0 # Evita división por cero
            is_currency_ves = move.currency_id.name == 'VES'

            currency = move.currency_id or self.env.company.currency_id


            if is_currency_ves:
                move.exento_usd = exento_total / tasa
                move.big_usd = gravado_total / tasa
                move.iva_usd = iva_total / tasa
                move.amount_total_invoice_usd = (exento_total + gravado_total + iva_total) / tasa
                move.amount_total_usd = (move.amount_total or 0.0) / tasa
            else:
                move.exento_usd = exento_total
                move.big_usd = gravado_total
                move.iva_usd = iva_total
                move.amount_total_invoice_usd = exento_total + gravado_total + iva_total
                move.amount_total_usd = move.amount_total or 0.0

            # Los montos en bolívares se calculan igual, con tasa multiplicada
            move.exento_bs = move.exento_usd * tasa
            move.big_bs = move.big_usd * tasa
            move.iva_bs = move.iva_usd * tasa
            move.amount_total_invoice_bs = move.amount_total_invoice_usd * tasa
            move.amount_total_bs = move.amount_total_usd * tasa

            """ tasa = move.rate_usd or 0.0
            move.amount_total_usd = move.amount_total or 0.0 
            move.amount_total_bs = (move.amount_total or 0.0) * tasa

            move.exento_bs = exento_total * tasa
            move.exento_usd = exento_total

            move.big_bs = gravado_total * tasa
            move.big_usd = gravado_total

            move.iva_bs = iva_total * tasa
            move.iva_usd = iva_total

            move.amount_total_invoice_usd = exento_total + gravado_total + iva_total
            move.amount_total_invoice_bs = (exento_total + gravado_total + iva_total) * tasa """



    activar_retencion = fields.Boolean(
        string="Activar retención IVA",
        help="Marque para habilitar el botón que calcula la retención."
    )
    
    @api.depends('partner_id.x_retencion_iva')
    def _compute_has_retencion_iva(self):
        rate_vals = ('ret75', 'ret100')
        for move in self:
            move.has_retencion_iva = move.partner_id.x_retencion_iva in rate_vals
    

    #Retenciones de IVA Proveedores
    def action_generate_retention_iva(self):
        """
        Botón 'Calcular Retención IVA':
        Si es factura de proveedor: aplica RETIVA_75 o RETIVA_100
        Si es factura de cliente: aplica IVARET_75 o IVARET_100
        Solo se agrega a líneas con impuesto GRAVABLE.
        """
        Tax = self.env['account.tax']

        for move in self:
            ret_type = move.partner_id.x_retencion_iva  # 'ret75', 'ret100', o None
            if not ret_type:
                continue

            # Detectar si es factura de cliente o proveedor
            is_customer_invoice = move.move_type in ['out_invoice', 'out_refund']
            is_vendor_invoice = move.move_type in ['in_invoice', 'in_refund']

            # Determinar nombre del impuesto según el tipo de factura
            if ret_type == 'ret75':
                tax_name = 'IVARET_75' if is_customer_invoice else 'RETIVA_75'
            elif ret_type == 'ret100':
                tax_name = 'IVARET_100' if is_customer_invoice else 'RETIVA_100'
            else:
                continue

            # Buscar el impuesto con el nombre correspondiente
            ret_tax = Tax.search([
                ('name', '=', tax_name),
                ('company_id', '=', move.company_id.id)
            ], limit=1)

            """ if not ret_tax:
                raise UserError(f"No se encontró el impuesto '{tax_name}' en el sistema.") """
            
            if not ret_tax:
                raise UserError(_(
                    f"No se encontró el impuesto '{tax_name}' en la compañía {move.company_id.name}."
                ))

            # Agregar el impuesto a líneas GRAVABLES
            for line in move.invoice_line_ids:
                if any("GRAVABLE" in t.upper() for t in line.tax_ids.mapped('name')):
                    if ret_tax not in line.tax_ids:
                        line.tax_ids = [(4, ret_tax.id)]
                

    

    """ def action_fix_retention_tax_accounts(self):
        
        Revisa las líneas contables con impuestos de retención de IVA aplicados,
        y actualiza su cuenta contable para que coincida con la configurada en el impuesto.
        Solo verifica el impuesto realmente aplicado en cada factura.
        
        for move in self:
            # Obtener los impuestos RETIVA que están aplicados en esta factura
            applied_ret_taxes = move.line_ids.mapped('tax_ids').filtered(
                lambda t: t.name in ['RETIVA_75', 'RETIVA_100']
            )

            for tax in applied_ret_taxes:
                # Obtener la cuenta contable configurada en el impuesto
                tax_account = tax.invoice_repartition_line_ids.filtered(
                    lambda r: r.repartition_type == 'tax' and r.account_id
                ).account_id

                if not tax_account:
                    raise UserError(f"El impuesto {tax.name} no tiene una cuenta configurada.")

                # Buscar líneas contables del impuesto con cuenta incorrecta
                tax_lines = move.line_ids.filtered(
                    lambda l: tax in l.tax_ids and l.account_id != tax_account
                )

                for line in tax_lines:
                    line.account_id = tax_account.id
 """



    accounting_journal_IVA = fields.Many2one(
        'account.journal',
        string="Diario contable",
        required=True,
        domain=[('type', '=', 'general'), ('name', '=', 'RETENCION IVA PROVEEDORES')],
        default=lambda self: self.env['account.journal'].search([
            ('type', '=', 'general'),
            ('name', '=', 'RETENCION IVA PROVEEDORES')
        ], limit=1),
        tracking=True
    )

    accounting_journal_cliente_IVA = fields.Many2one(
        'account.journal',
        string="Diario contable",
        required=True,
        domain=[('type', '=', 'general'), ('name', '=', 'RETENCION IVA CLIENTES')],
        default=lambda self: self.env['account.journal'].search([
            ('type', '=', 'general'),
            ('name', '=', 'RETENCION IVA CLIENTES')
        ], limit=1),
        tracking=True
    )


    # Retenciones de IVA Proveedores
    def finalize_retention_iva(self):
        rate_map = {'ret75': 0.75, 'ret100': 1.0}

        for move in self:
            ret_type = move.partner_id.x_retencion_iva
            rate = rate_map.get(ret_type, 0.0)

            # Buscar en las líneas del asiento los impuestos de retención aplicados
            applied_ret_taxes = move.line_ids.mapped('tax_ids').filtered(
                lambda t: t.name in ['RETIVA_75', 'RETIVA_100', 'IVARET_75', 'IVARET_100']
            )

            if not applied_ret_taxes:
                raise UserError("No hay impuestos de retención de IVA aplicados en las líneas.")

            # Por simplicidad, usamos el primer impuesto encontrado
            ret_tax = applied_ret_taxes[0]

            # Obtener la cuenta contable configurada en el impuesto
            tax_account_lines = ret_tax.invoice_repartition_line_ids.filtered(
                lambda r: r.repartition_type == 'tax' and r.account_id
            )
            if not tax_account_lines:
                raise UserError(f"El impuesto {ret_tax.name} no tiene cuenta contable configurada.")

            account_second_id = tax_account_lines[0].account_id.id

            # Recalcular totales e IVA
            move._compute_amount()

            if move.iva_bs > 0:
                move.ret_iva_bs = move.iva_bs * rate
                move.ret_iva_usd = move.iva_usd * rate
            else:
                move.ret_iva_bs = move.ret_iva_usd = 0.0


            # Detectar si es factura de cliente o proveedor
            is_customer_invoice = move.move_type in ['out_invoice', 'out_refund']
            retention_model = 'iva.retention.sale' if is_customer_invoice else 'iva.retention'
            #journal_id = move.accounting_journal_cliente_IVA.id if is_customer_invoice else move.accounting_journal_IVA.id

            retention = self.env[retention_model].create({

                'company_name': move.company_id.name,
                'company_rif': move.company_id.vat,
                'company_address': move.company_id.partner_id.contact_address or move.company_id.street,

                'partner_name': move.partner_id.name,
                'partner_rif': move.partner_id.vat,
                'partner_address': move.partner_id.contact_address,

                'date': fields.Date.context_today(self),
                'fiscal_period': move.date.strftime('%m/%Y') if move.date else '',
                'transaction_date': move.invoice_date,
                'invoice_number': move.x_nro_factura_proveedor or '',
                'control_number': move.x_nro_control or '',
                'transaction_type': '01-reg' if move.move_type.startswith('out_') else '01-reg',
                'invoice_affected': move.id,
                'accounting_journal': move.accounting_journal_IVA.id, #journal_id
                'rate_usd': move.rate_usd,
                'currency_id': move.currency_id.id,
                'account_second': account_second_id,  # ID de cuenta contable desde impuesto aplicado

                'invoice_amount': (move.big_bs or 0.0) + (move.iva_bs or 0.0),
                'tax_base': move.big_bs or 0.0,
                'vat_amount': move.iva_bs or 0.0,
                'tax_percent': rate * 100,
                'tax_retained': move.ret_iva_bs or 0.0,
                'tax_exempt_amount': move.exento_bs or 0.0,

                'invoice_amount_usd': (move.big_usd or 0.0) + (move.iva_usd or 0.0),
                'tax_base_usd': move.big_usd or 0.0,
                'vat_amount_usd': move.iva_usd or 0.0,
                'tax_retained_usd': move.ret_iva_usd or 0.0,
                'tax_exempt_amount_usd': move.exento_usd or 0.0,
            })

            move.retencion_comprobante_iva = retention.name

            self.activar_retencion = False

            return {
                'type': 'ir.actions.act_window',
                'name': 'Retención IVA',
                'res_model': retention_model,
                'res_id': retention.id,
                'view_mode': 'form',
                'target': 'current',
                'flags': {
                    'form': {
                        'mode': 'readonly',
                        'action_buttons': False
                    }
                }
            }



    @api.onchange('partner_id')
    def _onchange_partner_id_set_retencion(self):
        for move in self:
            move.activar_retencion = bool(move.partner_id.x_retencion_iva)







    # Retenciones de ISLR Proveedores

    activar_retencion_islr = fields.Boolean(
        string="Activar Retención ISLR",
        help="Marque para habilitar el botón que calcula la retención ISLR."
    )

    activar_retencion_islr_dual = fields.Boolean(
        string="Activar Retención ISLR Dual",
        help="Marque para habilitar el botón que calcula la retención ISLR dual desglosara por lineas los montos de las retenciones en el registro."
    )

    ret_islr_bs = fields.Float(string="Retención ISLR (Bs)", digits=(16, 4))
    ret_islr_usd = fields.Float(string="Retención ISLR (USD)", digits=(16, 4))
    tax_base_bs = fields.Float(string="Base Imponible", digits=(16, 4))
    tax_base_usd = fields.Float(string="Base Imponible", digits=(16, 4))

    # Retencion ISLR Proveedores
    def action_generate_retention_islr(self):
        """ Asigna el impuesto de ISLR a las líneas según condiciones por concepto legal """
        for move in self:
            partner = move.partner_id
            if not partner.x_sujeto_ret_islr:
                continue

            for line in move.invoice_line_ids:
                product = line.product_id.product_tmpl_id
                concepto_legal = product.concepto_legal



                if not concepto_legal:
                    continue  # El producto no tiene concepto configurado

                # Buscar todas las condiciones por concepto legal
                conditions = self.env['retention.condition'].search([
                    ('concepto_legal', '=', concepto_legal),
                    ('company_id', '=', move.company_id.id),
                ])

                # Filtrar por tipo de contribuyente y situación fiscal
                condition = conditions.filtered(
                    lambda c: str(c.tipo_contribuyente) == str(partner.x_tipo_contribuyente) and
                              str(c.situacion_fiscal) == str(partner.x_situacion_fiscal)
                )

                if not condition:
                    continue  # No hay condición que coincida completamente
                
                if len(condition) > 1:
                    _logger.warning(f"Varias condiciones coinciden para el concepto {concepto_legal} y Contacto {partner.name}")

                condition = condition[0]  # Tomamos la primera válida


                if not condition:
                    continue  # No hay condición que coincida, no se aplica retención para esta línea

                if not product.sujeto_retencion_islr:
                    continue

                if condition.monto_aplica_por_mayor and line.price_subtotal < 0:  #condition.monto_referencia
                    continue

                tax = condition.impuesto_islr_id
                if not tax:
                    raise UserError(_(f"No hay impuesto ISLR configurado para el concepto {concepto_legal}."))

                if tax not in line.tax_ids:
                    line.tax_ids = [(4, tax.id)]

        self._compute_retencion_islr_amount()



    
    def _compute_retencion_islr_amount(self):
        for move in self:
            total_ret = 0.0
            base_imponible = 0.0
            for line in move.invoice_line_ids:
                for tax in line.tax_ids:
                    if "RETISLR" in tax.name.upper():
                        total_ret += abs(line.price_subtotal * tax.amount / 100.0)
                        base_imponible += abs(line.price_subtotal)

            tasa = move.rate_usd or 1.0

            if move.currency_id.name == 'VES':
                move.tax_base_usd = base_imponible / tasa
                move.ret_islr_usd = total_ret / tasa
            else:  # USD
                move.tax_base_usd = base_imponible
                move.ret_islr_usd = total_ret

            if move.currency_id.name == 'USD':
                move.tax_base_bs = base_imponible * tasa
                move.ret_islr_bs = total_ret * tasa
            else:  # USD
                move.tax_base_bs = base_imponible
                move.ret_islr_bs = total_ret

                """ move.tax_base_bs = base_imponible * tasa
                move.ret_islr_bs = total_ret * tasa """

            """ move.tax_base_usd = base_imponible
            move.tax_base_bs = base_imponible * move.rate_usd if move.rate_usd else base_imponible
            move.ret_islr_usd = total_ret
            move.ret_islr_bs = total_ret * move.rate_usd if move.rate_usd else total_ret """



    accounting_journal_ISLR = fields.Many2one(
        'account.journal',
        string="Diario contable",
        required=True,
        domain=[('type', '=', 'general'), ('name', '=', 'RETENCION ISLR PROVEEDORES')],
        default=lambda self: self.env['account.journal'].search([
            ('type', '=', 'general'),
            ('name', '=', 'RETENCION ISLR PROVEEDORES')
        ], limit=1),
        tracking=True
    )

    accounting_journal_cliente_ISLR = fields.Many2one(
        'account.journal',
        string="Diario contable",
        required=True,
        domain=[('type', '=', 'general'), ('name', '=', 'RETENCION ISLR CLIENTES')],
        default=lambda self: self.env['account.journal'].search([
            ('type', '=', 'general'),
            ('name', '=', 'RETENCION ISLR CLIENTES')
        ], limit=1),
        tracking=True
    )


    """ def _check_balanced(self):
        # ⚠️ Esto fuerza que Odoo acepte cualquier descuadre pequeño
        return True """




    #Retencion ISLR Proveedores
    def action_finalize_retention_islr(self):
            """ Crea el comprobante y las líneas de retención ISLR """
            for move in self:
                partner = move.partner_id

                if not move.ret_islr_bs:
                    raise UserError("No hay retención ISLR calculada para esta factura.")
                
                is_customer_invoice = move.move_type in ['out_invoice', 'out_refund']
                retention_model = 'islr.retention.sale' if is_customer_invoice else 'islr.retention'
                retention_line_model = 'islr.retention.line.sale' if is_customer_invoice else 'islr.retention.line'
                #journal_id = move.accounting_journal_cliente_ISLR.id if is_customer_invoice else move.accounting_journal_ISLR.id

                # Obtener impuesto de tipo ISLR
                applied_ret_taxes = move.line_ids.mapped('tax_ids').filtered(
                    lambda t: 'ISLR' in t.name.upper()
                )

                if not applied_ret_taxes:
                    raise UserError("No hay impuesto de retención ISLR aplicado en esta factura.")

                ret_tax = applied_ret_taxes[0]

                tax_account_lines = ret_tax.invoice_repartition_line_ids.filtered(
                    lambda r: r.repartition_type == 'tax' and r.account_id
                )

                if not tax_account_lines:
                    raise UserError(f"El impuesto {ret_tax.name} no tiene cuenta contable configurada.")

                account_second_id = tax_account_lines[0].account_id.id

                # Crear cabecera
                retention = self.env[retention_model].create({
                    'company_id': move.company_id.id,
                    'company_name': move.company_id.name,
                    'company_rif': move.company_id.vat or '',
                    'company_address': move.company_id.partner_id.contact_address or '',
                    'partner_name': partner.name,
                    'partner_rif': partner.vat or '',
                    'partner_address': partner.contact_address or '',
                    'fiscal_period': move.date.strftime('%Y-%m') if move.date else '',
                    'accounting_journal': move.accounting_journal_ISLR.id, #journal_id
                    'rate_usd': move.rate_usd,
                    'currency_id': move.currency_id.id,
                    'invoice_id': move.id,
                    'nro_control': move.x_nro_control or '',
                    'nro_factura_proveedor': move.x_nro_factura_proveedor or '',
                })

                move.retencion_comprobante_islr = retention.name

                moneda = move.currency_id  # Se toma aquí para usar luego
                conceptos_usados = set()

                for line in move.invoice_line_ids:
                    concepto = line.product_id.product_tmpl_id.concepto_legal
                    if not concepto or concepto in conceptos_usados:
                        continue

                    conceptos_usados.add(concepto)

                    condition = self.env['retention.condition'].search([
                        ('concepto_legal', '=', concepto),
                        ('tipo_contribuyente', '=', partner.x_tipo_contribuyente),
                        ('situacion_fiscal', '=', partner.x_situacion_fiscal),
                        ('company_id', '=', move.company_id.id),
                    ], limit=1)

                    if not condition:
                        continue  # No aplica retención para este concepto

                    # Lógica de selección de campo según moneda y flag
                    if moneda.name == "USD":
                        base_imponible = line.price_subtotal if move.activar_retencion_islr_dual else move.tax_base_usd
                    elif moneda.name == "VES":
                        base_imponible = line.price_subtotal if move.activar_retencion_islr_dual else move.tax_base_bs
                    else:
                        # Valor por defecto en caso de moneda no definida
                        base_imponible = line.price_subtotal if move.activar_retencion_islr_dual else line.tax_base_usd

                    # Crear línea de retención
                    self.env[retention_line_model].create({
                        'retention_id': retention.id,
                        'invoice_id': move.id,
                        'nro_control': move.x_nro_control or '',
                        'nro_factura_proveedor': move.x_nro_factura_proveedor or '',
                        'invoice_date': move.invoice_date,
                        'concepto': condition.actividad or 'N/A',
                        'base_imponible': base_imponible,
                        'porcentaje_retencion': condition.porcentaje_retencion,
                        'sustraendo': condition.sustraendo,
                        'condicion_id': condition.id,
                        'account_second': account_second_id,
                    })

                move.activar_retencion_islr = False

                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Retención ISLR',
                    'res_model': retention_model,
                    'res_id': retention.id,
                    'view_mode': 'form',
                    'target': 'current',
                    'flags': {'form': {'mode': 'readonly', 'action_buttons': False}}
                }
            

    # ...Sumatoria de Cantidades...

    total_quantity = fields.Float(
        string='Cantidad Total',
        compute='_compute_total_quantity',
        store=True,
        digits=(16, 4)
    )

    """ @api.depends('invoice_line_ids.quantity', 'invoice_line_ids.peso')
    def _compute_total_quantity(self):
        for move in self:
            move.total_quantity = sum(line.peso for line in move.invoice_line_ids) """

# ...Sumatoria de Cantidades...