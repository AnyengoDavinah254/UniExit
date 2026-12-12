
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.utils.http import urlsafe_base64_decode
from django.utils import timezone

from clearance.models import ClearanceTask
from .forms import SetPasswordForm


@login_required
def dashboard(request):

    user = request.user

    # System administrator
    if user.is_superuser:
        return render(
            request,
            'accounts/admin_dashboard.html'
        )

    # Student
    if hasattr(user, 'student_profile'):

        student = user.student_profile

        # Retrieve graduation eligibility records
        eligibilities = student.graduation_eligibilities.all()

        # Retrieve clearance applications
        clearance_requests = student.clearance_requests.all()

        # Identify currently open, approved graduation cycles
        current_time = timezone.now()

        available_eligibilities = eligibilities.filter(
            eligibility_status='Approved',
            cycle__application_open_date__lte=current_time,
            cycle__application_close_date__gte=current_time
        ).exclude(
            cycle_id__in=clearance_requests.values_list(
                'cycle_id',
                flat=True
            )
        )

        # Retrieve individual clearance tasks
        clearance_tasks = []

        for clearance in clearance_requests:

            tasks = clearance.clearance_tasks.select_related(
                'office',
                'assignment__staff'
            ).prefetch_related(
                'actions'
            )

            clearance_tasks.extend(tasks)

        return render(
            request,
            'accounts/student_dashboard.html',
            {
                'student': student,
                'eligibilities': eligibilities,
                'clearance_requests': clearance_requests,
                'clearance_tasks': clearance_tasks,
                'available_eligibilities': available_eligibilities
            }
        )

    # Staff member
    if hasattr(user, 'staff_profile'):

        staff = user.staff_profile

        # Retrieve the staff member's active office assignments
        assignments = staff.officer_assignments.filter(
            is_active=True
        ).select_related(
            'office',
            'department',
            'school'
        )
        # Check whether the staff member is assigned to the Registrar office
        is_registrar = assignments.filter(
            office__office_name='Registrar'
        ).exists()

        # Retrieve clearance tasks linked to those assignments
        clearance_tasks = ClearanceTask.objects.filter(
            assignment__in=assignments
        ).select_related(
            'request__student',
            'request__cycle',
            'office'
        ).order_by('-assigned_at')

        return render(
            request,
            'accounts/staff_dashboard.html',
            {
                'staff': staff,
                'assignments': assignments,
                'clearance_tasks': clearance_tasks,
                'is_registrar': is_registrar
            }
        )

    # Account has no associated profile
    return render(
        request,
        'accounts/dashboard.html'
    )


def set_password_view(request, uidb64, token):

    User = get_user_model()

    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)

    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if (
        user is not None
        and user.is_active
        and not user.has_usable_password()
        and default_token_generator.check_token(user, token)
    ):

        form = SetPasswordForm(request.POST or None)

        if request.method == 'POST':
            if form.is_valid():
                user.set_password(form.cleaned_data['new_password'])
                user.save()

                return redirect('login')

        return render(
            request,
            'accounts/set_password.html',
            {
                'form': form
            }
        )

    return render(
        request,
        'accounts/invalid_setup_link.html'
    )


def home(request):
    return render(
        request,
        'accounts/home.html'
    )