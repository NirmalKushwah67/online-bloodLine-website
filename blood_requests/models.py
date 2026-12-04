from django.db import models
from django.db.models import Case, IntegerField, Value, When
from django.conf import settings
from users.models import BLOOD_GROUP_CHOICES

URGENCY_ORDER_EXPRESSION = Case(
    When(urgency='EMERGENCY', then=Value(1)),
    When(urgency='HIGH', then=Value(2)),
    When(urgency='MEDIUM', then=Value(3)),
    When(urgency='LOW', then=Value(4)),
    default=Value(5),
    output_field=IntegerField(),
)


def order_requests_by_urgency(queryset):
    """Order BloodRequest queryset by clinical urgency (Emergency -> Low), then newest."""
    return queryset.annotate(urgency_rank=URGENCY_ORDER_EXPRESSION).order_by('urgency_rank', '-created_at')

URGENCY_CHOICES = [
    ('LOW', 'Low (Routine)'),
    ('MEDIUM', 'Medium (Within 48 Hours)'),
    ('HIGH', 'High (Within 24 Hours)'),
    ('EMERGENCY', 'CRITICAL EMERGENCY (Immediate)'),
]

STATUS_CHOICES = [
    ('PENDING', 'Pending Approval'),
    ('ACTIVE', 'Active & Searching'),
    ('FULFILLED', 'Fulfilled'),
    ('CANCELLED', 'Cancelled'),
]

RESPONSE_STATUS_CHOICES = [
    ('OFFERED', 'Offered to Donate'),
    ('ACCEPTED', 'Accepted by Requester'),
    ('COMPLETED', 'Donation Completed'),
    ('DECLINED', 'Declined'),
]

class BloodRequest(models.Model):
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blood_requests'
    )
    patient_name = models.CharField(max_length=150)
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUP_CHOICES, db_index=True)
    units_required = models.PositiveIntegerField(default=1)
    hospital_name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, db_index=True)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    urgency = models.CharField(max_length=20, choices=URGENCY_CHOICES, default='HIGH')
    required_date = models.DateField()
    contact_name = models.CharField(max_length=100)
    contact_phone = models.CharField(max_length=15)
    additional_notes = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Blood Request'
        verbose_name_plural = 'Blood Requests'

    def __str__(self):
        return f"{self.patient_name} - {self.blood_group} ({self.units_required} unit(s)) at {self.city}"

class RequestResponse(models.Model):
    blood_request = models.ForeignKey(
        BloodRequest, on_delete=models.CASCADE, related_name='responses'
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='request_responses'
    )
    message = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20, choices=RESPONSE_STATUS_CHOICES, default='OFFERED'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('blood_request', 'donor')

    def __str__(self):
        return f"{self.donor.username} responded to Request #{self.blood_request.id}"
