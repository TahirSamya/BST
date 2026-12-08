from odoo import fields, models

class InstanceRequest(models.Models):
    _name = 'instance.request'
    _description = 'Demande .................................'



    reference = fields.Char(string='Reference',readonly=True,copy=False) # ReadOnly X
    name = fields.Char(string='Title' , required=True)   # possible  tracking=True ? 
    requester_id=fields.Many2one('res.users' , string='Requested by' , default= 'user is connected',required=True) 
    partner_id = fields.Many2one('res.partner' ,string='Custumer',domain=[('is_company','=',True)])
    environment=fields.Selection([('development', 'Development'),('test', 'Test'),('staging', 'Staging'), ('demo', 'Demo'),('training', 'Training'),('production', 'Production')],required=True, string='environment')
    version_id =fields.Many2one('instance.odoo.version' , Required=True ,string='Odoo version' , domain=[('active','=' , True )])
    edition=fields.Selection([('community','Community'),('entreprise','Entreprise')],required=True ,string='edition' , default='Entreprise')
    subdomain = fields.Char(string='Subdomain' , required=True) # ??? :  RG-REQ-01, RG-REQ-02
    url = fields.Char(string='URL') # https:// + sous-domaine + suffixe (parametre, ex.   .blackswan.ma)
    module_list=fields.text(string='Modules to instal') # Un nom technique par ligne
    with_demo=fields.Boolean('Demo data')
    admin_email= fields.Char(string='Administrator e-mail', required=True)
    duration_days=fields.Integer(string='Duration (days)')
    date_needed=fields.Date(string='Needed by')
    purpose=fields.Date(string='Purpose')
    state=fields.Selection([('draft','Draft'),('submitted', 'Submitted'),('approved','Approved'),('done','Done'),('refused','Refused'), ('cancelled','Cancelled')] ,string='Status', default='Draft', tracking=True)
    approver_id=fields.Many2one('res.users',string='Approved by')
    refuse_reason=fields.Text(string='Refusal reason', copy=False) # Obligatoire au refus
    instance_id=fields.Many2one('instance.instancee',string='Instance', readonly=True)

    # ------------------------------------------------------------ calculs
    @api.depends('subdomain')
    def _compute_url(self):
        suffix = self.env['ir.config_parameter'].sudo().get_param(
            'bsw_instance_request.domain_suffix', '.blackswan.ma')
        for rec in self:
            rec.url = 'https://%s%s' % (rec.subdomain, suffix) if rec.subdomain else False

    # ---------------------------------------------------------------- ORM
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('subdomain'):
                vals['subdomain'] = normalize_subdomain(vals['subdomain'])  # RG-REQ-01
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = (
                    self.env['ir.sequence'].next_by_code('instance.request') or 'New')
        return super().create(vals_list)

    def write(self, vals):
        # RG-SEC-02 : un Demandeur ne modifie sa demande qu'a l'etat Brouillon (controle serveur).
        # Les actions du lot 4 feront leurs controles puis ecriront en sudo() (env.su).
        if not self.env.su and not self.env.user.has_group(MANAGER_GROUP):
            if any(rec.state != 'draft' for rec in self):
                raise AccessError(self.env._("You can only modify a request in Draft."))
        if vals.get('subdomain'):
            vals['subdomain'] = normalize_subdomain(vals['subdomain'])  # RG-REQ-01
        return super().write(vals)
