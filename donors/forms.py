from django import forms
from core.validators import validate_adult_dob
from users.models import BLOOD_GROUP_CHOICES
from .models import DonorProfile, DonationRecord, GENDER_CHOICES

class DonorRegistrationForm(forms.ModelForm):
    class Meta:
        model = DonorProfile
        fields = [
            'blood_group', 'gender', 'date_of_birth', 'city', 'address',
            'is_available', 'last_donation_date', 'medical_notes'
        ]
        widgets = {
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Ahmedabad, Mumbai, Delhi'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Neighborhood / Area'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'last_donation_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'medical_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Any relevant health conditions or allergies'}),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob:
            validate_adult_dob(dob)
        return dob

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
