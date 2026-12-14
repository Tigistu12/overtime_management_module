{
    'name': 'Overtime Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Manage employee overtime requests and approvals',

    'description': """
        Overtime Management
        ===================

        This application will manage employee overtime operations.
    """,

    'author': 'Tigistu',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'hr',
        'mail',
    ],

    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/overtime_sequence.xml',
        'views/overtime_type_views.xml',
        'views/overtime_configuration_views.xml',
        'views/overtime_request_views.xml',
        'views/overtime_menus.xml',
    ],

    'installable': True,
    'application': True,
    'auto_install': False,
}
