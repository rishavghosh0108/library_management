from django.urls import path
from . import views

urlpatterns = [
    path('', views.member_list, name='members-list'),
    path('api/', views.members_api, name='members-api'),
    path('api/<int:pk>/', views.member_detail_api, name='member-detail-api'),
    path('add/', views.member_add, name='members-add'),
    path('<int:pk>/edit/', views.member_edit, name='members-edit'),
    path('<int:pk>/delete/', views.member_delete, name='members-delete'),
    path('<int:pk>/', views.member_detail, name='members-detail'),
]
