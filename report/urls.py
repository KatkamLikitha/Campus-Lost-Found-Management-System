from django.urls import path

from . import views
from . import admin_views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_student, name='login'),
    path('logout/', views.logout_student, name='logout'),
    path('register/', views.register_student, name='register_student'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('search/', views.search_items, name='search'),
    path('report/', views.report_item, name='report_item'),
    path('items/', views.item_list, name='item_list'),
    path('items/<int:item_id>/', views.item_detail, name='item_detail'),
    path('items/<int:item_id>/edit/', views.edit_item, name='edit_item'),
    path('items/<int:item_id>/delete/', views.delete_item, name='delete_item'),
    path('claim/<int:item_id>/', views.claim_item, name='claim_item'),
    path('my-claims/', views.my_claims, name='my_claims'),
    path('admin-dashboard/', admin_views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/students/', admin_views.admin_students, name='admin_students'),
    path(
        'admin-panel/students/<int:student_id>/',
        admin_views.admin_student_detail,
        name='admin_student_detail',
    ),
    path('admin-panel/items/', admin_views.admin_items, name='admin_items'),
    path(
        'admin-panel/items/<int:item_id>/',
        admin_views.admin_item_detail,
        name='admin_item_detail',
    ),
    path(
        'admin-panel/items/<int:item_id>/delete/',
        admin_views.admin_delete_item,
        name='admin_delete_item',
    ),
    path('admin-claims/', admin_views.admin_claims, name='admin_claims'),
    path(
        'admin-panel/claims/<str:status>/',
        admin_views.admin_claims,
        name='admin_claims_status',
    ),
    path(
        'admin-panel/claims/detail/<int:claim_id>/',
        admin_views.admin_claim_detail,
        name='admin_claim_detail',
    ),
    path('admin-panel/search/', admin_views.admin_search, name='admin_search'),
    path('admin-panel/analytics/', admin_views.admin_analytics, name='admin_analytics'),
    path('admin-claims/<int:claim_id>/update/', views.update_claim, name='update_claim'),
    path('access-denied/', views.access_denied, name='access_denied'),
]