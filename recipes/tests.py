import pytest
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Recipe


@pytest.mark.django_db
def test_home_page_status_code(client):
    url = reverse('recipe_list')
    response = client.get(url)
    assert response.status_code == 200


@pytest.mark.django_db
def test_recipe_creation(client):
    user = User.objects.create_user(username='testuser', password='password123')
    client.login(username='testuser', password='password123')

    url = reverse('recipe_create')
    response = client.post(url, {
        'title': 'Тестовый рецепт',
        'description': 'Вкусно',
        'instructions': 'Смешать и пожарить',
        'difficulty': 'easy',
        'calories': 100
    })

    assert response.status_code == 302  # Редирект после успешного создания
    assert Recipe.objects.count() == 1
    assert Recipe.objects.first().title == 'Тестовый рецепт'