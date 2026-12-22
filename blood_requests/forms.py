from django import forms
from django.utils import timezone
from core.constants import CITY_CHOICES, build_city_choices
from .models import BloodRequest, RequestResponse
from users.models import BLOOD_GROUP_CHOICES

class BloodRequestForm(forms.ModelForm):
    city = forms.ChoiceField(
        choices=CITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = BloodRequest
        fields = [
            'patient_name', 'blood_group', 'units_required', 'hospital_name',
            'city', 'address', 'urgency', 'required_date', 'contact_name',
            'contact_phone', 'additional_notes'
        ]
        widgets = {
            'patient_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Patient Full Name'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'units_required': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
            'hospital_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Hospital / Clinic Name'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Full Address'}),
            'urgency': forms.Select(attrs={'class': 'form-select'}),
            'required_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'contact_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Person Name'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Mobile Number'}),
            'additional_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Any specific blood component or emergency instructions'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_city = getattr(self.instance, 'city', None) or self.initial.get('city')
        self.fields['city'].choices = build_city_choices(current_city)

    def clean_required_date(self):
        required_date = self.cleaned_data.get('required_date')
        if required_date and required_date < timezone.localdate():
            raise forms.ValidationError("Required date cannot be in the past.")
        return required_date

    def clean_units_required(self):
        units = self.cleaned_data.get('units_required')
        if units is None or units < 1:
            raise forms.ValidationError("Units required must be at least 1.")
        return units

class RequestResponseForm(forms.ModelForm):
    class Meta:
        model = RequestResponse
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Include your expected time of arrival or notes for the requester...'
            }),
        }
