from odoo import models, fields

class ResPartner(models.Model):
    _inherit = "res.partner"

    # Campo selección: tipo de retención de IVA
    iva_retencion = fields.Selection(
        selection=[
            ('none', 'Sin Retención IVA'),
            ('75', 'Retención IVA 75%'),
            ('100', 'Retención IVA 100%'),
        ],
        string="Tipo de Retención IVA",
        default='none',
        help="Seleccione la retención que aplica este contacto.",
    )
