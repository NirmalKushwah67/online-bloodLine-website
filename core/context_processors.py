from core.constants import TARGET_CITIES


def global_stats(request):
    """Global template context processor for site-wide statistics."""
    try:
        from donors.models import DonorProfile
        from blood_requests.models import BloodRequest
        from hospitals.models import Hospital

        total_donors = DonorProfile.objects.filter(is_available=True).count()
        active_requests = BloodRequest.objects.filter(status='ACTIVE').count()
        total_hospitals = Hospital.objects.count()
        fulfilled_requests = BloodRequest.objects.filter(status='FULFILLED').count()
    except Exception:
        total_donors = 0
        active_requests = 0
        total_hospitals = 0
        fulfilled_requests = 0

    return {
        'STAT_TOTAL_DONORS': total_donors,
        'STAT_ACTIVE_REQUESTS': active_requests,
        'STAT_TOTAL_HOSPITALS': total_hospitals,
        'STAT_FULFILLED_REQUESTS': fulfilled_requests,
        'TARGET_CITIES': TARGET_CITIES,
    }
