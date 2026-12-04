from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q

from .models import DonorProfile, DonationRecord
from .forms import DonorRegistrationForm, DonationRecordForm

def donor_search_view(request):
    blood_group = request.GET.get('blood_group', '').strip()
    city = request.GET.get('city', '').strip()
    if request.GET.get('submitted') == '1' or 'available_only' in request.GET:
        available_only = '1' if request.GET.get('available_only') == '1' else '0'
    else:
        available_only = '1'

    donors = DonorProfile.objects.select_related('user').all()

    if available_only == '1':
        donors = donors.filter(is_available=True)

    if blood_group:
        donors = donors.filter(blood_group=blood_group)

    if city:
        donors = donors.filter(city__icontains=city)

    paginator = Paginator(donors, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'selected_blood_group': blood_group,
        'selected_city': city,
        'available_only': available_only,
        'total_count': paginator.count,
    }
    return render(request, 'donors/search.html', context)

@login_required
def register_donor_view(request):
    user = request.user
    donor_profile = getattr(user, 'donor_profile', None)

    if request.method == 'POST':
        form = DonorRegistrationForm(request.POST, instance=donor_profile)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = user
            profile.save()
            user.user_type = 'DONOR'
            user.blood_group = profile.blood_group
            user.city = profile.city
            user.save()
            messages.success(request, "Your donor profile has been updated successfully!")
            return redirect('users:dashboard')
        else:
            messages.error(request, "Please check the form errors.")
    else:
        initial_data = {
            'blood_group': user.blood_group,
            'city': user.city,
            'address': user.address,
            'date_of_birth': user.date_of_birth,
        }
        form = DonorRegistrationForm(instance=donor_profile, initial=initial_data)

    return render(request, 'donors/register_donor.html', {
        'form': form,
        'donor_profile': donor_profile
    })

def donor_detail_view(request, pk):
    donor = get_object_or_404(DonorProfile.objects.select_related('user'), pk=pk)
    donations = donor.donations.filter(status='COMPLETED').order_by('-donation_date')
    can_view_private = request.user.is_authenticated and (
        request.user == donor.user or request.user.is_staff
    )
    can_view_contact = request.user.is_authenticated

    return render(request, 'donors/donor_detail.html', {
        'donor': donor,
        'donations': donations,
        'can_view_private': can_view_private,
        'can_view_contact': can_view_contact,
    })

@login_required
def toggle_availability_view(request):
    if request.method == 'POST':
        donor_profile = getattr(request.user, 'donor_profile', None)
        if donor_profile:
            donor_profile.is_available = not donor_profile.is_available
            donor_profile.save()
            status_str = "Available" if donor_profile.is_available else "Unavailable"
            messages.success(request, f"Your donation status is now set to: {status_str}")
        else:
            messages.error(request, "Please complete your donor profile first.")
    return redirect('users:dashboard')
