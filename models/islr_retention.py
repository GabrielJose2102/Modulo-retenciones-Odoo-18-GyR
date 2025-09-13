from odoo import models, fields, api
from datetime import date
from odoo.exceptions import UserError

class IslrRetention(models.Model):
    _name = "islr.retention"
    _description = "Comprobante de Retención ISLR"

    name = fields.Char(string="Nro. comprobante", readonly=True, tracking=True)
    date = fields.Date(string="Fecha de creación", default=fields.Date.context_today, tracking=True)
    fiscal_period = fields.Char(string="Periodo fiscal", tracking=True)
    
    # Empresa que retiene
    company_name = fields.Char(string="Nombre empresa que retiene", tracking=True)
    company_rif = fields.Char(string="RIF empresa que retiene", tracking=True)
    company_address = fields.Text(string="Dirección empresa que retiene", tracking=True)

    # Empresa retenida
    partner_name = fields.Char(string="Nombre empresa retenida", tracking=True)
    partner_rif = fields.Char(string="RIF empresa retenida", tracking=True)
    partner_address = fields.Text(string="Dirección empresa retenida", tracking=True)

    # Relación con las líneas
    invoice_id = fields.Many2one("account.move", string="Factura relacionada", tracking=True)

    line_ids = fields.One2many(
        "islr.retention.line", "retention_id", string="Líneas de retención", tracking=True
    )

    company_id = fields.Many2one(
        'res.company',
        string="Compañía",
        default=lambda self: self.env.company,
        required=True, 
        tracking=True
    )


    accounting_journal = fields.Many2one(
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

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('confirmed', 'Confirmado'),
        ('cancel', 'Cancelado'),
    ], default='draft', string="Estado", tracking=True, readonly=False)

    seq_int = fields.Integer(string="Correlativo interno", tracking=True)

    move_id = fields.Many2one(
        'account.move',
        string="Asiento contable",
        readonly=True,
        copy=False,
        tracking=True,
    )

    @api.model
    def create(self, vals):
        today = date.today()
        year_month = f"{today.year:04d}{today.month:02d}"
        last = self.search([], order="seq_int desc", limit=1)
        next_seq = (last.seq_int or 0) + 1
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
            'studio_customization.comprobante_de_reten_657b4dd9-001d-489d-a810-64c16c3ff7e1'
        ).report_action(self)



    def action_confirm_retention(self):
        for rec in self:
            if rec.state == 'confirmed':
                raise UserError("Esta retención ya está confirmada.")
            if not rec.accounting_journal:
                raise UserError("Debe seleccionar un diario contable.")

            if any(not line.account_second for line in rec.line_ids):
                raise UserError("Todas las líneas de retención deben tener una cuenta contable secundaria configurada.")

            total_retained = sum(rec.line_ids.mapped('monto_retenido'))
            if total_retained == 0:
                raise UserError("El monto total retenido no puede ser cero.")

            default_account = rec.accounting_journal.default_account_id
            if not default_account:
                raise UserError("El diario seleccionado no tiene una cuenta contable predeterminada configurada.")

            move_lines = []

            # Línea de débito
            move_lines.append((0, 0, {
                'name': f"Retención ISLR - {rec.name}",
                'account_id': default_account.id,
                'debit': total_retained,
                'credit': 0.0,
                'currency_id': rec.currency_id.id,
            }))

            # Líneas de crédito por cada línea de retención
            for line in rec.line_ids:
                move_lines.append((0, 0, {
                    'name': f"Contrapartida Retención ISLR - {rec.name}",
                    'account_id': line.account_second.id,
                    'debit': 0.0,
                    'credit': line.monto_retenido,
                    'currency_id': rec.currency_id.id,
                }))

            move_vals = {
                'ref': rec.name,
                'date': rec.date,
                'journal_id': rec.accounting_journal.id,
                'currency_id': rec.currency_id.id,
                'line_ids': move_lines,
            }

            move = self.env['account.move'].create(move_vals)
            move.action_post()

            # 🔗 Guardar asiento contable
            rec.move_id = move.id
            rec.state = 'confirmed'



    def action_cancel_retention(self):
        """
        Cancela la retención ISLR:
        - Busca automáticamente move_id si no existe (para registros antiguos)
        - Verifica conciliaciones
        - Reversa y elimina el asiento contable
        - Vuelve el estado a borrador
        """
        for rec in self:
            if rec.state != 'confirmed':
                raise UserError("Solo puede cancelar retenciones confirmadas.")

            # Si move_id está vacío, buscar por ref
            if not rec.move_id:
                move = self.env['account.move'].search([('ref', '=', rec.name)], limit=1)
                if move:
                    rec.move_id = move.id

            if not rec.move_id:
                raise UserError(f"No se encontró el asiento contable asociado a la retención {rec.name}.")

            # Validar si el asiento está conciliado
            if any(line.matched_debit_ids or line.matched_credit_ids for line in rec.move_id.line_ids):
                raise UserError(f"No se puede cancelar la retención {rec.name} porque el asiento está conciliado.")

            # Revertir asiento y eliminar
            rec.move_id.button_draft()
            rec.move_id.button_cancel()
            rec.move_id.unlink()

            # Limpiar vínculo y estado
            rec.move_id = False
            rec.state = 'cancel'
