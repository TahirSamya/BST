import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

VERSION_RE = re.compile(r'^\d+\.\d+$')


def normalize_version(value):
    """'16' -> '16.0' ; ' 17.0 ' -> '17.0'."""
    value = (value or '').strip()
    if re.fullmatch(r'\d+', value):
        value += '.0'
    return value


class InstanceOdooVersion(models.Model):
    _name = 'instance.odoo.version'
    _description = 'Odoo Version'
    _order = 'sequence, id'

    name = fields.Char(string='Version', required=True, copy=False,
                       help="Format: 16.0, 17.0, 18.0 ...")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(string='Active', default=True)

    _name_uniq = models.Constraint('UNIQUE(name)', 'This version already exists.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name'):
                vals['name'] = normalize_version(vals['name'])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('name'):
            vals['name'] = normalize_version(vals['name'])
        return super().write(vals)

    @api.constrains('name')
    def _check_name_format(self):
        for rec in self:
            if not VERSION_RE.match(rec.name or ''):
                raise ValidationError(self.env._(
                    "The version must look like 16.0 (not 16)."))
