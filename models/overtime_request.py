from odoo import api, fields, models
from odoo.exceptions import ValidationError


class OvertimeRequest(models.Model):
    _name = 'overtime.request'
    _description = 'Overtime Request'
    _order = 'create_date desc, id desc'
    _check_company_auto = True

    # Request identification

    name = fields.Char(
        string='Request Number',
        required=True,
        copy=False,
        readonly=True,
        default='/',
        index=True,
    )

    # Employee information

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        index=True,
        check_company=True,
    )

    request_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Requested By',
        required=True,
        default=lambda self: self.env.user,
        readonly=True,
        copy=False,
    )

    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        related='employee_id.department_id',
        store=True,
        readonly=True,
    )

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    # Overtime details

    overtime_type_id = fields.Many2one(
        comodel_name='overtime.type',
        string='Overtime Type',
        required=True,
        check_company=True,
    )

    date_start = fields.Datetime(
        string='Start Date and Time',
        required=True,
        index=True,
    )

    date_end = fields.Datetime(
        string='End Date and Time',
        required=True,
        index=True,
    )

    reason = fields.Text(
        string='Reason',
        required=True,
    )

    # Requested duration

    requested_hours = fields.Float(
        string='Requested Hours',
        compute='_compute_requested_hours',
        store=True,
        digits=(16, 4),
    )

    # Approval workflow

    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Waiting for Department Manager'),
            ('department_approved', 'Waiting for HR Manager'),
            ('hr_approved', 'HR Approved'),
            ('rejected', 'Rejected'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
    )

    department_approved_by = fields.Many2one(
        comodel_name='res.users',
        string='Department Approved By',
        readonly=True,
        copy=False,
    )

    department_approved_date = fields.Datetime(
        string='Department Approval Date',
        readonly=True,
        copy=False,
    )

    hr_approved_by = fields.Many2one(
        comodel_name='res.users',
        string='HR Approved By',
        readonly=True,
        copy=False,
    )

    hr_approved_date = fields.Datetime(
        string='HR Approval Date',
        readonly=True,
        copy=False,
    )

    rejected_by = fields.Many2one(
        comodel_name='res.users',
        string='Rejected By',
        readonly=True,
        copy=False,
    )

    rejected_date = fields.Datetime(
        string='Rejected Date',
        readonly=True,
        copy=False,
    )

    rejection_reason = fields.Text(
        string='Rejection Reason',
        copy=False,
    )


    # Super Admin override audit information

    override_by = fields.Many2one(
        comodel_name='res.users',
        string='Overridden By',
        readonly=True,
        copy=False,
    )

    override_date = fields.Datetime(
        string='Override Date',
        readonly=True,
        copy=False,
    )

    override_reason = fields.Text(
        string='Override Reason',
        copy=False,
    )


    # Currency information

    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
        readonly=True,
    )

    # Calculate elapsed hours

    @api.depends('date_start', 'date_end')
    def _compute_requested_hours(self):
        for request in self:
            if request.date_start and request.date_end:
                difference = request.date_end - request.date_start
                request.requested_hours = (
                    difference.total_seconds() / 3600.0
                )
            else:
                request.requested_hours = 0.0

    # Validate start and end dates

    @api.constrains('date_start', 'date_end')
    def _check_request_dates(self):
        for request in self:
            if (
                request.date_start
                and request.date_end
                and request.date_end <= request.date_start
            ):
                raise ValidationError(
                    'The end date and time must be later than '
                    'the start date and time.'
                )

    # Validate employee and company

    @api.constrains('employee_id', 'company_id')
    def _check_employee_company(self):
        for request in self:
            if (
                request.employee_id
                and request.company_id
                and request.employee_id.company_id != request.company_id
            ):
                raise ValidationError(
                    'The employee and overtime request must belong '
                    'to the same company.'
                )

    # Validate overtime type and company

    @api.constrains('overtime_type_id', 'company_id')
    def _check_overtime_type_company(self):
        for request in self:
            if (
                request.overtime_type_id
                and request.company_id
                and request.overtime_type_id.company_id != request.company_id
            ):
                raise ValidationError(
                    'The overtime type and request must belong '
                    'to the same company.'
                )

    # Validate reason

    @api.constrains('reason')
    def _check_reason(self):
        for request in self:
            if request.reason and not request.reason.strip():
                raise ValidationError(
                    'Please provide a valid reason for the overtime request.'
                )

    # Generate request number

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals_list = []

        for values in vals_list:
            vals = values.copy()

            if vals.get('name', '/') == '/':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code('overtime.request')
                    or '/'
                )

            prepared_vals_list.append(vals)

        return super().create(prepared_vals_list)

    # Submit request

    def action_submit(self):
        for request in self:
            if request.state != 'draft':
                raise ValidationError(
                    'Only draft requests can be submitted.'
                )

            is_user = self.env.user.has_group(
                'overtime_management.group_overtime_user'
            )
            is_all = self.env.user.has_group(
                'overtime_management.group_overtime_all'
            )

            if not (is_user or is_all):
                raise ValidationError(
                    'You are not allowed to submit overtime requests.'
                )

            if is_user and not is_all:
                if request.employee_id.user_id != self.env.user:
                    raise ValidationError(
                        'You can only submit requests for yourself.'
                    )

            if not request.date_start or not request.date_end:
                raise ValidationError(
                    'Please provide the start and end date and time.'
                )

            if not request.reason or not request.reason.strip():
                raise ValidationError(
                    'Please provide a reason for overtime.'
                )

            request.write({
                'state': 'submitted',
            })

        return True

    # Department Manager approval

    def action_department_approve(self):
        if not self.env.user.has_group(
                'overtime_management.group_overtime_department_manager'
        ):
            raise ValidationError(
                'Only Department Managers can approve this stage.'
            )

        for request in self:
            if request.state != 'submitted':
                raise ValidationError(
                    'Only submitted requests can be approved.'
                )

            department_manager = request.department_id.manager_id

            if (
                    not department_manager
                    or department_manager.user_id != self.env.user
            ):
                raise ValidationError(
                    'You can only approve requests for your own department.'
                )

            request.write({
                'state': 'department_approved',
                'department_approved_by': self.env.user.id,
                'department_approved_date': fields.Datetime.now(),
            })

        return True

    # Department Manager rejection

    def action_department_reject(self):
        if not self.env.user.has_group(
                'overtime_management.group_overtime_department_manager'
        ):
            raise ValidationError(
                'Only Department Managers can reject this stage.'
            )

        for request in self:
            if request.state != 'submitted':
                raise ValidationError(
                    'Only submitted requests can be rejected.'
                )

            department_manager = request.department_id.manager_id

            if (
                    not department_manager
                    or department_manager.user_id != self.env.user
            ):
                raise ValidationError(
                    'You can only reject requests for your own department.'
                )

            if not request.rejection_reason or not request.rejection_reason.strip():
                raise ValidationError(
                    'Please enter a rejection reason before rejecting.'
                )

            request.write({
                'state': 'rejected',
                'rejected_by': self.env.user.id,
                'rejected_date': fields.Datetime.now(),
            })

        return True

    # HR final approval

    def action_hr_approve(self):
        if not self.env.user.has_group(
                'overtime_management.group_overtime_hr_manager'
        ):
            raise ValidationError(
                'Only HR Managers can give final approval.'
            )

        for request in self:
            if request.state != 'department_approved':
                raise ValidationError(
                    'Only department-approved requests can receive HR approval.'
                )

            request.write({
                'state': 'hr_approved',
                'hr_approved_by': self.env.user.id,
                'hr_approved_date': fields.Datetime.now(),
            })

        return True

    # HR rejection

    def action_hr_reject(self):
        if not self.env.user.has_group(
                'overtime_management.group_overtime_hr_manager'
        ):
            raise ValidationError(
                'Only HR Managers can reject this stage.'
            )

        for request in self:
            if request.state != 'department_approved':
                raise ValidationError(
                    'Only department-approved requests can be rejected by HR.'
                )

            if not request.rejection_reason or not request.rejection_reason.strip():
                raise ValidationError(
                    'Please enter a rejection reason before rejecting.'
                )

            request.write({
                'state': 'rejected',
                'rejected_by': self.env.user.id,
                'rejected_date': fields.Datetime.now(),
            })

        return True

    # Super Admin controlled override

    def action_admin_override(self):
        if not self.env.user.has_group(
                'overtime_management.group_overtime_admin'
        ):
            raise ValidationError(
                'Only the Overtime Super Admin can perform an override.'
            )

        for request in self:
            if request.state in ('hr_approved', 'rejected', 'cancelled'):
                raise ValidationError(
                    'This request cannot be overridden in its current status.'
                )

            if not request.override_reason or not request.override_reason.strip():
                raise ValidationError(
                    'Please provide an override reason.'
                )

            request.write({
                'state': 'hr_approved',
                'override_by': self.env.user.id,
                'override_date': fields.Datetime.now(),
                'hr_approved_by': self.env.user.id,
                'hr_approved_date': fields.Datetime.now(),
            })

        return True
