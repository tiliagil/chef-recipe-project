from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='recipe_list'),
    path('recipe/create/', views.recipe_create, name='recipe_create'),
    path('recipe/<int:pk>/', views.recipe_detail, name='recipe_detail'),
    path('recipe/<int:pk>/edit/', views.recipe_edit, name='recipe_edit'),
    path('recipe/<int:pk>/delete/', views.recipe_delete, name='recipe_delete'),
    path('recipe/import/', views.recipe_import, name='recipe_import'),
    path('plan/', views.plan, name='plan'),
    path('plan/add/<int:pk>/', views.plan_add, name='plan_add'),
    path('shopping/', views.shopping, name='shopping'),
    path('shopping/pdf/', views.shopping_pdf, name='shopping_pdf'),
    path('shopping/email/', views.shopping_email, name='shopping_email'),
    path('register/', views.register, name='register'),
    path('plan/delete/<int:pk>/', views.plan_delete, name='plan_delete'),
    path('login/', views.login_view, name='login'),
]