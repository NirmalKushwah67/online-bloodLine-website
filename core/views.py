from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Count, Q
from core.forms import ContactForm
from core.rate_limit import is_rate_limited
from donors.models import DonorProfile
from blood_requests.models import BloodRequest, order_requests_by_urgency
from hospitals.models import Hospital

def home_view(request):
    recent_requests = order_requests_by_urgency(BloodRequest.objects.filter(status='ACTIVE'))[:6]
    featured_hospitals = Hospital.objects.prefetch_related('stock_levels').order_by('-created_at')[:4]
    total_donors_count = DonorProfile.objects.filter(is_available=True).count()
    active_requests_count = BloodRequest.objects.filter(status='ACTIVE').count()
    fulfilled_requests_count = BloodRequest.objects.filter(status='FULFILLED').count()

    context = {
        'recent_requests': recent_requests,
        'featured_hospitals': featured_hospitals,
        'total_donors_count': total_donors_count,
        'active_requests_count': active_requests_count,
        'fulfilled_requests_count': fulfilled_requests_count,
    }
    return render(request, 'core/home.html', context)

def about_view(request):
    return render(request, 'core/about.html')

def contact_view(request):
    if request.method == 'POST':
        if is_rate_limited(request, 'contact', limit=5, window_seconds=900):
            messages.error(request, "Too many messages sent. Please wait before trying again.")
            return render(request, 'core/contact.html', {'form': ContactForm()}, status=429)

        form = ContactForm(request.POST)
        if form.is_valid():
            contact_msg = form.save()
            messages.success(request, f"Thank you {contact_msg.name}! Your message has been sent successfully.")
            return redirect('core:contact')
        messages.error(request, "Please correct the highlighted errors below.")
    else:
        form = ContactForm()
    return render(request, 'core/contact.html', {'form': form})

def map_view(request):
    return render(request, 'core/map.html')

def error_400(request, exception=None):
    return render(request, 'errors/400.html', status=400)

def error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)

def error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)

def error_500(request):
    return render(request, 'errors/500.html', status=500)
