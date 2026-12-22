from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.db.models import Q, Sum

from core.constants import TARGET_CITIES
from users.models import BLOOD_GROUP_CHOICES
from .forms import BloodStockBulkUpdateForm
from .models import Hospital, BloodStock


def _attach_stock_summary(hospital):
    levels = list(hospital.stock_levels.all())
    hospital.total_stock_units = sum(item.units_available for item in levels)
    hospital.latest_stock_update = max((item.last_updated for item in levels), default=None)
    return levels

def hospital_list_view(request):
    city = request.GET.get('city', '').strip()
    hospital_type = request.GET.get('type', '').strip()
    query = request.GET.get('q', '').strip()

    hospitals_qs = Hospital.objects.filter(city__in=TARGET_CITIES).prefetch_related('stock_levels')

    if query:
        hospitals_qs = hospitals_qs.filter(
            Q(name__icontains=query) | Q(address__icontains=query) | Q(city__icontains=query)
        )

    if city:
        hospitals_qs = hospitals_qs.filter(city__icontains=city)

    if hospital_type:
        hospitals_qs = hospitals_qs.filter(hospital_type=hospital_type)

    paginator = Paginator(hospitals_qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    for h in page_obj:
        _attach_stock_summary(h)

    context = {
        'page_obj': page_obj,
        'selected_city': city,
        'selected_type': hospital_type,
        'search_query': query,
        'total_count': paginator.count,
    }
    return render(request, 'hospitals/list.html', context)

def hospital_detail_view(request, pk):
    hospital = get_object_or_404(
        Hospital.objects.filter(city__in=TARGET_CITIES).prefetch_related('stock_levels'),
        pk=pk,
    )
    stock_levels = _attach_stock_summary(hospital)

    return render(request, 'hospitals/detail.html', {
        'hospital': hospital,
        'stock_levels': stock_levels,
    })

def blood_centers_view(request):
    centers = Hospital.objects.filter(
        city__in=TARGET_CITIES,
        hospital_type='BLOOD_BANK',
    ).prefetch_related('stock_levels')
    city = request.GET.get('city', '').strip()
    if city:
        centers = centers.filter(city__icontains=city)

    centers_list = list(centers)
    for center in centers_list:
        _attach_stock_summary(center)

    return render(request, 'hospitals/centers.html', {
        'centers': centers_list,
        'selected_city': city,
    })


@login_required
def stock_dashboard_view(request):
    if request.user.user_type != 'HOSPITAL':
        return render(request, 'errors/403.html', status=403)

    hospital = request.user.hospital
    if hospital is None:
        return render(request, 'hospitals/stock_dashboard.html', {
            'hospital': None,
            'form': None,
        })

    stocks_by_group = {
        stock.blood_group: stock
        for stock in BloodStock.objects.filter(hospital=hospital)
    }

    if request.method == 'POST':
        form = BloodStockBulkUpdateForm(request.POST, stocks_by_group=stocks_by_group)
        if form.is_valid():
            with transaction.atomic():
                for code, units in form.cleaned_units_by_group().items():
                    if code in stocks_by_group:
                        stock_obj = stocks_by_group[code]
                        if stock_obj.units_available != units:
                            stock_obj.units_available = units
                            stock_obj.save(update_fields=['units_available', 'last_updated'])
                    else:
                        BloodStock.objects.create(
                            hospital=hospital,
                            blood_group=code,
                            units_available=units,
                        )
            messages.success(request, f"Blood stock updated for {hospital.name}.")
            return redirect('hospitals:stock_dashboard')
        messages.error(request, "Please fix the highlighted stock values. Units must be 0 or greater whole numbers.")
    else:
        form = BloodStockBulkUpdateForm(stocks_by_group=stocks_by_group)

    return render(request, 'hospitals/stock_dashboard.html', {
        'hospital': hospital,
        'form': form,
    })

def api_hospitals_json(request):
    """API Endpoint supplying markers for Leaflet OpenStreetMap."""
    hospitals = (
        Hospital.objects.filter(city__in=TARGET_CITIES)
        .exclude(latitude__isnull=True)
        .exclude(longitude__isnull=True)
    )
    data = []
    for h in hospitals:
        total_units = h.stock_levels.aggregate(total=Sum('units_available'))['total'] or 0
        data.append({
            'id': h.id,
            'name': h.name,
            'type': h.get_hospital_type_display(),
            'city': h.city,
            'address': h.address,
            'phone': h.contact_phone,
            'emergency_phone': h.emergency_phone or h.contact_phone,
            'lat': float(h.latitude),
            'lng': float(h.longitude),
            'operates_24_7': h.operates_24_7,
            'stock_count': total_units,
        })
    return JsonResponse({'hospitals': data})
