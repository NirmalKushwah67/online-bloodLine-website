import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils.http import url_has_allowed_host_and_scheme

from core.rate_limit import is_rate_limited
from .models import User
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from donors.models import DonorProfile, DonationRecord
from blood_requests.models import BloodRequest, order_requests_by_urgency

logger = logging.getLogger(__name__)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('users:dashboard')

    if request.method == 'POST':
        if is_rate_limited(request, 'register', limit=5, window_seconds=900):
            messages.error(request, "Too many registration attempts. Please try again later.")
            return render(request, 'users/register.html', {'form': UserRegistrationForm()}, status=429)

        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save(commit=False)
                    user.set_password(form.cleaned_data['password'])
                    user.save()

                    # If registered as DONOR, ensure profile exists
                    if user.user_type == 'DONOR':
                        DonorProfile.objects.get_or_create(
                            user=user,
                            defaults={
                                'blood_group': user.blood_group or 'O+',
                                'city': user.city or 'Default City',
                                'address': user.address or '',
                                'date_of_birth': user.date_of_birth,
                                'is_available': True,
                            }
                        )

                    messages.success(
                        request, f"Welcome to BloodConnect+, {user.first_name or user.username}! Account created successfully."
                    )
                    login(request, user)
                    return redirect('users:dashboard')
            except Exception:
                logger.exception("User registration failed")
                messages.error(request, "Registration failed. Please try again.")
        else:
            messages.error(request, "Please correct the highlighted errors below.")
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('users:dashboard')

    if request.method == 'POST':
        if is_rate_limited(request, 'login', limit=5, window_seconds=300):
            messages.error(request, "Too many login attempts. Please wait 5 minutes and try again.")
            return render(request, 'users/login.html', {'form': UserLoginForm(request)}, status=429)

        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
                next_url = request.POST.get('next') or request.GET.get('next')
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect('users:dashboard')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid login credentials.")
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('core:home')

@login_required
def dashboard_view(request):
    user = request.user
    donor_profile = getattr(user, 'donor_profile', None)

    # User's own blood requests
    my_requests = BloodRequest.objects.filter(requester=user).order_by('-created_at')

    # Matching urgent active requests in user's city or for user's blood group
    matching_requests = []
    if donor_profile and donor_profile.is_available:
        matching_requests = order_requests_by_urgency(
            BloodRequest.objects.filter(
                status='ACTIVE',
                blood_group=donor_profile.blood_group
            ).exclude(requester=user)
        )[:5]

    # Donor history records if applicable
    donation_history = []
    if donor_profile:
        donation_history = DonationRecord.objects.filter(donor=donor_profile).order_by('-donation_date')

    context = {
        'donor_profile': donor_profile,
        'my_requests': my_requests,
        'matching_requests': matching_requests,
        'donation_history': donation_history,
    }
    return render(request, 'users/dashboard.html', context)

@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile details have been updated.")
            return redirect('users:profile')
        else:
            messages.error(request, "Failed to update profile. Please check the fields.")
    else:
        form = UserProfileForm(instance=user)

    donor_profile = getattr(user, 'donor_profile', None)

    return render(request, 'users/profile.html', {
        'form': form,
        'donor_profile': donor_profile,
    })
