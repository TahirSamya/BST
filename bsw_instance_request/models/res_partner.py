from odoo import api, fields, models

INSTANCE_GROUP = 'bsw_instance_request.group_instance_user'


class ResPartner(models.Model):
    _inherit = 'res.partner'

    instance_ids = fields.One2many('instance.instance', 'partner_id', string='Instances', groups=INSTANCE_GROUP)
    instance_count = fields.Integer(string='Instance count', compute='_compute_instance_count',groups=INSTANCE_GROUP)

    @api.depends('instance_ids')
    def _compute_instance_count(self):
        # une seule requete d'agregation pour tous les contacts
        data = self.env['instance.instance']._read_group([('partner_id', 'in', self.ids)], groupby=['partner_id'], aggregates=['__count'])
        counts = {partner.id: count for partner, count in data}
        for partner in self:
            partner.instance_count = counts.get(partner.id, 0)
