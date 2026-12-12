
from django.contrib import admin

from .models import (
    School,
    Department,
    Programme,
    GraduationCycle,
    GraduationEligibility,
)


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = (
        'school_id',
        'school_name',
        'school_code',
        'dean',
        'is_active',
    )

    search_fields = ('school_name', 'school_code')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        'department_id',
        'department_name',
        'department_code',
        'school',
        'hod',
        'is_active',
    )

    search_fields = ('department_name', 'department_code')


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = (
        'programme_id',
        'programme_name',
        'programme_code',
        'department',
        'duration_years',
        'award_type',
    )

    search_fields = ('programme_name', 'programme_code')


@admin.register(GraduationCycle)
class GraduationCycleAdmin(admin.ModelAdmin):
    list_display = (
        'cycle_id',
        'cycle_name',
        'graduation_year',
        'application_open_date',
        'application_close_date',
        'cycle_status',
    )

    search_fields = ('cycle_name',)

    list_filter = ('graduation_year', 'cycle_status')


@admin.register(GraduationEligibility)
class GraduationEligibilityAdmin(admin.ModelAdmin):
    list_display = (
        'eligibility_id',
        'student',
        'cycle',
        'eligibility_status',
        'approved_by',
        'approved_at',
    )

    search_fields = (
        'student__registration_number',
        'student__first_name',
        'student__last_name',
    )

    list_filter = ('eligibility_status',)
