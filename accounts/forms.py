
from django import forms
from django.contrib.auth.password_validation import validate_password


class SetPasswordForm(forms.Form):

    new_password = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(),
        validators=[validate_password]
    )

    confirm_password = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput()
    )

    def clean(self):
        cleaned_data = super().clean()

        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if new_password and confirm_password:
            if new_password != confirm_password:
                raise forms.ValidationError(
                    'The passwords do not match.'
                )

        return cleaned_data
