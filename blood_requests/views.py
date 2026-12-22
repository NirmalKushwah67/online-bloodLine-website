from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from core.constants import TARGET_CITIES, is_blood_group_compatible
from donors.models import DonorProfile, DonationRecord
from .models import BloodRequest, RequestResponse, order_requests_by_urgency
from .forms import BloodRequestForm, RequestResponseForm

ALLOWED_RESPONSE_TRANSITIONS = {
    'OFFERED': {'ACCEPTED', 'DECLINED'},
    'ACCEPTED': {'COMPLETED'},
    'DECLINED': set(),
    'COMPLETED': set(),
}

def request_list_view(request):
    blood_group = request.GET.get('blood_group', '').strip()
    city = request.GET.get('city', '').strip()
    urgency = request.GET.get('urgency', '').strip()
    status_filter = request.GET.get('status', 'ACTIVE').strip()

    requests_qs = BloodRequest.objects.select_related('requester').filter(city__in=TARGET_CITIES)

    if status_filter:
        requests_qs = requests_qs.filter(status=status_filter)

    if blood_group:
        requests_qs = requests_qs.filter(blood_group=blood_group)

    if city:
        requests_qs = requests_qs.filter(city__icontains=city)

    if urgency:
        requests_qs = requests_qs.filter(urgency=urgency)

    requests_qs = order_requests_by_urgency(requests_qs)

    paginator = Paginator(requests_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'selected_blood_group': blood_group,
        'selected_city': city,
        'selected_urgency': urgency,
        'selected_status': status_filter,
        'total_count': paginator.count,
    }
    return render(request, 'blood_requests/list.html', context)

@login_required
def create_request_view(request):
    if request.method == 'POST':
        form = BloodRequestForm(request.POST)
        if form.is_valid():
            blood_req = form.save(commit=False)
            blood_req.requester = request.user
            blood_req.save()
            messages.success(
                request, f"Emergency blood request for {blood_req.blood_group} has been posted successfully!"
            )
            return redirect('blood_requests:detail', pk=blood_req.pk)
        else:
            messages.error(request, "Please correct the highlighted form errors.")
    else:
        initial_data = {
            'contact_name': request.user.get_full_name() or request.user.username,
            'contact_phone': request.user.phone_number or '',
            'city': request.user.city or '',
        }
        form = BloodRequestForm(initial=initial_data)

    return render(request, 'blood_requests/create.html', {'form': form})

def request_detail_view(request, pk):
    blood_req = get_object_or_404(BloodRequest.objects.select_related('requester'), pk=pk)
    all_responses = blood_req.responses.select_related('donor').order_by('-created_at')
    total_responses_count = all_responses.count()

    user_has_responded = False
    user_response = None
    donor_cooldown_date = None
    offer_block_reason = None
    today = timezone.localdate()
    is_request_expired = blood_req.required_date < today

    if request.user.is_authenticated:
        user_response = all_responses.filter(donor=request.user).first()
        user_has_responded = user_response is not None
        if not user_has_responded and request.user != blood_req.requester and blood_req.status == 'ACTIVE':
            viewer_profile = DonorProfile.objects.filter(user=request.user).first()
            if is_request_expired:
                offer_block_reason = "This request has passed its required date and is no longer accepting offers."
            elif viewer_profile is None:
                offer_block_reason = "Please complete your donor profile (blood group, gender, city, and 18+ date of birth) before offering to donate."
            elif not is_blood_group_compatible(viewer_profile.blood_group, blood_req.blood_group):
                offer_block_reason = (
                    f"Blood group {viewer_profile.blood_group} is not red-cell compatible "
                    f"with recipient group {blood_req.blood_group}."
                )
            elif not viewer_profile.is_eligible_by_gap:
                donor_cooldown_date = viewer_profile.next_eligible_date
        if request.user == blood_req.requester or request.user.is_staff:
            visible_responses = list(all_responses)
        else:
            visible_responses = [user_response] if user_response else []
    else:
        visible_responses = []

    for resp in visible_responses:
        resp.show_donor_phone = (
            request.user.is_authenticated
            and request.user == blood_req.requester
            and resp.status in ('ACCEPTED', 'COMPLETED')
        )

    response_form = RequestResponseForm()
    can_view_requester_phone = request.user.is_authenticated and (
        request.user == blood_req.requester
        or request.user.is_staff
        or (user_response is not None and user_response.status in ('ACCEPTED', 'COMPLETED'))
    )

    return render(request, 'blood_requests/detail.html', {
        'blood_req': blood_req,
        'responses': visible_responses,
        'total_responses_count': total_responses_count,
        'user_has_responded': user_has_responded,
        'user_response': user_response,
        'donor_cooldown_date': donor_cooldown_date,
        'offer_block_reason': offer_block_reason,
        'is_request_expired': is_request_expired,
        'can_view_requester_phone': can_view_requester_phone,
        'response_form': response_form,
    })

@login_required
@require_POST
def respond_request_view(request, pk):
    blood_req = get_object_or_404(BloodRequest, pk=pk)

    if blood_req.requester == request.user:
        messages.warning(request, "You cannot respond to your own blood request.")
        return redirect('blood_requests:detail', pk=pk)

    if blood_req.status != 'ACTIVE':
        messages.error(request, "Offers can only be submitted on ACTIVE blood requests.")
        return redirect('blood_requests:detail', pk=pk)

    if blood_req.required_date < timezone.localdate():
        messages.error(request, "This blood request has passed its required date and cannot accept offers.")
        return redirect('blood_requests:detail', pk=pk)

    existing_response = RequestResponse.objects.filter(
        blood_request=blood_req, donor=request.user
    ).first()

    if existing_response is None:
        donor_profile = DonorProfile.objects.filter(user=request.user).first()
        if donor_profile is None:
            messages.error(
                request,
                "Please complete your donor profile (blood group, gender, city, and 18+ date of birth) before offering to donate."
            )
            return redirect('blood_requests:detail', pk=pk)
        if not is_blood_group_compatible(donor_profile.blood_group, blood_req.blood_group):
            messages.error(
                request,
                f"Blood group {donor_profile.blood_group} is not red-cell compatible with {blood_req.blood_group}."
            )
            return redirect('blood_requests:detail', pk=pk)
        if not donor_profile.is_eligible_by_gap:
            next_date_str = donor_profile.next_eligible_date.strftime('%d %b %Y')
            messages.error(
                request,
                f"You are not eligible to donate until {next_date_str}. "
                "Final eligibility is decided by the hospital or blood bank after screening."
            )
            return redirect('blood_requests:detail', pk=pk)

    form = RequestResponseForm(request.POST)
    if form.is_valid():
        if existing_response is None:
            RequestResponse.objects.create(
                blood_request=blood_req,
                donor=request.user,
                message=form.cleaned_data.get('message'),
            )
            messages.success(request, "Thank you! Your offer to donate has been saved.")
        else:
            if existing_response.status != 'OFFERED':
                messages.warning(
                    request,
                    f"Your offer is already '{existing_response.get_status_display()}' and can no longer be edited."
                )
            else:
                existing_response.message = form.cleaned_data.get('message')
                existing_response.save()
                messages.info(request, "Your response message has been updated.")
        return redirect('blood_requests:detail', pk=pk)

    return redirect('blood_requests:detail', pk=pk)

@login_required
@require_POST
def update_response_status_view(request, pk, response_pk, new_status):
    blood_req = get_object_or_404(BloodRequest, pk=pk)

    if blood_req.requester != request.user:
        return render(request, 'errors/403.html', status=403)

    with transaction.atomic():
        response_obj = get_object_or_404(
            RequestResponse.objects.select_for_update().select_related('donor'),
            pk=response_pk,
            blood_request=blood_req,
        )

        current_status = response_obj.status
        allowed_next = ALLOWED_RESPONSE_TRANSITIONS.get(current_status, set())
        if new_status not in allowed_next:
            messages.error(
                request,
                f"Cannot change offer status from '{current_status}' to '{new_status}'."
            )
            return redirect('blood_requests:detail', pk=pk)

        if new_status in ('ACCEPTED', 'COMPLETED') and blood_req.status == 'CANCELLED':
            messages.error(
                request,
                "Cannot accept or complete offers on a cancelled blood request."
            )
            return redirect('blood_requests:detail', pk=pk)

        donor_profile = None
        if new_status in ('ACCEPTED', 'COMPLETED'):
            donor_profile = DonorProfile.objects.select_for_update().filter(
                user=response_obj.donor
            ).first()
            if donor_profile is None:
                messages.error(
                    request,
                    "Donor must complete their donor profile before this offer can be accepted or completed."
                )
                return redirect('blood_requests:detail', pk=pk)
            if not is_blood_group_compatible(donor_profile.blood_group, blood_req.blood_group):
                messages.error(
                    request,
                    f"Donor blood group {donor_profile.blood_group} is not red-cell compatible with {blood_req.blood_group}."
                )
                return redirect('blood_requests:detail', pk=pk)
            if not donor_profile.is_eligible_by_gap:
                next_date_str = donor_profile.next_eligible_date.strftime('%d %b %Y')
                action_label = "accept" if new_status == 'ACCEPTED' else "complete"
                messages.error(
                    request,
                    f"Cannot {action_label} this offer: the donor is not eligible to donate until {next_date_str}. "
                    "Final eligibility is decided by the hospital or blood bank after screening."
                )
                return redirect('blood_requests:detail', pk=pk)

        updated = RequestResponse.objects.filter(
            pk=response_pk,
            blood_request=blood_req,
            status=current_status,
        ).update(status=new_status)

        if not updated:
            messages.error(
                request,
                "Offer status was already updated. Please refresh the page."
            )
            return redirect('blood_requests:detail', pk=pk)

        if new_status == 'COMPLETED':
            today = timezone.localdate()
            DonationRecord.objects.create(
                donor=donor_profile,
                hospital_name=blood_req.hospital_name,
                donation_date=today,
                units_donated=1,
                status='COMPLETED',
                notes=f"Completed donation for Blood Request #{blood_req.pk}",
            )
            new_last_date = (
                max(donor_profile.last_donation_date, today)
                if donor_profile.last_donation_date
                else today
            )
            DonorProfile.objects.filter(pk=donor_profile.pk).update(
                total_donations=F('total_donations') + 1,
                last_donation_date=new_last_date,
            )

    response_obj.status = new_status
    messages.success(
        request,
        f"Offer status updated to '{response_obj.get_status_display()}'."
    )
    return redirect('blood_requests:detail', pk=pk)

@login_required
@require_POST
def update_request_status_view(request, pk, new_status):
    blood_req = get_object_or_404(BloodRequest, pk=pk)

    if blood_req.requester != request.user and not request.user.is_staff:
        messages.error(request, "You are not authorized to update this request.")
        return redirect('blood_requests:detail', pk=pk)

    valid_statuses = ['ACTIVE', 'FULFILLED', 'CANCELLED']
    if new_status in valid_statuses:
        blood_req.status = new_status
        blood_req.save()
        messages.success(request, f"Request status updated to '{new_status}'.")

    return redirect('blood_requests:detail', pk=pk)

@login_required
def my_requests_view(request):
    requests_qs = BloodRequest.objects.filter(requester=request.user).order_by('-created_at')
    return render(request, 'blood_requests/my_requests.html', {'requests': requests_qs})
