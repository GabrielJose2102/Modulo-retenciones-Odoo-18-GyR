# models/iva_retention.py
from odoo import models, fields, api
from datetime import date
from odoo.exceptions import UserError


class IvaRetention(models.Model):
    _name = "iva.retention"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Comprobante de Retención de IVA"

    # --- Datos de la empresa que retiene ---
    company_name = fields.Char(string="Nombre empresa que retiene", tracking=True)
    company_rif = fields.Char(string="RIF empresa que retiene", tracking=True)
    company_address = fields.Text(string="Dirección empresa que retiene", tracking=True)

    # --- Datos de la empresa retenida ---
    partner_name = fields.Char(string="Nombre empresa retenida", tracking=True)
    partner_rif = fields.Char(string="RIF empresa retenida", tracking=True)
    partner_address = fields.Text(string="Dirección empresa retenida", tracking=True)

    # --- Encabezado del comprobante ---
    name = fields.Char(string="Nro. comprobante", tracking=True)       
    date = fields.Date(string="Fecha de creación", tracking=True)
    fiscal_period = fields.Char(string="Periodo fiscal", tracking=True)
    accounting_journal = fields.Many2one(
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

    account_second = fields.Many2one(
        'account.account',
        string='Cuenta Contable',
        store=True,
        readonly=False,
    )

    rate_usd = fields.Float(
        string="Tasa de cambio (USD)", 
        digits=(16, 8), 
        tracking=True, 
        help="Tasa de cambio del día para el cálculo en USD"
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id.id,
        required=True
    )

    # --- Detalles de la operación ---
    transaction_date = fields.Date(string="Fecha de la operación", tracking=True)
    invoice_number = fields.Char(string="Número de factura", tracking=True)
    control_number = fields.Char(string="Nro. control factura", tracking=True)
    debit_note_number = fields.Char(string="Nro. nota de débito", tracking=True)
    credit_note_number = fields.Char(string="Nro. nota de crédito", tracking=True)
    transaction_type = fields.Char(string="Tipo de transacción", tracking=True, default="01-reg")

    invoice_affected = fields.Many2one(
        'account.move',
        string="Factura relacionada",
        ondelete="cascade", tracking=True
    )


    state = fields.Selection([
        ('draft', 'Borrador'),
        ('confirmed', 'Confirmado'),
        ('cancel', 'Cancelado'),
    ], default='draft', string="Estado", tracking=True, readonly=False)


    # --- Información adicional ---
    #affected_invoice = fields.Char(string="Factura afectada", tracking=True)

    # --- Montos BS---
    invoice_amount = fields.Float(string="Monto de la factura", digits=(16, 4), tracking=True)
    tax_exempt_amount = fields.Float(string="Compra sin derecho a crédito fiscal", digits=(16, 4), tracking=True)
    tax_base = fields.Float(string="Base imponible", digits=(16, 4), tracking=True)
    vat_amount = fields.Float(string="IVA", digits=(16, 4))
    tax_percent = fields.Float(string="Porcentaje de retención", digits=(16, 4), tracking=True)
    tax_retained = fields.Float(string="Monto retenido", digits=(16, 4), tracking=True)

    # --- Montos USD---
    invoice_amount_usd = fields.Float(string="Monto de la factura", digits=(16, 4), tracking=True)
    tax_exempt_amount_usd = fields.Float(string="Compra sin derecho a crédito fiscal", digits=(16, 4), tracking=True)
    tax_base_usd = fields.Float(string="Base imponible", digits=(16, 4), tracking=True)
    vat_amount_usd = fields.Float(string="IVA", digits=(16, 4))
    tax_retained_usd = fields.Float(string="Monto retenido", digits=(16, 4), tracking=True)
    
    # models/iva_retention.py
    company_id = fields.Many2one(
        'res.company',
        string="Compañía",
        default=lambda self: self.env.company,
        required=True, 
        tracking=True
    )


    move_id = fields.Many2one(
        'account.move',
        string="Asiento contable",
        readonly=True,
        copy=False,
        tracking=True,
    )

    


    # … (todos tus campos previos) …
    seq_int = fields.Integer(string="Correlativo interno", readonly=True, tracking=True)

    @api.model
    def create(self, vals):
        # 1) Fecha para el prefijo
        today = date.today()
        year_month = f"{today.year:04d}{today.month:02d}"   # AAAAMM

        # 2) Obtener el último seq_int (global)
        last = self.search([], order="seq_int desc", limit=1)
        next_seq = (last.seq_int or 0) + 1

        # 3) Rellenar campos
        vals.setdefault("seq_int", next_seq)
        vals.setdefault("name", f"{year_month}{next_seq:08d}")
        vals.setdefault("date", fields.Date.to_string(today))

        return super().create(vals)


    def action_print_receipt(self):
        """
        Imprime el comprobante de retención de IVA.
        """
        self.ensure_one()
        return self.env.ref(
            'studio_customization.comprobante_de_reten_27635a24-3902-4671-a163-5bea2f44f360'
        ).report_action(self)



    def action_confirm_retention(self):
        for rec in self:
            if rec.state == 'confirmed':
                raise UserError("Esta retención ya está confirmada.")
            if not rec.accounting_journal:
                raise UserError("Debe seleccionar un diario contable.")

            if not rec.tax_retained:
                raise UserError("El monto retenido no puede ser cero.")

            # Se usa el campo correcto
            default_account = rec.accounting_journal.default_account_id
            account_second = rec.account_second

            if not default_account:
                raise UserError("El diario seleccionado no tiene una cuenta contable predeterminada configurada.")

            move_vals = {
                'ref': rec.name,
                'date': rec.date,
                'journal_id': rec.accounting_journal.id,
                'line_ids': [
                    (0, 0, {
                        'name': f"Retención IVA - {rec.name}",
                        'account_id': default_account.id,
                        'debit': rec.tax_retained_usd,
                        'credit': 0.0,
                        'partner_id': rec.invoice_affected.partner_id.id if rec.invoice_affected else False,
                    }),
                    (0, 0, {
                        'name': f"Contrapartida Retención IVA - {rec.name}",
                        'account_id': account_second.id,
                        'debit': 0.0,
                        'credit': rec.tax_retained_usd,
                        'partner_id': rec.invoice_affected.partner_id.id if rec.invoice_affected else False,
                    }),
                ]
            }

            move = self.env['account.move'].create(move_vals)
            move.action_post()

            #rec.invoice_affected = move.id
            rec.state = 'confirmed'



    def action_cancel_retention(self):
        """
        Cancela la retención de IVA:
        - Valida que la retención esté confirmada
        - Verifica que el asiento contable exista y no esté conciliado
        - Revierte el asiento y lo elimina
        - Devuelve el estado de la retención a borrador
        """
        for rec in self:
            if rec.state != 'confirmed':
                raise UserError("Solo puede cancelar retenciones confirmadas.")

            # 🔹 Si move_id está vacío, intentar asignarlo automáticamente
            if not rec.move_id:
                move = self.env['account.move'].search([('ref', '=', rec.name)], limit=1)
                if move:
                    rec.move_id = move.id

            if not rec.move_id:
                raise UserError(f"No se encontró el asiento contable asociado a la retención {rec.name}.")

            # 🔹 Validar si el asiento está conciliado
            if any(line.matched_debit_ids or line.matched_credit_ids for line in rec.move_id.line_ids):
                raise UserError(f"No se puede cancelar la retención {rec.name} porque el asiento está conciliado.")

            # 🔹 Revertir asiento y eliminar
            rec.move_id.button_draft()   # Pasar a borrador
            rec.move_id.button_cancel()  # Cancelar el asiento
            rec.move_id.unlink()         # Eliminar el asiento

            # 🔹 Resetear estado y limpiar vínculo
            rec.move_id = False
            rec.state = 'cancel'