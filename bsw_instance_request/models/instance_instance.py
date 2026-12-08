from odoo import fields , models

class InstanceInstance(models.Models):
    _name = 'instance.instance'
    _description = 'Instance .....'

    name = fields.Char(string='Database name', required=True, copy=False, tracking=True) 
    subdomain = fields.Char(string='Subdomai', required=True) 
    url = fields.Char(string='URL', compute='_compute_url', store=True)
    partner_id = fields.Many2one('res.partner', string='Customer')
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user, required=True, tracking=True)  
    environment = fields.Selection([('test', 'Test'), ('staging', 'Staging'), ('production', 'Production')], string='Environment / Environnement', required=True)
    version_id = fields.Many2one('database.version', string='Version', required=True)  
    edition = fields.Selection([('community', 'Community'), ('enterprise', 'Enterprise')], string='Edition', required=True)  
    request_id = fields.Many2one('database.request', string='Request', readonly=True, copy=False) 
    date_start = fields.Date(string='Delivered on', default=fields.Date.today, required=True, tracking=True) 
    date_end = fields.Date(string='Expires on', tracking=True)  
    days_left = fields.Integer(string='Days left ', compute='_compute_days_left')  
    state = fields.Selection([('active', 'Active'), ('expired', 'Expired'), ('deleted', 'Deleted')], string='Status', default='active', required=True, tracking=True)
    extension_count = fields.Integer(string='Extensions', default=0, tracking=True)
    technical_note = fields.Html(string='Technical notes')
    active = fields.Boolean(string='Active', default=True) 


    _name_uniq = models.Constraint('UNIQUE(name)', 'This database name already exists.')

    @api.depends('subdomain')
    def _compute_url(self):
        suffix = self.env['ir.config_parameter'].sudo().get_param(
            'bsw_instance_request.domain_suffix', '.blackswan.ma')
        for rec in self:
            rec.url = 'https://%s%s' % (rec.subdomain, suffix) if rec.subdomain else False

    @api.depends('url')
    def _compute_display_name(self):
        # Nom affiche : l'URL sans https://
        for rec in self:
            rec.display_name = (rec.url or rec.name or '').replace('https://', '')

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
