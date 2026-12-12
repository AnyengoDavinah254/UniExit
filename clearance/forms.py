
from django import forms
from django.forms import modelformset_factory

from .models import ClearanceResolutionOption
from academics.models import GraduationCycle


class ClearanceActionForm(forms.Form):

    action_type = forms.ChoiceField(
        choices=[
            ('Approved', 'Approve'),
            ('Returned', 'Return for More Information'),
        ],
        widget=forms.RadioSelect
    )

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Explain your decision here...'
        })
    )

    def __init__(self, *args, has_student_response=False, **kwargs):
        super().__init__(*args, **kwargs)

        if has_student_response:
            self.fields['action_type'].choices = [
                ('Approved', 'Approve Evidence'),
                ('Evidence Rejected', 'Reject Evidence'),
                ('Returned', 'Request More Information'),
            ]

    def clean(self):
        cleaned_data = super().clean()

        action_type = cleaned_data.get('action_type')
        remarks = cleaned_data.get('remarks')

        if action_type in ['Returned', 'Evidence Rejected'] and not remarks:
            self.add_error(
                'remarks',
                'Please explain why this action is being taken.'
            )

        return cleaned_data


class StudentClearanceResponseForm(forms.Form):

    response_text = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'rows': 5,
            'placeholder': 'Explain how you have addressed the clearance issue...'
        }),
        label='Your Response'
    )

    supporting_document = forms.FileField(
        required=False,
        label='Attach Supporting Evidence',
        help_text='Optional: Upload a supporting document.'
    )



class ClearanceResolutionOptionForm(forms.ModelForm):

    class Meta:
        model = ClearanceResolutionOption

        fields = [
            'option_title',
            'option_description',
            'student_instructions',
            'resolution_method',
            'requires_officer_verification',
            'display_order',
        ]

        widgets = {
            'option_title': forms.TextInput(attrs={
                'placeholder': 'Enter the resolution option title'
            }),

            'option_description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Describe this alternative solution...'
            }),

            'student_instructions': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Explain what the student should do...'
            }),

            'display_order': forms.NumberInput(attrs={
                'min': 0
            }),
        }




class ResolutionOptionSelectionForm(forms.Form):

    resolution_options = forms.ModelMultipleChoiceField(
        queryset=ClearanceResolutionOption.objects.none(),
        required=True,
        widget=forms.CheckboxSelectMultiple,
        label='Select Alternative Resolution Options',
        help_text='Select all the resolution options relevant to this student.'
    )

    def __init__(self, *args, office=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['resolution_options'].queryset = (
            ClearanceResolutionOption.objects.filter(
                office=office,
                is_active=True
            ).order_by('display_order', 'option_title')
        )


ClearanceResolutionOptionFormSet = modelformset_factory(
    ClearanceResolutionOption,
    form=ClearanceResolutionOptionForm,
    extra=3,
    can_delete=True
)


class GraduandUploadForm(forms.Form):

    graduation_cycle = forms.ModelChoiceField(
        queryset=GraduationCycle.objects.all(),
        label='Graduation Cycle',
        empty_label='Select Graduation Cycle'
    )

    graduand_file = forms.FileField(
        label='Upload Official Graduand List',
        help_text='Upload a CSV file containing the official graduand records.'
    )

    def clean_graduand_file(self):

        file = self.cleaned_data['graduand_file']

        if not file.name.lower().endswith('.csv'):
            raise forms.ValidationError(
                'Please upload a CSV file.'
            )

        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                'The file must not exceed 5 MB.'
            )

        return file
