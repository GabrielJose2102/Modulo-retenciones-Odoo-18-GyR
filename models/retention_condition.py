from odoo import models, fields

class RetentionCondition(models.Model):
    _name = 'retention.condition'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Condiciones para aplicar retención ISLR'


    company_id = fields.Many2one(
        'res.company',
        string="Compañía",
        required=True,
        index=True,
        default=lambda self: self.env.company
    )

    gaceta_id = fields.Many2one(
        'retention.gaceta',
        string="Gaceta",
        required=True,
        ondelete="cascade"
    )

    name = fields.Char(required=True, string="Código de la condición")
    descripcion = fields.Char(string="Descripción")

    tipo_contribuyente = fields.Selection([
        ('01', 'Persona Natural'),
        ('02', 'Persona Jurídica'),
    ], required=True, string="Tipo de Contribuyente")

    situacion_fiscal = fields.Selection([
        ('01', 'Residente'),
        ('02', 'Domiciliado'),
        ('03', 'No Residente'),
        ('04', 'No Domiciliado'),
    ], required=True, string="Situación Fiscal")

    porcentaje_base = fields.Float(string="Porcentaje de la base imponible")
    porcentaje_retencion = fields.Float(string="% de Retención")

    aplica_tarifa_2 = fields.Boolean(string="¿Aplica Tarifa 2?")
    monto_aplica_por_mayor = fields.Float(string="Aplica por monto mayor a (Bs)")

    tiene_sustraendo = fields.Boolean(string="¿Tiene sustraendo?")
    sustraendo = fields.Float(string="Sustraendo (Bs)")

    monto_minimo = fields.Float(string="Monto mínimo para aplicar")

    actividad = fields.Char(string="Concepto o literal legal")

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

    impuesto_islr_id = fields.Many2one(
        'account.tax',
        string="Impuesto ISLR a aplicar",
        required=True,
        domain=[('type_tax_use', '=', 'none')],
    )
