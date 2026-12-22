from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from core.views import rate_limited_admin_login

urlpatterns = [
    path('admin/login/', rate_limited_admin_login),
    path('admin/', admin.site.urls),
    path('', include(('core.urls', 'core'), namespace='core')),
    path('users/', include(('users.urls', 'users'), namespace='users')),
    path('donors/', include(('donors.urls', 'donors'), namespace='donors')),
    path('requests/', include(('blood_requests.urls', 'blood_requests'), namespace='blood_requests')),
    path('hospitals/', include(('hospitals.urls', 'hospitals'), namespace='hospitals')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom Error Handlers
handler400 = 'core.views.error_400'
handler403 = 'core.views.error_403'
handler404 = 'core.views.error_404'
handler500 = 'core.views.error_500'
