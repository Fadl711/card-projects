from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('settings/', views.system_settings_view, name='settings'),
    path('settings/backup/', views.download_sqlite_backup, name='backup_sqlite'),
]

