from django import forms
from .models import Recipe, MealPlan
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = ['title', 'description', 'ingredients_text', 'instructions', 'photo', 'difficulty', 'calories']
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")


class MealPlanForm(forms.ModelForm):
    class Meta:
        model = MealPlan
        fields = ['date', 'meal_type'] # Только дата и тип приема пищи
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }