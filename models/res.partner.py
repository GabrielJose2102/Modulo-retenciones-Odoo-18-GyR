from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Example field to demonstrate inheritance
    IVA_ret_75 = fields.Boolean(string='Retención IVA (75%)')
    IVA_ret_100 = fields.Boolean(string='Retención IVA (100%)')