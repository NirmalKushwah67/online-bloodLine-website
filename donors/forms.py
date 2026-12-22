from django import forms
from django.utils import timezone
from core.constants import CITY_CHOICES, build_city_choices
from core.validators import validate_adult_dob
from users.models import BLOOD_GROUP_CHOICES
from .models import DonorProfile, DonationRecord, GENDER_CHOICES

class DonorRegistrationForm(forms.ModelForm):
    blood_group = forms.ChoiceField(
        choices=[('', 'Select Blood Group')] + list(BLOOD_GROUP_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    gender = forms.ChoiceField(
        choices=[('', 'Select Gender')] + list(GENDER_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    date_of_birth = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    city = forms.ChoiceField(
        choices=[('', 'Select City')] + list(CITY_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = DonorProfile
        fields = [
            'blood_group', 'gender', 'date_of_birth', 'city', 'address',
            'is_available', 'last_donation_date', 'medical_notes'
        ]
        widgets = {
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Neighborhood / Area'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'last_donation_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'medical_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Any relevant health conditions or allergies'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_city = getattr(self.instance, 'city', None) or self.initial.get('city')
        self.fields['city'].choices = build_city_choices(current_city, include_blank=True)

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if not dob:
            raise forms.ValidationError("Date of birth is required.")
        return validate_adult_dob(dob)

    def clean_last_donation_date(self):
        last_date = self.cleaned_data.get('last_donation_date')
        if last_date and last_date > timezone.localdate():
            raise forms.ValidationError("Last donation date cannot be in the future.")
        return last_date

class DonationRecordForm(forms.ModelForm):
    class Meta:
        model = DonationRecord
        fields = ['hospital_name', 'donation_date', 'units_donated', 'status', 'notes']
        widgets = {
            'hospital_name': forms.TextInput(attrs={'class': 'form-control'}),
            'donation_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'units_donated': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
