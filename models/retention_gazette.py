from odoo import models, fields

class RetentionGaceta(models.Model):
    _name = 'retention.gaceta'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Información general de la Gaceta para Retención ISLR'

    company_id = fields.Many2one(
        'res.company',
        string="Compañía",
        required=True,
        index=True,
        default=lambda self: self.env.company
    )

    name = fields.Char(string="Referencia / Nombre", required=True)
    anio = fields.Integer(string="Año", required=True)
    decreto = fields.Char(string="Decreto o Gaceta", required=True)
    unidad_tributaria = fields.Float(string="Unidad Tributaria")
    factor = fields.Float(string="Factor aplicado")
    
    sustraendo_1 = fields.Float(string="Sustraendo 1%")
    sustraendo_3 = fields.Float(string="Sustraendo 3%")
    importe_referencia = fields.Float(string="Importe de referencia")

    condition_ids = fields.One2many(
        'retention.condition',
        'gaceta_id',
        string="Condiciones asociadas"
    )