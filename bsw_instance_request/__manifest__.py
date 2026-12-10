{
    'name': 'Instance Requests',
    'version': '20.0.1.0.0',
    'summary': 'Request, approve and track Odoo instances',
    'category': 'Services',
    'license': 'LGPL-3',
    'depends': ['mail'],
    'application': True,
    'installable': True,
    'author': 'Blackswan Technology',
    'data': [
        # Lot 3 : les groupes doivent être chargés AVANT le CSV qui les référence
        'security/security.xml',
        'security/ir.access.csv',

        'data/sequence.xml',
        'data/version_data.xml',
        'data/mail_template.xml',

        'views/instance_odoo_version_views.xml',
        'views/instance_request_views.xml',
        'views/instance_instance_views.xml',
        'views/res_partner_views.xml',

        'data/activity_type.xml',
        'data/ir_cron.xml',

        'wizard/instance_extend_wizard_views.xml',

        'views/res_config_settings_views.xml',

        'report/instance_delivery_report.xml',

        'views/menus.xml',
    ],
}
