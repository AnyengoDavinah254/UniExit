from django.db import models

# Create your models here.
class ClearanceOffice(models.Model):

    office_id = models.AutoField(primary_key=True)

    office_name = models.CharField(
        max_length=150,
        unique=True
    )

    office_description = models.TextField(
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'CLEARANCE_OFFICE'

    def __str__(self):
        return self.office_name





from accounts.models import StaffProfile
from academics.models import Department, School


class OfficerAssignment(models.Model):

    assignment_id = models.AutoField(primary_key=True)

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='staff_id',
        related_name='officer_assignments'
    )

    office = models.ForeignKey(
        ClearanceOffice,
        on_delete=models.PROTECT,
        db_column='office_id',
        related_name='officer_assignments'
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        db_column='department_id',
        related_name='officer_assignments',
        blank=True,
        null=True
    )

    school = models.ForeignKey(
        School,
        on_delete=models.PROTECT,
        db_column='school_id',
        related_name='officer_assignments',
        blank=True,
        null=True
    )

    assigned_by = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='assigned_by',
        related_name='made_officer_assignments'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'OFFICER_ASSIGNMENT'

    def __str__(self):
        return f"{self.staff} - {self.office}"



class ClearanceRequest(models.Model):

    request_id = models.AutoField(primary_key=True)

    student = models.ForeignKey(
        'accounts.StudentProfile',
        on_delete=models.PROTECT,
        db_column='student_id',
        related_name='clearance_requests'
    )

    cycle = models.ForeignKey(
        'academics.GraduationCycle',
        on_delete=models.PROTECT,
        db_column='cycle_id',
        related_name='clearance_requests'
    )

    submitted_at = models.DateTimeField(auto_now_add=True)

    request_status = models.CharField(
        max_length=30,
        default='Pending'
    )

    completed_at = models.DateTimeField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'CLEARANCE_REQUEST'

        constraints = [
            models.UniqueConstraint(
                fields=['student', 'cycle'],
                name='unique_student_clearance_request'
            )
        ]

    def __str__(self):
        return f"{self.student} - {self.cycle}"




class ClearanceTask(models.Model):

    resolution_options = models.ManyToManyField(
    'ClearanceResolutionOption',
    blank=True,
    related_name='clearance_tasks'
)

    task_id = models.AutoField(primary_key=True)

    request = models.ForeignKey(
        ClearanceRequest,
        on_delete=models.PROTECT,
        db_column='request_id',
        related_name='clearance_tasks'
    )

    office = models.ForeignKey(
        ClearanceOffice,
        on_delete=models.PROTECT,
        db_column='office_id',
        related_name='clearance_tasks'
    )

    assignment = models.ForeignKey(
        OfficerAssignment,
        on_delete=models.PROTECT,
        db_column='assignment_id',
        related_name='clearance_tasks'
    )

    task_status = models.CharField(
        max_length=30,
        default='Pending'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    completed_at = models.DateTimeField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'CLEARANCE_TASK'

        constraints = [
            models.UniqueConstraint(
                fields=['request', 'office'],
                name='unique_request_clearance_office'
            )
        ]

    def __str__(self):
        return f"{self.request} - {self.office}"





class ClearanceAction(models.Model):
    action_id = models.AutoField(primary_key=True)

    task = models.ForeignKey(
        ClearanceTask,
        on_delete=models.PROTECT,
        db_column='task_id',
        related_name='actions'
    )

    officer = models.ForeignKey(
        'accounts.User',
        on_delete=models.PROTECT,
        db_column='officer_id',
        related_name='clearance_actions'
    )

    action_type = models.CharField(max_length=30)

    remarks = models.TextField(blank=True, null=True)

    action_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'CLEARANCE_ACTION'

    def __str__(self):
        return f"{self.action_type} - {self.task}"






class RegistrarReview(models.Model):
    review = models.OneToOneField(
        ClearanceRequest,
        on_delete=models.PROTECT,
        primary_key=True,
        db_column='review_id',
        related_name='registrar_review'
    )

    reviewed_by = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='reviewed_by',
        related_name='registrar_reviews'
    )

    review_status = models.CharField(
        max_length=30,
        default='Pending'
    )

    remarks = models.TextField(blank=True, null=True)

    reviewed_at = models.DateTimeField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'REGISTRAR_REVIEW'

    def __str__(self):
        return f"Registrar review - {self.review}"



class StudentClearanceResponse(models.Model):

    response_id = models.AutoField(primary_key=True)

    task = models.ForeignKey(
        ClearanceTask,
        on_delete=models.PROTECT,
        db_column='task_id',
        related_name='student_responses'
    )

    student = models.ForeignKey(
        'accounts.StudentProfile',
        on_delete=models.PROTECT,
        db_column='student_id',
        related_name='clearance_responses'
    )

    response_text = models.TextField()

    supporting_document = models.FileField(
        upload_to='clearance/responses/',
        blank=True,
        null=True
    )

    submitted_at = models.DateTimeField(auto_now_add=True)

    response_status = models.CharField(
        max_length=30,
        default='Submitted'
    )

    class Meta:
        db_table = 'STUDENT_CLEARANCE_RESPONSE'

    def __str__(self):
        return f"Response - {self.task}"

    



class ClearanceResolutionOption(models.Model):

    RESOLUTION_METHODS = [
        ('Physical', 'Physical'),
        ('Online', 'Online'),
        ('Payment', 'Payment'),
    ]

    option_id = models.AutoField(primary_key=True)

    office = models.ForeignKey(
        ClearanceOffice,
        on_delete=models.PROTECT,
        db_column='office_id',
        related_name='resolution_options'
    )

    option_title = models.CharField(max_length=200)

    option_description = models.TextField()

    student_instructions = models.TextField()

    resolution_method = models.CharField(
        max_length=20,
        choices=RESOLUTION_METHODS,
        default='Physical'
    )

    requires_officer_verification = models.BooleanField(default=True)

    display_order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'CLEARANCE_RESOLUTION_OPTION'
        ordering = ['display_order', 'option_title']

    def __str__(self):
        return f"{self.office.office_name} - {self.option_title}"





class GraduationPayment(models.Model):

    PAYMENT_STATUS = [
        ('Pending Verification', 'Pending Verification'),
        ('Confirmed', 'Confirmed'),
        ('Flagged', 'Flagged'),
    ]

    payment_id = models.AutoField(primary_key=True)

    clearance_request = models.ForeignKey(
        ClearanceRequest,
        on_delete=models.PROTECT,
        db_column='request_id',
        related_name='graduation_payments'
    )

    provider = models.CharField(
        max_length=30,
        default='M-Pesa'
    )

    transaction_code = models.CharField(
        max_length=100,
        unique=True
    )

    account_reference = models.CharField(
        max_length=100
    )

    payer_phone = models.CharField(
        max_length=20
    )

    amount_received = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    transaction_date = models.DateTimeField(
        blank=True,
        null=True
    )

    payment_status = models.CharField(
        max_length=30,
        choices=PAYMENT_STATUS,
        default='Pending Verification'
    )

    verified_by = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='verified_by',
        related_name='verified_graduation_payments',
        blank=True,
        null=True
    )

    verified_at = models.DateTimeField(
        blank=True,
        null=True
    )

    remarks = models.TextField(
        blank=True,
        null=True
    )

    received_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = 'GRADUATION_PAYMENT'
        ordering = ['-received_at']

    def __str__(self):
        return f"{self.transaction_code} - {self.payment_status}"
