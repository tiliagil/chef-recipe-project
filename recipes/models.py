from django.db import models
from django.contrib.auth.models import User

# 1. Сначала класс Recipe
class Recipe(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Легко'),
        ('medium', 'Средне'),
        ('hard', 'Сложно'),
    ]
    ingredients_text = models.TextField(blank=True, verbose_name="Ингредиенты (текст)")
    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    instructions = models.TextField(verbose_name="Инструкция")
    photo = models.ImageField(upload_to='recipes/', blank=True, null=True, verbose_name="Фото")
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy', verbose_name="Сложность")
    calories = models.IntegerField(default=0, verbose_name="Калории")
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Автор")

    def __str__(self):
        return self.title

# 2. Потом класс MealPlan
class MealPlan(models.Model):
    MEAL_CHOICES = [
        ('breakfast', 'Завтрак'),
        ('lunch', 'Обед'),
        ('dinner', 'Ужин'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(verbose_name="Дата")
    meal_type = models.CharField(max_length=10, choices=MEAL_CHOICES, verbose_name="Прием пищи")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, verbose_name="Рецепт")

    def __str__(self):
        return f"{self.date} - {self.get_meal_type_display()} - {self.recipe.title}"