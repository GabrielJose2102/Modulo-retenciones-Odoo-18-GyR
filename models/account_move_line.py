from odoo import models, fields, api

# models/account_move_line.py


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    #campo tasa actual de la moneda
    rate_usd = fields.Float(
        string='Tasa Actual',
        related='move_id.rate_usd',
        store=True,
        digits=(16, 8), 
        readonly=False
    )

    price_subtotal_calcule = fields.Float(
        digits=(16, 4),  # Forzar 4 decimales
        readonly=True,
        store=True
    )

    #campo precio unitario en moneda referencia
    price_unit_usd = fields.Float(
        string='Precio Referencia',
        compute='_compute_price_unit_usd',
        store=True,
        digits=(16, 4), 
        readonly=True
    )

    #campo importe en moneda referencia
    import_usd = fields.Float(
        string='Importe Referencia',
        compute='_compute_import_usd',
        store=True,
        digits=(16, 4), 
        readonly=True
    )

    price_subtotal_calcule = fields.Float(
        string="Subtotal",
        digits=(16, 4),  # 4 decimales
        compute="_compute_price_subtotal_calcule",
        store=True,
        readonly=True
    )

    peso = fields.Float(
        string='Peso',
        digits=(16, 4),
        store=True,
    )

    @api.depends('quantity', 'price_unit')
    def _compute_price_subtotal_calcule(self):
        for line in self:
            qty = line.quantity or 0.0
            price = line.price_unit or 0.0
            subtotal = qty * price
            # Redondeamos a 4 decimales
            line.price_subtotal_calcule = round(subtotal, 4)


    """ @api.depends('quantity', 'price_unit', 'tax_ids', 'discount')
    def _compute_price_subtotal(self):
        for line in self:
            subtotal = line.quantity * line.price_unit
            if line.tax_ids:
                taxes_res = line.tax_ids.compute_all(
                    line.price_unit,
                    currency=line.currency_id,
                    quantity=line.quantity,
                    product=line.product_id,
                    partner=line.partner_id
                )
                subtotal = taxes_res['total_excluded']

            # Forzamos 4 decimales sin usar la precisión de la moneda
            line.price_subtotal = round(subtotal, 4) """


    # Cálculo automático para establecer ambos campos al cargar
    @api.depends('price_unit', 'price_unit_usd', 'rate_usd', 'move_id.currency_id')
    def _compute_price_unit_usd(self):
        for line in self:
            tasa = round(line.rate_usd or 1.0, 4)
            moneda = line.move_id.currency_id

            if moneda and moneda.name == "USD":
                line.price_unit_usd = (line.price_unit or 0.0) * tasa
            elif moneda and moneda.name == "VES":
                line.price_unit_usd = (line.price_unit or 0.0) / tasa
            else:
                line.price_unit_usd = 0.0


    # Reacción cuando cambia manualmente el campo price_unit_usd
    @api.onchange('price_unit_usd')
    def _onchange_price_unit_usd(self):
        for line in self:
            tasa = round(line.rate_usd or 1.0, 4)
            moneda = line.move_id.currency_id
            if moneda and moneda.name == "VES":
                line.price_unit_usd = (line.price_unit or 0.0) / tasa


    # Reacción cuando cambia manualmente el campo price_unit
    @api.onchange('price_unit')
    def _onchange_price_unit(self):
        for line in self:
            tasa = round(line.rate_usd or 1.0, 4)
            moneda = line.move_id.currency_id
            if moneda and moneda.name == "USD":
                line.price_unit_usd = (line.price_unit or 0.0) * tasa



    #funcion multiplica importe por tasa actual
    @api.depends('price_subtotal_calcule')
    def _compute_import(self):
        for line in self:
            tasa = round(line.rate_usd or 1.0, 4)
            moneda = line.move_id.currency_id
            if moneda and moneda.name == "VES":
                line.import_usd = line.price_subtotal_calcule / tasa

    #funcion multiplica importe por tasa actual
    @api.depends('price_subtotal_calcule')
    def _compute_import_usd(self):
        for line in self:
            tasa = round(line.rate_usd or 1.0, 4)
            moneda = line.move_id.currency_id
            if moneda and moneda.name == "USD":
                line.import_usd = line.price_subtotal_calcule * tasa
            else:
                line.import_usd = line.price_subtotal_calcule / tasa