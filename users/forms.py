import os
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from PIL import Image, UnidentifiedImageError
from core.validators import validate_adult_dob
from .models import User

PUBLIC_USER_TYPE_CHOICES = [
    ('DONOR', 'Blood Donor'),
    ('REQUESTER', 'Blood Requester'),
]

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_PROFILE_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


class UserRegistrationForm(forms.ModelForm):
    user_type = forms.ChoiceField(
        choices=PUBLIC_USER_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Create a secure password (min 8 characters)'
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        })
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email', 'phone_number',
            'user_type', 'blood_group', 'city', 'address', 'date_of_birth'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}),
            'user_type': forms.Select(attrs={'class': 'form-select'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Full Address'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone:
            phone_digits = ''.join(filter(str.isdigit, phone))
            if len(phone_digits) < 10:
                raise forms.ValidationError("Please enter a valid 10-digit phone number.")
        return phone

    def clean_user_type(self):
        user_type = self.cleaned_data.get('user_type')
        allowed = {choice[0] for choice in PUBLIC_USER_TYPE_CHOICES}
        if user_type not in allowed:
            raise forms.ValidationError("Invalid account type selected.")
        return user_type

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob:
            validate_adult_dob(dob)
        return dob

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")

        return cleaned_data

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username or Email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'city', 'address', 'profile_picture']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.webp'}),
        }

    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')
        if not image or not hasattr(image, 'size'):
            return image

        if image.size > MAX_PROFILE_IMAGE_BYTES:
            raise forms.ValidationError("Profile picture must be 2 MB or smaller.")

        ext = os.path.splitext(image.name)[1].lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise forms.ValidationError("Only JPG, PNG, and WebP images are allowed.")

        try:
            pos = image.tell()
        except Exception:
            pos = None

        try:
            img = Image.open(image)
            img.verify()
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise forms.ValidationError("Unsupported image format. Use JPG, PNG, or WebP.")
        except (UnidentifiedImageError, OSError):
            raise forms.ValidationError("Invalid or corrupted image file.")
        finally:
            if pos is not None:
                image.seek(pos)

        return image
