
from django.urls import path
from . import views

urlpatterns = [
    path(
        'apply/',
        views.apply_for_clearance,
        name='clearance_apply'
    ),

    path(
        'task/<int:task_id>/action/',
        views.staff_task_action,
        name='staff_task_action'
    ),

    path(
        'task/<int:task_id>/respond/',
        views.student_task_response,
        name='student_task_response'
    ),

    path(
    'resolution-options/',
    views.manage_resolution_options,
    name='manage_resolution_options'
),

path(
    'resolution-options/<int:option_id>/edit/',
    views.edit_resolution_option,
    name='edit_resolution_option'
),

path(
    'registrar/dashboard/',
    views.registrar_dashboard,
    name='registrar_dashboard'
),

path(
    'registrar/review/<int:request_id>/',
    views.registrar_review_detail,
    name='registrar_review_detail'
),

path(
    'registrar/upload-graduands/',
    views.upload_graduands,
    name='upload_graduands'
),

path(
    'registrar/verify-payment/<int:payment_id>/',
    views.registrar_verify_payment,
    name='registrar_verify_payment'
),
]
