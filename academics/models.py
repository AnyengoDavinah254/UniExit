
from django.db import models
from accounts.models import StaffProfile


class School(models.Model):

    school_id = models.AutoField(primary_key=True)

    school_name = models.CharField(
        max_length=150,
        unique=True
    )

    school_code = models.CharField(
        max_length=20,
        unique=True
    )

    description = models.TextField(blank=True, null=True)

    dean = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='dean_id',
        related_name='dean_of_schools',
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'SCHOOL'

    def __str__(self):
        return self.school_name


class Department(models.Model):

    department_id = models.AutoField(primary_key=True)

    department_name = models.CharField(max_length=150)

    department_code = models.CharField(
        max_length=30,
        unique=True
    )

    school = models.ForeignKey(
        School,
        on_delete=models.PROTECT,
        db_column='school_id',
        related_name='departments'
    )

    hod = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        db_column='hod_id',
        related_name='headed_departments',
        blank=True,
        null=True
    )

    description = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'DEPARTMENT'

    def __str__(self):
        return self.department_name


class Programme(models.Model):

    programme_id = models.AutoField(primary_key=True)

    programme_name = models.CharField(max_length=200)

    programme_code = models.CharField(
        max_length=30,
        unique=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        db_column='department_id',
        related_name='programmes'
    )

    duration_years = models.PositiveSmallIntegerField()

    award_type = models.CharField(max_length=100)

    description = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'PROGRAMME'

    def __str__(self):
        return self.programme_name



class GraduationCycle(models.Model):

    cycle_id = models.AutoField(primary_key=True)

    cycle_name = models.CharField(
        max_length=150,
        unique=True
    )

    graduation_year = models.PositiveSmallIntegerField()

    application_open_date = models.DateTimeField()

    application_close_date = models.DateTimeField()

    graduation_date = models.DateField(
        blank=True,
        null=True
    )

    cycle_status = models.CharField(
        max_length=30,
        default='Upcoming'
    )

    created_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.PROTECT,
        db_column='created_by',
        related_name='created_graduation_cycles'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'GRADUATION_CYCLE'

    def __str__(self):
        return self.cycle_name




class GraduationEligibility(models.Model):

    eligibility_id = models.AutoField(primary_key=True)

    student = models.ForeignKey(
        'accounts.StudentProfile',
        on_delete=models.PROTECT,
        db_column='student_id',
        related_name='graduation_eligibilities'
    )

    cycle = models.ForeignKey(
        GraduationCycle,
        on_delete=models.PROTECT,
        db_column='cycle_id',
        related_name='eligible_students'
    )

    eligibility_status = models.CharField(
        max_length=30,
        default='Approved'
    )

    approved_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.PROTECT,
        db_column='approved_by',
        related_name='approved_eligibilities'
    )

    approved_at = models.DateTimeField(
        auto_now_add=True
    )

    remarks = models.TextField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'GRADUATION_ELIGIBILITY'

        constraints = [
            models.UniqueConstraint(
                fields=['student', 'cycle'],
                name='unique_student_graduation_cycle'
            )
        ]

    def __str__(self):
        return f"{self.student} - {self.cycle}"