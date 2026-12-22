import os
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from PIL import Image, UnidentifiedImageError
from core.constants import CITY_CHOICES, build_city_choices
from core.validators import validate_adult_dob
from .models import User, BLOOD_GROUP_CHOICES

PUBLIC_USER_TYPE_CHOICES = [
    ('DONOR', 'Blood Donor'),
    ('REQUESTER', 'Blood Requester'),
]

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_PROFILE_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


class UserRegistrationForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'}),
    )
    user_type = forms.ChoiceField(
        choices=PUBLIC_USER_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    blood_group = forms.ChoiceField(
        choices=[('', 'Select Blood Group')] + list(BLOOD_GROUP_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    city = forms.ChoiceField(
        choices=[('', 'Select City')] + list(CITY_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    date_of_birth = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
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
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Full Address'}),
        }

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if not email:
            raise forms.ValidationError("Email address is required.")
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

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
        if not dob:
            raise forms.ValidationError("Date of birth is required.")
        return validate_adult_dob(dob)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")

        if password:
            candidate_user = User(
                username=cleaned_data.get('username') or '',
                first_name=cleaned_data.get('first_name') or '',
                last_name=cleaned_data.get('last_name') or '',
                email=cleaned_data.get('email') or '',
            )
            try:
                validate_password(password, user=candidate_user)
            except DjangoValidationError as exc:
                for error in exc.error_list:
                    self.add_error('password', error)

        return cleaned_data

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username or Email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )

    def clean(self):
        identifier = (self.cleaned_data.get('username') or '').strip()
        password = self.cleaned_data.get('password')

        if identifier and password:
            resolved_username = identifier
            if not User.objects.filter(username=identifier).exists():
                email_matches = User.objects.filter(email__iexact=identifier)
                match_count = email_matches.count()
                if match_count == 1:
                    resolved_username = email_matches.first().username
                elif match_count > 1:
                    raise forms.ValidationError(
                        "Multiple accounts share this email address. Please sign in with your username."
                    )

            self.user_cache = authenticate(
                self.request, username=resolved_username, password=password
            )
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
            self.cleaned_data['username'] = resolved_username

        return self.cleaned_data

class UserProfileForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
    )
    city = forms.ChoiceField(
        choices=CITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'city', 'address', 'profile_picture']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.webp'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_city = getattr(self.instance, 'city', None)
        self.fields['city'].choices = build_city_choices(current_city, include_blank=True)

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if not email:
            raise forms.ValidationError("Email address is required.")
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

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
