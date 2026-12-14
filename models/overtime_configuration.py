from odoo import api, fields, models


class OvertimeConfiguration(models.Model):
    _name = 'overtime.configuration'
    _description = 'Overtime Configuration'
    _rec_name = 'company_id'
    _order = 'company_id'

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    # Company working-time configuration

    working_days_per_month = fields.Float(
        string='Working Days Per Month',
        required=True,
        digits=(16, 4),
    )

    working_hours_per_day = fields.Float(
        string='Working Hours Per Day',
        required=True,
        digits=(16, 4),
    )

    maximum_overtime_hours = fields.Float(
        string='Maximum Overtime Hours Per Day',
        required=True,
        digits=(16, 4),
    )

    # Company-wide lunch configuration

    lunch_start_time = fields.Selection(
        selection='_get_time_selection',
        string='Lunch Start Time',
        required=True,
    )

    lunch_end_time = fields.Selection(
        selection='_get_time_selection',
        string='Lunch End Time',
        required=True,
    )

    # Monthly overtime payment limitation

    payment_cap_enabled = fields.Boolean(
        string='Enable Monthly Payment Cap',
        default=True,
    )

    payment_cap_percentage = fields.Float(
        string='Monthly Overtime Payment Cap (%)',
        required=True,
        digits=(16, 4),
    )

    @api.model
    def _get_time_selection(self):
        """Return selectable times in 15-minute intervals."""
        options = []

        for total_minutes in range(0, 24 * 60, 15):
            hour_24 = total_minutes // 60
            minute = total_minutes % 60

            period = 'AM' if hour_24 < 12 else 'PM'
            hour_12 = hour_24 % 12 or 12

            value = f'{hour_24:02d}:{minute:02d}'
            label = f'{hour_12:02d}:{minute:02d} {period}'

            options.append((value, label))

        return options

    # One configuration record per company

    _unique_company_configuration = models.Constraint(
        'UNIQUE(company_id)',
        'Only one overtime configuration is allowed per company.',
    )

    # Working-time validations

    _check_working_days = models.Constraint(
        'CHECK(working_days_per_month > 0)',
        'Working days per month must be greater than zero.',
    )

    _check_working_hours = models.Constraint(
        'CHECK(working_hours_per_day > 0)',
        'Working hours per day must be greater than zero.',
    )

    _check_maximum_overtime = models.Constraint(
        'CHECK(maximum_overtime_hours > 0)',
        'Maximum overtime hours must be greater than zero.',
    )

    # Lunch-time validations

    _check_lunch_start_format = models.Constraint(
        "CHECK(lunch_start_time ~ '^(0[0-9]|1[0-9]|2[0-3]):(00|15|30|45)$')",
        'Please select a valid lunch start time.',
    )

    _check_lunch_end_format = models.Constraint(
        "CHECK(lunch_end_time ~ '^(0[0-9]|1[0-9]|2[0-3]):(00|15|30|45)$')",
        'Please select a valid lunch end time.',
    )

    _check_lunch_interval = models.Constraint(
        'CHECK(lunch_end_time > lunch_start_time)',
        'Lunch end time must be later than lunch start time.',
    )

    # Payment percentage validation

    _check_payment_cap_percentage = models.Constraint(
        'CHECK(payment_cap_percentage >= 0)',
        'The monthly payment cap percentage cannot be negative.',
    )
