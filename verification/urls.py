from django.urls import path
from . import views

app_name = 'verification'

urlpatterns = [
    path('verify/<str:token>/', views.verify_public, name='verify_public'),
    path('verification/lookup/', views.verification_lookup, name='lookup'),
]

