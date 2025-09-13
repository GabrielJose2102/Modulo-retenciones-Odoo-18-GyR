# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    sujeto_retencion_islr = fields.Boolean(string="¿Sujeto a Retención ISLR?", default=False)
    concepto_legal = fields.Selection([
        ('01', 'Sueldos y Salarios'),
        ('02', 'Honorarios Profesionales'),
        ('03', 'Comisiones distintas a Remuneraciones Sueldos y Salarios'),
        ('04', 'Pagos a Empresas Contratistas o Subcontratistas por la ejecución de obras o de la prestación de servicios en base a valuaciones y ordenes de pago'),
        ('05', 'Pagos de los Administradores de bienes inmuebles a los Arrendadores de los bienes inmuebles situados en el país'),
        ('06', 'Cánones de Arrendamiento de Bienes Muebles situados en el pais'),
        ('07', 'Pagos por Gastos de Transporte conformados por Fletes'),
        ('08', 'Fletes Pagados a Personas Naturales o Juridicas Domiciliadas en el Pais'),
        ('09', 'Pagos por Servicios de Publicidad y Propaganda y la Cesion de la Venta de Espacios para tales fines'),
    ], required=True, string="Concepto o literal legal")