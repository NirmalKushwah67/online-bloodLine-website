from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db.models import Q, Sum

from .models import Hospital, BloodStock

def hospital_list_view(request):
    city = request.GET.get('city', '').strip()
    hospital_type = request.GET.get('type', '').strip()
    query = request.GET.get('q', '').strip()

    hospitals_qs = Hospital.objects.prefetch_related('stock_levels').all()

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

    context = {
        'page_obj': page_obj,
        'selected_city': city,
        'selected_type': hospital_type,
        'search_query': query,
        'total_count': paginator.count,
    }
    return render(request, 'hospitals/list.html', context)

def hospital_detail_view(request, pk):
    hospital = get_object_or_404(Hospital.objects.prefetch_related('stock_levels'), pk=pk)
    stock_levels = hospital.stock_levels.all()

    return render(request, 'hospitals/detail.html', {
        'hospital': hospital,
        'stock_levels': stock_levels,
    })

def blood_centers_view(request):
    centers = Hospital.objects.filter(hospital_type='BLOOD_BANK').prefetch_related('stock_levels')
    city = request.GET.get('city', '').strip()
    if city:
        centers = centers.filter(city__icontains=city)

    return render(request, 'hospitals/centers.html', {
        'centers': centers,
        'selected_city': city,
    })

def api_hospitals_json(request):
    """API Endpoint supplying markers for Leaflet OpenStreetMap."""
    hospitals = Hospital.objects.exclude(latitude__isnull=True).exclude(longitude__isnull=True)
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
