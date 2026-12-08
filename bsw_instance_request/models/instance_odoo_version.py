from odoo import fields, models


class InstanceOdooVersion(models.Model):
    _name = 'instance.odoo.version'
    _description = 'Odoo Version'
    _order = 'sequence, id'

    name = fields.Char(string='Version', required=True, copy=False)
    sequence = fields.Integer(default=10)

    active = fields.Boolean(string='Active', default=True)

    _name_uniq = models.Constraint('UNIQUE(name)', 'This version already exists.')
