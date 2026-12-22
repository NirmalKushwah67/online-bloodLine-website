from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

BLOOD_GROUP_CHOICES = [
    ('A+', 'A Positive (A+)'),
    ('A-', 'A Negative (A-)'),
    ('B+', 'B Positive (B+)'),
    ('B-', 'B Negative (B-)'),
    ('AB+', 'AB Positive (AB+)'),
    ('AB-', 'AB Negative (AB-)'),
    ('O+', 'O Positive (O+)'),
    ('O-', 'O Negative (O-)'),
]

USER_TYPE_CHOICES = [
    ('DONOR', 'Blood Donor'),
    ('REQUESTER', 'Blood Requester'),
    ('HOSPITAL', 'Hospital / Blood Bank Admin'),
    ('ADMIN', 'System Administrator'),
]

class User(AbstractUser):
    user_type = models.CharField(
        max_length=20, choices=USER_TYPE_CHOICES, default='DONOR'
    )
    hospital = models.ForeignKey(
        'hospitals.Hospital',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_users',
        help_text='Linked hospital or blood bank for HOSPITAL accounts (admin-only).',
    )
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    blood_group = models.CharField(
        max_length=5, choices=BLOOD_GROUP_CHOICES, blank=True, null=True
    )
    city = models.CharField(max_length=100, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profiles/', blank=True, null=True
    )
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        full_name = self.get_full_name()
        return full_name if full_name else self.username

    @property
    def is_donor(self):
        return self.user_type == 'DONOR' or hasattr(self, 'donor_profile')
