from odoo import fields, models


class OvertimeType(models.Model):
    _name = 'overtime.type'
    _description = 'Overtime Type'
    _order = 'name'

    name = fields.Char(
        string='Overtime Type',
        required=True,
        index=True,
    )

    code = fields.Char(
        string='Code',
        required=True,
        index=True,
    )

    multiplier = fields.Float(
        string='Overtime Multiplier',
        required=True,
        digits=(16, 4),
    )

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    active = fields.Boolean(
        string='Active',
        default=True,
    )

    _unique_type_code = models.Constraint(
        'UNIQUE(company_id, code)',
        'An overtime type with this code already exists for this company.',
    )

    _unique_type_name = models.Constraint(
        'UNIQUE(company_id, name)',
        'An overtime type with this name already exists for this company.',
    )

    _check_multiplier = models.Constraint(
        'CHECK(multiplier > 0)',
        'The overtime multiplier must be greater than zero.',
    )

    _check_code_format = models.Constraint(
        "CHECK(code = upper(btrim(code)) AND length(btrim(code)) > 0)",
        'The code must be uppercase and cannot be empty.',
    )

    _check_name = models.Constraint(
        "CHECK(length(btrim(name)) > 0)",
        'The overtime type name cannot be empty.',
    )
