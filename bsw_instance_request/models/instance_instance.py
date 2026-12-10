import logging

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

_logger = logging.getLogger(__name__)

EXPIRY_ACTIVITY = 'bsw_instance_request.mail_activity_instance_expiry'


class InstanceInstance(models.Model):
    _name = 'instance.instance'
    _description = 'Instance'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'partner_id, name'

    reference = fields.Char(string='Reference', readonly=True, copy=False, default='New', index=True)
    name = fields.Char(string='Database name', required=True, copy=False, tracking=True)
    subdomain = fields.Char(string='Subdomain', required=True) 
    url = fields.Char(string='URL', compute='_compute_url', store=True)
    partner_id = fields.Many2one('res.partner', string='Customer', domain=[('is_company', '=', True)])
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user, required=True, tracking=True)  
    environment = fields.Selection([('development', 'Development'), ('test', 'Test'), ('staging', 'Staging'), ('demo', 'Demo'), ('training', 'Training'), ('production', 'Production')], string='Environment', required=True)
    version_id = fields.Many2one('instance.odoo.version', string='Version', required=True)  
    edition = fields.Selection([('community', 'Community'), ('enterprise', 'Enterprise')], string='Edition', required=True)  
    request_id = fields.Many2one('instance.request', string='Request', readonly=True, copy=False) 
    date_start = fields.Date(string='Delivered on', default=fields.Date.today, required=True, tracking=True) 
    date_end = fields.Date(string='Expires on', tracking=True)  
    days_left = fields.Integer(string='Days left', compute='_compute_days_left')  
    state = fields.Selection([('active', 'Active'), ('expired', 'Expired'), ('deleted', 'Deleted')], string='Status', default='active', required=True, tracking=True)
    extension_count = fields.Integer(string='Extensions', default=0, tracking=True)
    technical_note = fields.Html(string='Technical notes', groups='bsw_instance_request.group_instance_manager')
    reminder_sent = fields.Boolean(default=False, copy=False)
    active = fields.Boolean(string='Active', default=True) 


    # unique parmi les instances non supprimees (RG-INS-02 : le nom est reutilisable)
    _name_active_uniq = models.UniqueIndex("(name) WHERE state != 'deleted'", 'This database name already exists.')

    @api.depends('subdomain')
    def _compute_url(self):
        suffix = self.env['ir.config_parameter'].sudo().get_str(
            'bsw_instance_request.domain_suffix', '.blackswan.ma')
        for rec in self:
            rec.url = 'https://%s%s' % (rec.subdomain, suffix) if rec.subdomain else False

    # --- reference automatique
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') in ('New', False):
                vals['reference'] = self.env['ir.sequence'].next_by_code('instance.instance') or 'New'
        return super().create(vals_list)

    @api.model
    def _assign_missing_references(self):
        # appelee par data/sequence.xml : donne une reference aux instances
        # creees avant cette fonctionnalite (idempotent)
        todo = self.with_context(active_test=False).sudo().search(
            [('reference', 'in', ['New', False])], order='id')
        for rec in todo:
            rec.reference = self.env['ir.sequence'].sudo().next_by_code('instance.instance')

    @api.depends('url', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = (rec.url or rec.name or '').replace('https://', '')


    @api.depends('date_end')
    def _compute_days_left(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.days_left = (rec.date_end - today).days if rec.date_end else 0

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            # RG-INS-01
            if rec.date_end and rec.date_end < rec.date_start:
                raise ValidationError(self.env._(
                    "The expiry date cannot be before the delivery date."))

    # ------------------------------------------------------------ actions
    def action_mark_deleted(self):
        # RG-INS-02 : Responsable seulement ; etat Deleted, archivage, message
        # (l'instance reelle est supprimee a la main sur le serveur)
        if not self.env.user.has_group('bsw_instance_request.group_instance_manager'):
            raise AccessError(self.env._("Only a Manager can do this."))
        for rec in self.filtered(lambda r: r.state != 'deleted'):
            rec.activity_unlink([EXPIRY_ACTIVITY])
            rec.write({'state': 'deleted', 'active': False})
            rec.message_post(body=self.env._("Instance marked as deleted."))

    def action_extend(self):
        # RG-SEC-03 / RG-WIZ-01 : ouvre l'assistant de prolongation
        self.ensure_one()
        if not self.env.user.has_group('bsw_instance_request.group_instance_manager'):
            raise AccessError(self.env._("Only a Manager can do this."))
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Extend instance"),
            'res_model': 'instance.extend.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_id': self.id, 'active_model': self._name},
        }

    # ------------------------------------------------------------ automatisation
    @api.model
    def _cron_check_expiry(self):
        # RG-AUTO-01 : rappel avant expiration puis passage a l'etat Expiree
        days = self.env['ir.config_parameter'].sudo().get_int(
            'bsw_instance_request.reminder_days', 7) or 7
        today = fields.Date.context_today(self)
        instances = self.search([
            ('state', '=', 'active'),
            ('date_end', '!=', False),
            ('date_end', '<=', fields.Date.add(today, days=days)),
        ])
        for rec in instances:
            try:
                # une erreur sur une instance ne bloque pas les autres
                with self.env.cr.savepoint():
                    rec._process_expiry(today)
            except Exception:
                _logger.exception("Expiry processing failed for instance %s", rec.id)

    def _process_expiry(self, today):
        self.ensure_one()
        if self.date_end < today:
            self.state = 'expired'
            self.message_post(body=self.env._("The instance has expired."))
        elif not self.reminder_sent:
            self.activity_schedule(
                EXPIRY_ACTIVITY,
                date_deadline=self.date_end,
                user_id=self.responsible_id.id,
                summary=self.env._("Extend or delete instance"),
            )
            self.reminder_sent = True

    def action_request_copy(self):
        # RG-INS-03 : nouvelle demande pre-remplie, sous-domaine vide
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'instance.request',
            'view_mode': 'form',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_version_id': self.version_id.id,
                'default_edition': self.edition,
            },
        }
