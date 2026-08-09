from django import forms
from .models import BloodRequest, RequestResponse
from users.models import BLOOD_GROUP_CHOICES

class BloodRequestForm(forms.ModelForm):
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
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Full Address'}),
            'urgency': forms.Select(attrs={'class': 'form-select'}),
            'required_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'contact_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Person Name'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Mobile Number'}),
            'additional_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Any specific blood component or emergency instructions'}),
        }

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
