
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, StaffProfile, StudentProfile
from django.contrib import messages
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.shortcuts import redirect
from django.core.mail import send_mail



def generate_password_setup_links(modeladmin, request, queryset):
    User = get_user_model()

    emails_sent = 0
    emails_skipped = 0

    for user in queryset:

        # Skip inactive accounts
        if not user.is_active:
            emails_skipped += 1
            continue

        # Skip accounts that already have passwords
        if user.has_usable_password():
            emails_skipped += 1
            continue

        # Skip accounts without email addresses
        if not user.email:
            emails_skipped += 1
            continue

        # Generate a unique password setup token
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        path = reverse(
            'set_password',
            kwargs={'uidb64': uid, 'token': token}
        )

        link = request.build_absolute_uri(path)

        # Send the password setup email
        try:
            send_mail(
                subject='GradReady - Set Your Password',
                message=(
                    f'Hello {user.username},\n\n'
                    'Your GradReady account has been activated.\n'
                    'Please use the link below to create your password:\n\n'
                    f'{link}\n\n'
                    'If you did not expect this email, please contact the administrator.'
                ),
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False,
            )

            emails_sent += 1

        except Exception:
            emails_skipped += 1

    if emails_sent:
        messages.success(
            request,
            f'{emails_sent} password setup email(s) sent successfully.'
        )

    if emails_skipped:
        messages.warning(
            request,
            f'{emails_skipped} account(s) skipped or could not receive email.'
        )




# User account administration

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    actions = [generate_password_setup_links]

    ordering = ('username',)

    list_display = (
        'user_id',
        'username',
        'email',
        'is_active',
        'is_staff',
    )

    search_fields = ('username', 'email')

    fieldsets = (
        (None, {
            'fields': ('username', 'password')
        }),

        ('Personal Information', {
            'fields': ('email',)
        }),

        ('Permissions', {
            'fields': (
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            )
        }),
    )



# Staff profile administration
@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = (
        'staff_id',
        'staff_number',
        'first_name',
        'last_name',
        'employment_status',
    )

    search_fields = (
        'staff_number',
        'first_name',
        'last_name',
    )


# Student profile administration
@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        'student_id',
        'registration_number',
        'first_name',
        'last_name',
        'programme',
        'admission_year',
        'study_status',
    )

    search_fields = (
        'registration_number',
        'first_name',
        'last_name',
    )


