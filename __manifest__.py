{
    'name': 'Modificacion de campos de impuestos y moneda',
    'version': '1.0',
    'category': 'Sales',
    'summary': 'Crea campos para mostras referencias de los montos de impuestos y campos para mostrar en otra moneda',
    'author': 'HELP-DES',
    'depends': ['account', 'sale', 'purchase'],
    'data': [
        'views/account_move_view.xml',
        'views/account_payment_view.xml',
        'views/sale_order_view.xml',
        'views/purchase_order_view.xml',
    ],
    'installable': True,
    'application': False,
}