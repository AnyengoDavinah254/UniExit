
from django.contrib import admin

from .models import (
    ClearanceOffice,
    OfficerAssignment,
    ClearanceRequest,
    ClearanceTask,
    ClearanceAction,
    RegistrarReview,
    ClearanceResolutionOption,
    GraduationPayment,
)


@admin.register(ClearanceOffice)
class ClearanceOfficeAdmin(admin.ModelAdmin):
    list_display = (
        'office_id',
        'office_name',
        'is_active',
        'created_at',
    )

    search_fields = ('office_name',)

    list_filter = ('is_active',)


@admin.register(OfficerAssignment)
class OfficerAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'assignment_id',
        'staff',
        'office',
        'department',
        'school',
        'is_active',
    )

    search_fields = (
        'staff__staff_number',
        'staff__first_name',
        'staff__last_name',
    )

    list_filter = ('office', 'is_active')


@admin.register(ClearanceRequest)
class ClearanceRequestAdmin(admin.ModelAdmin):
    list_display = (
        'request_id',
        'student',
        'cycle',
        'submitted_at',
        'request_status',
    )

    search_fields = (
        'student__registration_number',
        'student__first_name',
        'student__last_name',
    )

    list_filter = ('request_status', 'cycle')


@admin.register(ClearanceTask)
class ClearanceTaskAdmin(admin.ModelAdmin):
    list_display = (
        'task_id',
        'request',
        'office',
        'assignment',
        'task_status',
        'assigned_at',
    )

    list_filter = ('task_status', 'office')


@admin.register(ClearanceAction)
class ClearanceActionAdmin(admin.ModelAdmin):
    list_display = (
        'action_id',
        'task',
        'officer',
        'action_type',
        'action_date',
    )

    search_fields = (
        'officer__username',
        'remarks',
    )

    list_filter = ('action_type',)


@admin.register(RegistrarReview)
class RegistrarReviewAdmin(admin.ModelAdmin):
    list_display = (
        'review',
        'reviewed_by',
        'review_status',
        'reviewed_at',
    )

    list_filter = ('review_status',)


@admin.register(ClearanceResolutionOption)
class ClearanceResolutionOptionAdmin(admin.ModelAdmin):

    list_display = (
        'option_id',
        'office',
        'option_title',
        'is_active',
        'created_at',
    )

    search_fields = (
        'option_title',
        'option_description',
        'office__office_name',
    )

    list_filter = (
        'office',
        'is_active',
    )


@admin.register(GraduationPayment)
class GraduationPaymentAdmin(admin.ModelAdmin):

    list_display = (
        'payment_id',
        'clearance_request',
        'transaction_code',
        'amount_received',
        'payment_status',
        'received_at',
    )

    list_filter = (
        'payment_status',
        'provider',
    )

    search_fields = (
        'transaction_code',
        'account_reference',
        'payer_phone',
        'clearance_request__student__registration_number',
    )

    readonly_fields = (
        'received_at',
    )