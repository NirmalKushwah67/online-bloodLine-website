from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q

from .models import BloodRequest, RequestResponse, order_requests_by_urgency
from .forms import BloodRequestForm, RequestResponseForm

def request_list_view(request):
    blood_group = request.GET.get('blood_group', '').strip()
    city = request.GET.get('city', '').strip()
    urgency = request.GET.get('urgency', '').strip()
    status_filter = request.GET.get('status', 'ACTIVE').strip()

    requests_qs = BloodRequest.objects.select_related('requester').all()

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
    if request.user.is_authenticated:
        user_has_responded = all_responses.filter(donor=request.user).exists()
        if request.user == blood_req.requester or request.user.is_staff:
            visible_responses = all_responses
        else:
            visible_responses = all_responses.filter(donor=request.user)
    else:
        visible_responses = all_responses.none()

    response_form = RequestResponseForm()

    return render(request, 'blood_requests/detail.html', {
        'blood_req': blood_req,
        'responses': visible_responses,
        'total_responses_count': total_responses_count,
        'user_has_responded': user_has_responded,
        'response_form': response_form,
    })

@login_required
@require_POST
def respond_request_view(request, pk):
    blood_req = get_object_or_404(BloodRequest, pk=pk)

    if blood_req.requester == request.user:
        messages.warning(request, "You cannot respond to your own blood request.")
        return redirect('blood_requests:detail', pk=pk)

    form = RequestResponseForm(request.POST)
    if form.is_valid():
        response_obj, created = RequestResponse.objects.get_or_create(
            blood_request=blood_req,
            donor=request.user,
            defaults={'message': form.cleaned_data.get('message')}
        )
        if not created:
            response_obj.message = form.cleaned_data.get('message')
            response_obj.save()
            messages.info(request, "Your response message has been updated.")
        else:
            messages.success(request, "Thank you! The requester has been notified of your offer to donate.")
        return redirect('blood_requests:detail', pk=pk)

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
