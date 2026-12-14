"""
Root URL configuration for card_management_system.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('holders/', include('holders.urls')),
    path('cards/', include('cards.urls')),
    path('printing/', include('printing.urls')),
    path('audit/', include('audit.urls')),
    path('', include('verification.urls')),
    path('', include('dashboard.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
