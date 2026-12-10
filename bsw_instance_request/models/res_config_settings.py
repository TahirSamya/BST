from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    instance_domain_suffix = fields.Char(
        string='Domain suffix', default='.blackswan.ma',
        config_parameter='bsw_instance_request.domain_suffix')
    instance_max_duration = fields.Integer(
        string='Maximum duration (days)', default=30,
        config_parameter='bsw_instance_request.max_duration')
    instance_reminder_days = fields.Integer(
        string='Reminder before expiry (days)', default=7,
        config_parameter='bsw_instance_request.reminder_days')
