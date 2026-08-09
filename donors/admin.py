from django.contrib import admin
from .models import DonorProfile, DonationRecord

class DonationRecordInline(admin.TabularInline):
    model = DonationRecord
    extra = 1

@admin.register(DonorProfile)
class DonorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'blood_group', 'gender', 'city', 'is_available', 'last_donation_date', 'total_donations')
    list_filter = ('blood_group', 'gender', 'is_available', 'city')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'user__email', 'city')
    inlines = [DonationRecordInline]

@admin.register(DonationRecord)
class DonationRecordAdmin(admin.ModelAdmin):
    list_display = ('donor', 'hospital_name', 'donation_date', 'units_donated', 'status')
    list_filter = ('status', 'donation_date')
    search_fields = ('donor__user__username', 'hospital_name')
