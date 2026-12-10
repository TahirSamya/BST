from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class InstanceExtendWizard(models.TransientModel):
    _name = 'instance.extend.wizard'
    _description = 'Extend Instance'

    instance_id = fields.Many2one(
        'instance.instance', string='Instance', required=True, readonly=True,
        default=lambda self: self.env.context.get('active_id'))
    current_date_end = fields.Date(
        string='Current expiry date', related='instance_id.date_end')
    extension_days = fields.Integer(string='Extension (days)', required=True)
    new_date_end = fields.Date(string='New expiry date', compute='_compute_new_date_end')
    reason = fields.Text(string='Reason', required=True)

    @api.depends('instance_id', 'extension_days')
    def _compute_new_date_end(self):
        today = fields.Date.context_today(self)
        for wizard in self:
            # date actuelle, ou aujourd'hui si elle est passee
            start = max(wizard.current_date_end or today, today)
            wizard.new_date_end = fields.Date.add(start, days=wizard.extension_days)

    @api.constrains('extension_days')
    def _check_extension_days(self):
        max_days = self.env['instance.request']._get_max_duration()
        for wizard in self:
            if not 0 < wizard.extension_days <= max_days:
                raise ValidationError(self.env._(
                    "The extension must be between 1 and %s days.", max_days))

    def action_confirm(self):
        # RG-SEC-03
        if not self.env.user.has_group('bsw_instance_request.group_instance_manager'):
            raise AccessError(self.env._("Only a Manager can do this."))
        self.ensure_one()
        instance = self.instance_id
        if instance.state == 'deleted':
            raise UserError(self.env._("A deleted instance cannot be extended."))
        # RG-WIZ-01
        new_date_end = self.new_date_end
        instance.activity_unlink(['bsw_instance_request.mail_activity_instance_expiry'])
        instance.write({
            'date_end': new_date_end,
            'extension_count': instance.extension_count + 1,
            'state': 'active',
            'reminder_sent': False,  # RG-AUTO-01
        })
        instance.message_post(body=self.env._(
            "Extended until %(date)s. Reason: %(reason)s",
            date=new_date_end, reason=self.reason))
        return {'type': 'ir.actions.act_window_close'}
