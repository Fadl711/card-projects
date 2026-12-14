from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.SystemLoginView.as_view(), name='login'),
    path('logout/', views.SystemLogoutView.as_view(), name='logout'),
    path('profile/', views.my_account, name='profile'),
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
]

