from django.urls import path
from . import views

app_name = 'printing'

urlpatterns = [
    path('card/<int:pk>/preview/', views.print_preview, name='preview'),
    path('card/<int:pk>/pdf/', views.download_pdf, name='download_pdf'),
]

