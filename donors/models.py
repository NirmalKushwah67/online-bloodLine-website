from datetime import timedelta
from django.db import models
from django.conf import settings
from django.utils import timezone
from users.models import BLOOD_GROUP_CHOICES

GENDER_CHOICES = [
    ('M', 'Male'),
    ('F', 'Female'),
    ('O', 'Other'),
]

DONATION_STATUS_CHOICES = [
    ('COMPLETED', 'Completed'),
    ('SCHEDULED', 'Scheduled'),
    ('CANCELLED', 'Cancelled'),
]

class DonorProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='donor_profile'
    )
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUP_CHOICES)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, default='')
    date_of_birth = models.DateField(blank=True, null=True)
    is_available = models.BooleanField(default=True, verbose_name="Available to Donate")
    last_donation_date = models.DateField(blank=True, null=True)
    total_donations = models.PositiveIntegerField(default=0)
    city = models.CharField(max_length=100, db_index=True)
    address = models.TextField(blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    medical_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Donor Profile'
        verbose_name_plural = 'Donor Profiles'

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.blood_group}) - {self.city}"

    @property
    def cooldown_days(self):
        return 90 if self.gender == 'M' else 120

    @property
    def next_eligible_date(self):
        if not self.last_donation_date:
            return None
        return self.last_donation_date + timedelta(days=self.cooldown_days)

    @property
    def is_eligible_by_gap(self):
        next_date = self.next_eligible_date
        if not next_date:
            return True
        return timezone.localdate() >= next_date

    @property
    def can_donate(self):
        return self.is_available and self.is_eligible_by_gap

class DonationRecord(models.Model):
    donor = models.ForeignKey(
        DonorProfile, on_delete=models.CASCADE, related_name='donations'
    )
    hospital_name = models.CharField(max_length=200)
    donation_date = models.DateField()
    units_donated = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20, choices=DONATION_STATUS_CHOICES, default='COMPLETED'
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-donation_date']
        verbose_name = 'Donation Record'
        verbose_name_plural = 'Donation Records'

    def __str__(self):
        return f"{self.donor.user.username} - {self.units_donated} unit(s) on {self.donation_date}"
