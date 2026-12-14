from django.urls import path
from . import views

app_name = 'cards'

urlpatterns = [
    path('', views.card_list, name='list'),
    path('issue/', views.card_wizard, name='wizard'),
    path('api/preview/', views.card_live_preview_api, name='live_preview_api'),
    path('<int:pk>/', views.card_detail, name='detail'),
    path('<int:pk>/edit/', views.card_edit, name='edit'),
    path('<int:pk>/activate/', views.card_activate_draft, name='activate'),
    path('<int:pk>/renew/', views.card_renew, name='renew'),
    path('<int:pk>/suspend/', views.card_suspend, name='suspend'),
    path('<int:pk>/reactivate/', views.card_reactivate, name='reactivate'),
    path('<int:pk>/revoke/', views.card_revoke, name='revoke'),
    path('<int:pk>/replace/', views.card_replace, name='replace'),
]

