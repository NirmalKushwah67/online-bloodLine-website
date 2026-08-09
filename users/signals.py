from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from donors.models import DonorProfile

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_update_user_donor_profile(sender, instance, created, **kwargs):
    if created and instance.user_type == 'DONOR':
        if not hasattr(instance, 'donor_profile'):
            DonorProfile.objects.create(
                user=instance,
                blood_group=instance.blood_group or 'O+',
                city=instance.city or 'City',
                address=instance.address or '',
                date_of_birth=instance.date_of_birth,
            )
