from django.urls import path
from . import views

app_name = 'donors'

urlpatterns = [
    path('search/', views.donor_search_view, name='search'),
    path('register/', views.register_donor_view, name='register_donor'),
    path('<int:pk>/', views.donor_detail_view, name='donor_detail'),
    path('toggle-availability/', views.toggle_availability_view, name='toggle_availability'),
]
