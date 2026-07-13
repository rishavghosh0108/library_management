from django.urls import path
from . import views

urlpatterns = [
    path('', views.book_list, name='books-list'),
    path('add/', views.book_add, name='books-add'),
    path('categories/', views.category_list, name='categories-list'),
    path('categories/add/', views.category_add, name='categories-add'),
    path('categories/<int:pk>/edit/', views.category_edit, name='categories-edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='categories-delete'),
    path('authors/', views.author_list, name='authors-list'),
    path('authors/<int:pk>/', views.author_detail, name='authors-detail'),
    path('authors/add/', views.author_add, name='authors-add'),
    path('authors/<int:pk>/edit/', views.author_edit, name='authors-edit'),
    path('authors/<int:pk>/delete/', views.author_delete, name='authors-delete'),
    path('borrow/', views.borrow_record_list, name='borrow-records-list'),
    path('api/', views.books_api, name='books-api'),
    path('api/<int:pk>/', views.book_detail_api, name='book-detail-api'),
    path('api/borrow-records/', views.borrow_records_api, name='borrow-records-api'),
    path('api/borrow-records/<int:pk>/', views.borrow_record_detail_api, name='borrow-record-detail-api'),
    path('<int:pk>/', views.book_detail, name='books-detail'),
    path('<int:pk>/issue/', views.book_issue, name='book-issue'),
    path('borrow/<int:pk>/return/', views.book_return, name='book-return'),
    path('fine/<int:fine_pk>/pay/', views.pay_fine, name='fine-pay'),
    path('<int:pk>/edit/', views.book_edit, name='books-edit'),
    path('<int:pk>/delete/', views.book_delete, name='books-delete'),
]
