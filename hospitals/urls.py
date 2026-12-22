from django.urls import path
from . import views

app_name = 'hospitals'

urlpatterns = [
    path('', views.hospital_list_view, name='list'),
    path('stock-dashboard/', views.stock_dashboard_view, name='stock_dashboard'),
    path('<int:pk>/', views.hospital_detail_view, name='detail'),
    path('blood-centers/', views.blood_centers_view, name='centers'),
    path('api/json/', views.api_hospitals_json, name='api_json'),
]
