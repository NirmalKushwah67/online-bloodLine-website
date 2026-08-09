from django.contrib import admin
from .models import BloodRequest, RequestResponse

class RequestResponseInline(admin.TabularInline):
    model = RequestResponse
    extra = 0

@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'patient_name', 'blood_group', 'units_required', 'hospital_name',
        'city', 'urgency', 'status', 'required_date', 'created_at'
    )
    list_filter = ('blood_group', 'urgency', 'status', 'city')
    search_fields = ('patient_name', 'hospital_name', 'city', 'contact_name', 'contact_phone')
    ordering = ('-created_at',)
    inlines = [RequestResponseInline]

@admin.register(RequestResponse)
class RequestResponseAdmin(admin.ModelAdmin):
    list_display = ('blood_request', 'donor', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('donor__username', 'blood_request__patient_name')
