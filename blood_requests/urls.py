from django.urls import path
from . import views

app_name = 'blood_requests'

urlpatterns = [
    path('', views.request_list_view, name='list'),
    path('create/', views.create_request_view, name='create'),
    path('<int:pk>/', views.request_detail_view, name='detail'),
    path('<int:pk>/respond/', views.respond_request_view, name='respond'),
    path(
        '<int:pk>/responses/<int:response_pk>/status/<str:new_status>/',
        views.update_response_status_view,
        name='update_response_status',
    ),
    path('<int:pk>/status/<str:new_status>/', views.update_request_status_view, name='update_status'),
    path('my-requests/', views.my_requests_view, name='my_requests'),
]
