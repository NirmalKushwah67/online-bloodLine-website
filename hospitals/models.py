from django.db import models
from users.models import BLOOD_GROUP_CHOICES

HOSPITAL_TYPE_CHOICES = [
    ('GOVERNMENT', 'Government Hospital'),
    ('PRIVATE', 'Private Multispecialty Hospital'),
    ('BLOOD_BANK', 'Regional Blood Bank'),
    ('CLINIC', 'Medical Center / Clinic'),
]

class Hospital(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    hospital_type = models.CharField(
        max_length=20, choices=HOSPITAL_TYPE_CHOICES, default='PRIVATE'
    )
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100, default='State')
    address = models.TextField()
    contact_phone = models.CharField(max_length=20)
    emergency_phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    operates_24_7 = models.BooleanField(default=True, verbose_name="24/7 Emergency Service")
    image = models.ImageField(upload_to='hospitals/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Hospital & Blood Bank'
        verbose_name_plural = 'Hospitals & Blood Banks'

    def __str__(self):
        return f"{self.name} ({self.city})"

class BloodStock(models.Model):
    hospital = models.ForeignKey(
        Hospital, on_delete=models.CASCADE, related_name='stock_levels'
    )
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUP_CHOICES)
    units_available = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('hospital', 'blood_group')
        verbose_name = 'Blood Stock Level'
        verbose_name_plural = 'Blood Stock Levels'

    def __str__(self):
        return f"{self.hospital.name} - {self.blood_group}: {self.units_available} units"
