
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction, IntegrityError

from academics.models import GraduationEligibility,Programme

from .models import (
    ClearanceOffice,
    OfficerAssignment,
    ClearanceRequest,
    ClearanceTask,
    ClearanceAction,
    StudentClearanceResponse,
    ClearanceResolutionOption,
    RegistrarReview,
    GraduationPayment,
)

from .forms import (
    ClearanceActionForm,
    StudentClearanceResponseForm,
    ClearanceResolutionOptionForm,
    ResolutionOptionSelectionForm,
    GraduandUploadForm,
)

import csv
import io

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from accounts.models import User, StudentProfile

import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


@login_required
def apply_for_clearance(request):

    # 1. Identify the logged-in student
    if not hasattr(request.user, 'student_profile'):
        messages.error(
            request,
            'Only students can apply for clearance.'
        )
        return redirect('dashboard')

    student = request.user.student_profile

    # 2. Retrieve approved graduation eligibility records
    current_time = timezone.now()

    eligibilities = GraduationEligibility.objects.filter(
        student=student,
        eligibility_status='Approved',
        cycle__application_open_date__lte=current_time,
        cycle__application_close_date__gte=current_time
    ).select_related('cycle')

    # 3. Process the application when the student submits the form
    if request.method == 'POST':

        cycle_id = request.POST.get('cycle_id')

        try:
            eligibility = eligibilities.get(cycle_id=cycle_id)

        except (
            GraduationEligibility.DoesNotExist,
            ValueError,
            TypeError
        ):
            messages.error(
                request,
                'You are not approved for the selected graduation cycle.'
            )
            return redirect('clearance_apply')

        cycle = eligibility.cycle
        current_time = timezone.now()

        # 4. Check the application window
        if current_time < cycle.application_open_date:
            messages.error(
                request,
                'The application window has not opened yet.'
            )
            return redirect('clearance_apply')

        if current_time > cycle.application_close_date:
            messages.error(
                request,
                'The application window has already closed.'
            )
            return redirect('clearance_apply')

        # 5. Prevent duplicate applications
        if ClearanceRequest.objects.filter(
            student=student,
            cycle=cycle
        ).exists():
            messages.error(
                request,
                'You have already submitted a clearance application '
                'for this graduation cycle.'
            )
            return redirect('clearance_apply')

        # 6. Identify the student's department and school
        department = student.programme.department
        school = department.school

        required_offices = [
            'Department / HOD',
            'Dean of School',
            'Dean of Students',
            'Library',
            'Finance',
        ]

        assignments = []

        # 7. Find the correct active assignment for every office
        for office_name in required_offices:

            try:
                office = ClearanceOffice.objects.get(
                    office_name=office_name,
                    is_active=True
                )

            except ClearanceOffice.DoesNotExist:
                messages.error(
                    request,
                    f'The {office_name} office is unavailable. '
                    'Please contact the administrator.'
                )
                return redirect('clearance_apply')

            assignment_query = OfficerAssignment.objects.filter(
                office=office,
                is_active=True
            )

            # Department / HOD: match the student's department and school
            if office_name == 'Department / HOD':
                assignment_query = assignment_query.filter(
                    department=department,
                    school=school
                )

            # Dean of School: match the student's school
            elif office_name == 'Dean of School':
                assignment_query = assignment_query.filter(
                    department__isnull=True,
                    school=school
                )

            # General offices: no department or school restriction
            else:
                assignment_query = assignment_query.filter(
                    department__isnull=True,
                    school__isnull=True
                )

            matching_assignments = list(assignment_query[:2])

            # Require exactly one active assignment
            if len(matching_assignments) != 1:
                messages.error(
                    request,
                    f'The {office_name} office must have exactly '
                    'one valid active officer assignment. '
                    'Please contact the administrator.'
                )
                return redirect('clearance_apply')

            assignments.append(
                (office, matching_assignments[0])
            )

        # 8. Create the request and all five tasks together
        try:
            with transaction.atomic():

                clearance_request = ClearanceRequest.objects.create(
                    student=student,
                    cycle=cycle,
                    request_status='Pending'
                )

                for office, assignment in assignments:
                    ClearanceTask.objects.create(
                        request=clearance_request,
                        office=office,
                        assignment=assignment,
                        task_status='Pending'
                    )

        except IntegrityError:
            messages.error(
                request,
                'A clearance application already exists for this cycle.'
            )
            return redirect('clearance_apply')

        messages.success(
            request,
            'Your clearance application has been submitted successfully.'
        )

        return redirect('dashboard')

    # 9. Display approved graduation cycles
    return render(
        request,
        'clearance/student_apply.html',
        {
            'student': student,
            'eligibilities': eligibilities,
        }
    )



@login_required
def staff_task_action(request, task_id):

    # 1. Only logged-in staff members can perform clearance actions
    if not hasattr(request.user, 'staff_profile'):
        messages.error(
            request,
            'Only authorised staff can perform this action.'
        )
        return redirect('dashboard')

    staff = request.user.staff_profile

    # 2. Retrieve only tasks assigned to this staff member
    task = get_object_or_404(
        ClearanceTask.objects.select_related(
            'request__student',
            'request__cycle',
            'office',
            'assignment'
        ).filter(
            assignment__staff=staff,
            assignment__is_active=True
        ),
        task_id=task_id
    )

    # 3. Allow Pending tasks AND Evidence Rejected tasks
    if task.task_status not in ['Pending', 'Evidence Rejected']:
        messages.error(
            request,
            'This task has already been reviewed.'
        )
        return redirect('dashboard')

    # Remember whether this task was previously evidence-rejected
    was_evidence_rejected = (
        task.task_status == 'Evidence Rejected'
    )

    # 4. Check whether the student has submitted a response
    has_student_response = task.student_responses.exists()

    # 5. Prepare the decision form
    form = ClearanceActionForm(
        request.POST or None,
        has_student_response=has_student_response
    )

    # 6. Prepare the resolution-option selection form
    resolution_selection_form = ResolutionOptionSelectionForm(
        request.POST or None,
        office=task.office
    )

    if request.method == 'POST' and form.is_valid():

        action_type = form.cleaned_data['action_type']
        remarks = form.cleaned_data['remarks']

        selected_options = None

        # 7. Validate resolution options when evidence is rejected
        if action_type == 'Evidence Rejected':

            if not has_student_response:
                messages.error(
                    request,
                    'There is no student evidence available to reject.'
                )
                return redirect('dashboard')

            if not resolution_selection_form.is_valid():
                return render(
                    request,
                    'clearance/staff_task_action.html',
                    {
                        'task': task,
                        'form': form,
                        'resolution_selection_form': resolution_selection_form,
                    }
                )

            selected_options = (
                resolution_selection_form.cleaned_data['resolution_options']
            )

        # 8. Process the decision inside a database transaction
        with transaction.atomic():

            locked_task = get_object_or_404(
                ClearanceTask.objects.select_for_update().filter(
                    assignment__staff=staff,
                    assignment__is_active=True
                ),
                task_id=task_id
            )

            if locked_task.task_status not in [
                'Pending',
                'Evidence Rejected'
            ]:
                messages.error(
                    request,
                    'This task has already been reviewed.'
                )
                return redirect('dashboard')

            was_evidence_rejected = (
                locked_task.task_status == 'Evidence Rejected'
            )

            # Retrieve the latest student response
            latest_response = (
                locked_task.student_responses
                .order_by('-submitted_at', '-response_id')
                .first()
            )

            if action_type == 'Evidence Rejected' and not latest_response:
                messages.error(
                    request,
                    'There is no student evidence available to reject.'
                )
                return redirect('dashboard')

            # 9. Validate and attach selected resolution options
            if action_type == 'Evidence Rejected':

                selected_option_ids = [
                    option.option_id for option in selected_options
                ]

                valid_options = ClearanceResolutionOption.objects.filter(
                    option_id__in=selected_option_ids,
                    office=locked_task.office,
                    is_active=True
                )

                if valid_options.count() != len(selected_option_ids):
                    messages.error(
                        request,
                        'One or more selected resolution options are no longer available.'
                    )
                    return redirect('dashboard')

                locked_task.resolution_options.set(valid_options)

            elif not (
                action_type == 'Approved' and was_evidence_rejected
            ):
                # Do not remove the resolution options when the librarian
                # approves a previously evidence-rejected task.
                locked_task.resolution_options.clear()

            # 10. Record the officer's decision
            ClearanceAction.objects.create(
                task=locked_task,
                officer=request.user,
                action_type=action_type,
                remarks=remarks
            )

            # 11. Update the latest student response
            if latest_response:

                if action_type == 'Approved' and not was_evidence_rejected:
                    latest_response.response_status = 'Accepted'

                elif action_type == 'Evidence Rejected':
                    latest_response.response_status = 'Rejected'

                elif action_type == 'Returned':
                    latest_response.response_status = 'Needs Further Action'

                # Preserve the original Rejected status when the officer
                # approves the task after physical resolution or payment.
                latest_response.save(
                    update_fields=['response_status']
                )

            # 12. Update the clearance task
            locked_task.task_status = action_type

            if action_type == 'Approved':
                locked_task.completed_at = timezone.now()
            else:
                locked_task.completed_at = None

            locked_task.save(
                update_fields=['task_status', 'completed_at']
            )

            # 13. Update the overall clearance request

            required_offices = [
                'Department / HOD',
                'Dean of School',
                'Dean of Students',
                'Library',
                'Finance',
            ]

            required_office_tasks = (
                locked_task.request.clearance_tasks.filter(
                    office__office_name__in=required_offices
                )
            )

            approved_office_count = (
                required_office_tasks.filter(
                    task_status='Approved'
                )
                .values('office_id')
                .distinct()
                .count()
            )

            all_required_offices_exist = (
                required_office_tasks
                .values('office_id')
                .distinct()
                .count() == len(required_offices)
            )

            if all_required_offices_exist and approved_office_count == len(required_offices):

                locked_task.request.request_status = (
                    'Ready for Registrar Review'
                )

            else:

                locked_task.request.request_status = 'Pending'

            locked_task.request.save(
                update_fields=['request_status']
            )

    # 14. Display the task review page
    return render(
        request,
        'clearance/staff_task_action.html',
        {
            'task': task,
            'form': form,
            'resolution_selection_form': resolution_selection_form,
        }
    )



@login_required
def student_task_response(request, task_id):

    # 1. Only students can access their clearance tasks
    if not hasattr(request.user, 'student_profile'):
        messages.error(
            request,
            'Only students can access this page.'
        )
        return redirect('dashboard')

    student = request.user.student_profile

    # 2. Retrieve a task belonging to this student
    task = get_object_or_404(
        ClearanceTask.objects.select_related(
            'request__student',
            'request__cycle',
            'office'
        ).prefetch_related(
            'actions',
            'student_responses',
            'resolution_options'
        ),
        task_id=task_id,
        request__student=student
    )

    # 3. Allow students to view Returned and Evidence Rejected tasks
    if task.task_status not in ['Returned', 'Evidence Rejected']:
        messages.error(
            request,
            'This clearance task does not currently require your response.'
        )
        return redirect('dashboard')

    # 4. Handle Evidence Rejected tasks
    if task.task_status == 'Evidence Rejected':

        # Display only resolution options selected by the officer
        resolution_options = task.resolution_options.filter(
            is_active=True
        ).order_by('display_order', 'option_title')

        return render(
            request,
            'clearance/student_task_response.html',
            {
                'task': task,
                'form': None,
                'resolution_options': resolution_options,
            }
        )

    # 5. Prepare the response form for Returned tasks
    form = StudentClearanceResponseForm(
        request.POST or None,
        request.FILES or None
    )

    # 6. Process the student's response
    if request.method == 'POST' and form.is_valid():

        with transaction.atomic():

            # Lock the task while processing the response
            locked_task = get_object_or_404(
                ClearanceTask.objects.select_for_update().filter(
                    request__student=student
                ),
                task_id=task_id
            )

            # Confirm that the task is still Returned
            if locked_task.task_status != 'Returned':
                messages.error(
                    request,
                    'This task is no longer awaiting your response.'
                )
                return redirect('dashboard')

            # Save the student's explanation and document
            StudentClearanceResponse.objects.create(
                task=locked_task,
                student=student,
                response_text=form.cleaned_data['response_text'],
                supporting_document=form.cleaned_data.get(
                    'supporting_document'
                )
            )

            # Reopen the task for the assigned officer
            locked_task.task_status = 'Pending'
            locked_task.completed_at = None

            locked_task.save(
                update_fields=['task_status', 'completed_at']
            )

            # Update the overall clearance application
            locked_task.request.request_status = 'Pending'

            locked_task.request.save(
                update_fields=['request_status']
            )

        messages.success(
            request,
            'Your response has been submitted successfully. '
            'The responsible officer will review it.'
        )

        return redirect('dashboard')

    # 7. Display the response page
    return render(
        request,
        'clearance/student_task_response.html',
        {
            'task': task,
            'form': form,
            'resolution_options': None,
        }
    )


@login_required
def manage_resolution_options(request):

    # 1. Only authorised staff can manage resolution options
    if not hasattr(request.user, 'staff_profile'):
        messages.error(
            request,
            'Only authorised staff can manage resolution options.'
        )
        return redirect('dashboard')

    staff = request.user.staff_profile

    # 2. Find the offices assigned to this staff member
    assignments = OfficerAssignment.objects.filter(
        staff=staff,
        is_active=True
    ).select_related('office')

    offices = ClearanceOffice.objects.filter(
        office_id__in=assignments.values_list('office_id', flat=True),
        is_active=True
    ).distinct()

    # 3. Retrieve the selected office
    office_id = request.GET.get('office')

    if not office_id:

        if offices.count() == 1:
            office = offices.first()

        else:
            return render(
                request,
                'clearance/manage_resolution_options.html',
                {
                    'offices': offices,
                    'selected_office': None,
                    'options': None,
                    'form': None,
                }
            )

    else:
        office = get_object_or_404(
            offices,
            office_id=office_id
        )

    # 4. Retrieve options belonging to this office
    options = ClearanceResolutionOption.objects.filter(
        office=office
    ).order_by('display_order', 'option_title')

    # 5. Process a new resolution option
    form = ClearanceResolutionOptionForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():

        option = form.save(commit=False)
        option.office = office
        option.save()

        messages.success(
            request,
            'Resolution option added successfully.'
        )

        return redirect(
            f'{request.path}?office={office.office_id}'
        )

    # 6. Display the management page
    return render(
        request,
        'clearance/manage_resolution_options.html',
        {
            'offices': offices,
            'selected_office': office,
            'options': options,
            'form': form,
        }
    )


@login_required
def edit_resolution_option(request, option_id):

    # 1. Only staff members can edit resolution options
    if not hasattr(request.user, 'staff_profile'):
        messages.error(
            request,
            'Only authorised staff can edit resolution options.'
        )
        return redirect('dashboard')

    staff = request.user.staff_profile

    # 2. Retrieve the option only if it belongs to an assigned office
    option = get_object_or_404(
        ClearanceResolutionOption.objects.filter(
            office__in=ClearanceOffice.objects.filter(
                office_id__in=OfficerAssignment.objects.filter(
                    staff=staff,
                    is_active=True
                ).values_list('office_id', flat=True)
            )
        ),
        option_id=option_id
    )

    # 3. Prepare the form using the existing option
    form = ClearanceResolutionOptionForm(
        request.POST or None,
        instance=option
    )

    # 4. Save the changes
    if request.method == 'POST' and form.is_valid():

        form.save()

        messages.success(
            request,
            'Resolution option updated successfully.'
        )

        return redirect(
            f'/clearance/resolution-options/?office={option.office.office_id}'
        )

    # 5. Display the editing page
    return render(
        request,
        'clearance/edit_resolution_option.html',
        {
            'option': option,
            'form': form,
        }
    )



@login_required
def registrar_dashboard(request):

    # Get the Registrar office
    registrar_office = get_object_or_404(
        ClearanceOffice,
        office_name='Registrar',
        is_active=True
    )

    # Confirm Registrar authorization
    registrar_assignment = OfficerAssignment.objects.filter(
        staff__user=request.user,
        office=registrar_office,
        is_active=True
    ).first()

    if not registrar_assignment:
        messages.error(
            request,
            'You are not authorised to access the Registrar dashboard.'
        )
        return redirect('home')

    # Students awaiting Registrar review
    pending_reviews = ClearanceRequest.objects.filter(
        request_status='Ready for Registrar Review'
    ).select_related(
        'student',
        'cycle',
        'student__programme'
    ).order_by('-submitted_at')

    # Applications returned for correction
    returned_applications = ClearanceRequest.objects.filter(
        request_status='Returned for Correction'
    ).select_related(
        'student',
        'cycle',
        'student__programme'
    ).order_by('-submitted_at')

    # Applications approved by the Registrar
    approved_applications = ClearanceRequest.objects.filter(
        request_status='Registrar Approved'
    ).select_related(
        'student',
        'cycle',
        'student__programme'
    ).order_by('-submitted_at')

    # Payments awaiting Registrar verification
    pending_payments = GraduationPayment.objects.filter(
        payment_status='Pending Verification'
    ).select_related(
        'clearance_request__student',
        'clearance_request__cycle',
        'clearance_request__student__programme'
    ).order_by('-received_at')


    # Payments confirmed by the Registrar
    confirmed_payments = GraduationPayment.objects.filter(
        payment_status='Confirmed'
    ).select_related(
        'clearance_request__student',
        'clearance_request__cycle',
        'clearance_request__student__programme'
    ).order_by('-received_at')


    # Payments flagged by the Registrar
    flagged_payments = GraduationPayment.objects.filter(
        payment_status='Flagged'
    ).select_related(
        'clearance_request__student',
        'clearance_request__cycle',
        'clearance_request__student__programme'
    ).order_by('-received_at')

    context = {
            'pending_reviews': pending_reviews,
            'returned_applications': returned_applications,
            'approved_applications': approved_applications,
    
            'pending_payments': pending_payments,
            'confirmed_payments': confirmed_payments,
            'flagged_payments': flagged_payments,
    }
    # Display Registrar dashboard
    return render(
        request,
        'clearance/registrar_dashboard.html',
        context
    )

@login_required
def upload_graduands(request):

    # 1. Confirm that the logged-in user is an authorised Registrar
    registrar_office = get_object_or_404(
        ClearanceOffice,
        office_name='Registrar',
        is_active=True
    )

    registrar_assignment = OfficerAssignment.objects.filter(
        staff__user=request.user,
        office=registrar_office,
        is_active=True
    ).first()

    if not registrar_assignment:
        messages.error(
            request,
            'You are not authorised to upload graduands.'
        )
        return redirect('home')

    # 2. Prepare the upload form
    form = GraduandUploadForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():

        cycle = form.cleaned_data['graduation_cycle']
        uploaded_file = form.cleaned_data['graduand_file']

        try:
            file_content = uploaded_file.read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(file_content))

            required_columns = {
                'registration_number',
                'first_name',
                'last_name',
                'email',
                'admission_year',
                'study_status',
                'programme_code',
            }

            if not reader.fieldnames or not required_columns.issubset(
                set(reader.fieldnames)
            ):
                messages.error(
                    request,
                    'The CSV file is missing one or more required columns.'
                )
                return redirect('registrar_dashboard')

            imported = 0
            skipped = 0
            errors = []

            # 3. Process each student in the CSV file
            for row_number, row in enumerate(reader, start=2):

                registration_number = (
                    row.get('registration_number') or ''
                ).strip()

                first_name = (row.get('first_name') or '').strip()
                last_name = (row.get('last_name') or '').strip()
                email = (row.get('email') or '').strip()
                study_status = (row.get('study_status') or '').strip()
                programme_code = (
                    row.get('programme_code') or ''
                ).strip()

                try:
                    admission_year = int(
                        row.get('admission_year', '').strip()
                    )

                    if not all([
                        registration_number,
                        first_name,
                        last_name,
                        email,
                        study_status,
                        programme_code,
                    ]):
                        raise ValueError('One or more fields are empty.')

                    validate_email(email)

                    if len(registration_number) > 50:
                        raise ValueError(
                            'Registration number is too long.'
                        )

                    if len(first_name) > 100 or len(last_name) > 100:
                        raise ValueError('Student name is too long.')

                    if admission_year < 1900:
                        raise ValueError('Invalid admission year.')

                    programme = Programme.objects.get(
                        programme_code__iexact=programme_code,
                        is_active=True
                    )

                    # Check whether this student already exists
                    student = StudentProfile.objects.filter(
                        registration_number=registration_number
                    ).first()

                    if student is None:

                        # Prevent duplicate usernames and email addresses
                        if User.objects.filter(
                            username=registration_number
                        ).exists():
                            raise ValueError(
                                'This username already exists.'
                            )

                        if User.objects.filter(email__iexact=email).exists():
                            raise ValueError(
                                'This email address already exists.'
                            )

                        # Create the student account
                        user = User.objects.create_user(
                            username=registration_number,
                            email=email,
                            password=None,
                            is_active=True
                        )

                        # Create the academic student profile
                        student = StudentProfile.objects.create(
                            user=user,
                            registration_number=registration_number,
                            first_name=first_name,
                            last_name=last_name,
                            admission_year=admission_year,
                            study_status=study_status,
                            programme=programme
                        )

                    # Check whether eligibility already exists
                    if GraduationEligibility.objects.filter(
                        student=student,
                        cycle=cycle
                    ).exists():
                        skipped += 1
                        errors.append(
                            f'Row {row_number}: Student already has '
                            f'an eligibility record for this cycle.'
                        )
                        continue

                    # Add the student to the official graduand list
                    GraduationEligibility.objects.create(
                        student=student,
                        cycle=cycle,
                        eligibility_status='Approved',
                        approved_by=request.user,
                        remarks='Added through the official graduand list upload.'
                    )

                    imported += 1

                except (
                    ValueError,
                    ValidationError,
                    Programme.DoesNotExist,
                    Programme.MultipleObjectsReturned
                ) as error:

                    skipped += 1
                    errors.append(
                        f'Row {row_number}: {error}'
                    )

            # 4. Display the import results
            messages.success(
                request,
                f'{imported} graduand record(s) imported successfully.'
            )

            if skipped:
                messages.warning(
                    request,
                    f'{skipped} row(s) were skipped. '
                    + ' | '.join(errors[:5])
                )

        except UnicodeDecodeError:
            messages.error(
                request,
                'The file could not be read. Save it as a UTF-8 CSV file.'
            )

        return redirect('registrar_dashboard')

    return render(
        request,
        'clearance/upload_graduands.html',
        {'form': form}
    )



@login_required
def registrar_review_detail(request, request_id):

    # Find the active Registrar office
    registrar_office = get_object_or_404(
        ClearanceOffice,
        office_name='Registrar',
        is_active=True
    )

    # Check Registrar authorization
    registrar_assignment = OfficerAssignment.objects.filter(
        staff__user=request.user,
        office=registrar_office,
        is_active=True
    ).first()

    if not registrar_assignment:
        messages.error(
            request,
            'You are not authorised to access this page.'
        )
        return redirect('home')

    # Retrieve the student's clearance request
    clearance_request = get_object_or_404(
        ClearanceRequest.objects.select_related(
            'student',
            'cycle'
        ),
        request_id=request_id,
        request_status='Ready for Registrar Review'
    )

    # Process the Registrar's decision
    if request.method == 'POST':

        decision = request.POST.get('decision')
        remarks = request.POST.get('remarks', '').strip()

        if decision not in ['Approved', 'Returned for Correction']:
            messages.error(request, 'Invalid Registrar decision.')
            return redirect(
                'registrar_review_detail',
                request_id=request_id
            )

        if not remarks:
            messages.error(
                request,
                'Please provide remarks explaining your decision.'
            )
            return redirect(
                'registrar_review_detail',
                request_id=request_id
            )

        # Create or update the Registrar Review record
        RegistrarReview.objects.update_or_create(
            review=clearance_request,
            defaults={
                'reviewed_by': registrar_assignment.staff,
                'review_status': decision,
                'remarks': remarks,
                'reviewed_at': timezone.now(),
            }
        )

        # Update the clearance request status
        if decision == 'Approved':
            clearance_request.request_status = 'Registrar Approved'
            messages.success(
                request,
                'The student application has been approved by the Registrar.'
            )

        else:
            clearance_request.request_status = 'Returned for Correction'
            messages.success(
                request,
                'The application has been returned for correction.'
            )

        clearance_request.save(update_fields=['request_status'])

        return redirect('registrar_dashboard')

    # Retrieve the five compulsory clearance tasks
    clearance_tasks = clearance_request.clearance_tasks.select_related(
        'office',
        'assignment'
    ).order_by('office__office_name')

    context = {
        'clearance_request': clearance_request,
        'clearance_tasks': clearance_tasks,
    }

    return render(
        request,
        'clearance/registrar_review_detail.html',
        context
    )


@login_required
def registrar_verify_payment(request, payment_id):
    if request.method != 'POST':
        return redirect('registrar_dashboard')

    registrar_assignment = OfficerAssignment.objects.filter(
        staff__user=request.user,
        office__office_name='Registrar',
        is_active=True
    ).first()

    if not registrar_assignment:
        messages.error(request, 'You are not authorised to verify graduation payments.')
        return redirect('registrar_dashboard')

    payment = get_object_or_404(
        GraduationPayment,
        payment_id=payment_id
    )

    if payment.payment_status != 'Pending Verification':
        messages.warning(request, 'This payment has already been processed.')
        return redirect('registrar_dashboard')

    action = request.POST.get('action')
    remarks = request.POST.get('remarks', '').strip()

    if action == 'confirm':
        payment.payment_status = 'Confirmed'

    elif action == 'flag':
        if not remarks:
            messages.error(request, 'Please provide a reason for flagging this payment.')
            return redirect('registrar_dashboard')

        payment.payment_status = 'Flagged'

    else:
        messages.error(request, 'Invalid payment action.')
        return redirect('registrar_dashboard')

    payment.verified_by = registrar_assignment.staff
    payment.verified_at = timezone.now()
    payment.remarks = remarks
    payment.save()

    messages.success(request, 'Payment verification recorded successfully.')

    return redirect('registrar_dashboard')
