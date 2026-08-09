from django.contrib import admin
from .models import Hospital, BloodStock

class BloodStockInline(admin.TabularInline):
    model = BloodStock
    extra = 8

@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'hospital_type', 'city', 'contact_phone', 'operates_24_7', 'created_at')
    list_filter = ('hospital_type', 'city', 'operates_24_7')
    search_fields = ('name', 'city', 'address', 'contact_phone')
    inlines = [BloodStockInline]

@admin.register(BloodStock)
class BloodStockAdmin(admin.ModelAdmin):
    list_display = ('hospital', 'blood_group', 'units_available', 'last_updated')
    list_filter = ('blood_group', 'hospital__city')
    search_fields = ('hospital__name', 'blood_group')
