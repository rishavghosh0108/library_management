"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from books.api import BookViewSet, BorrowRecordViewSet
from members.api import MemberViewSet

# API router
router = DefaultRouter()
router.register(r'books', BookViewSet, basename='api-books')
router.register(r'borrow-records', BorrowRecordViewSet, basename='api-borrow-records')
router.register(r'members', MemberViewSet, basename='api-members')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('base.urls')),
    path('api/', include(router.urls)),
    path('books/', include('books.urls')),
    path('members/', include('members.urls')),
]
