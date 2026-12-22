from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Blood Connect Info', {
            'fields': ('user_type', 'hospital', 'phone_number', 'blood_group', 'city', 'address', 'date_of_birth', 'profile_picture', 'is_verified')
        }),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'user_type', 'hospital', 'blood_group', 'city', 'is_staff')
    list_filter = ('user_type', 'blood_group', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'phone_number', 'city')
