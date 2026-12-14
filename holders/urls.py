from django.urls import path
from . import views

app_name = 'holders'

urlpatterns = [
    path('', views.holder_list, name='list'),
    path('create/', views.holder_create, name='create'),
    path('<int:pk>/', views.holder_detail, name='detail'),
    path('<int:pk>/edit/', views.holder_edit, name='edit'),
    path('<int:pk>/archive/', views.holder_toggle_archive, name='toggle_archive'),
]

