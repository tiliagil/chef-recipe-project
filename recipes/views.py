from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings
from .models import Recipe, MealPlan
from .forms import RecipeForm, RegisterForm, MealPlanForm
from reportlab.pdfgen import canvas
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
import json
import requests
import re
from bs4 import BeautifulSoup


# --- Главная страница ---
def index(request):
    recipes_list = Recipe.objects.all().order_by('-created_at')
    q = request.GET.get('q', '').strip()
    ingr = request.GET.get('ingr', '').strip()
    diff = request.GET.get('diff', '').strip()

    if q:
        recipes_list = recipes_list.filter(
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(instructions__icontains=q)
        )
    if ingr:
        recipes_list = recipes_list.filter(Q(description__icontains=ingr) | Q(instructions__icontains=ingr))
    if diff:
        recipes_list = recipes_list.filter(difficulty=diff)

    paginator = Paginator(recipes_list, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    difficulties = Recipe.DIFFICULTY_CHOICES

    return render(request, 'recipe_list.html', {
        'page': page_obj, 'q': q, 'ingr': ingr, 'diff': diff,
        'difficulties': difficulties, 'querystring': request.GET.urlencode()
    })


# --- Страница рецепта ---
@login_required
def recipe_detail(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    plan_form = MealPlanForm()
    selected_date = request.GET.get('date')
    existing_plans = []
    if selected_date:
        existing_plans = MealPlan.objects.filter(user=request.user, date=selected_date)
    return render(request, 'recipe_detail.html', {
        'recipe': recipe, 'plan_form': plan_form,
        'existing_plans': existing_plans, 'selected_date': selected_date
    })


# --- CRUD Рецептов ---
@login_required
def recipe_create(request):
    if request.method == 'POST':
        form = RecipeForm(request.POST, request.FILES)
        if form.is_valid():
            recipe = form.save(commit=False)
            recipe.author = request.user
            recipe.save()
            return redirect('recipe_list')
    else:
        form = RecipeForm()
    return render(request, 'recipe_form.html', {'form': form})


@login_required
def recipe_edit(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.method == 'POST':
        form = RecipeForm(request.POST, request.FILES, instance=recipe)
        if form.is_valid():
            form.save()
            return redirect('recipe_detail', pk=recipe.pk)
    else:
        form = RecipeForm(instance=recipe)
    return render(request, 'recipe_form.html', {'form': form})


@login_required
def recipe_delete(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.method == 'POST':
        recipe.delete()
        return redirect('recipe_list')
    return render(request, 'recipe_detail.html', {'recipe': recipe})


# --- Регистрация ---
def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 != password2:
            messages.error(request, 'Пароли не совпадают')
            return render(request, 'register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь уже существует')
            return render(request, 'register.html')

        # Создаём пользователя с хешированным паролем
        user = User.objects.create_user(username=username, password=password1)
        user.is_active = True
        user.save()

        # Входим
        login(request, user)
        return redirect('recipe_list')

    return render(request, 'register.html')
# --- Вход ---
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        # Проверяем пароль вручную
        try:
            user = User.objects.get(username=username)
            if user.check_password(password):
                login(request, user)
                return redirect('recipe_list')
            else:
                messages.error(request, 'Неверный пароль')
        except User.DoesNotExist:
            messages.error(request, 'Пользователь не найден')

    return render(request, 'login.html')

# --- Меню на неделю ---
@login_required
def plan(request):
    plans = MealPlan.objects.filter(user=request.user).order_by('date', 'meal_type')
    return render(request, 'plan.html', {'plans': plans})


@login_required
def plan_delete(request, pk):
    plan_item = get_object_or_404(MealPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        plan_item.delete()
    return redirect('plan')


@login_required
def plan_add(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.method == 'POST':
        form = MealPlanForm(request.POST)
        if form.is_valid():
            plan_item = form.save(commit=False)
            plan_item.user = request.user
            plan_item.recipe = recipe
            plan_item.save()
            return redirect('plan')
    return redirect('recipe_detail', pk=pk)


# --- Список покупок ---
def shopping_items(user):
    plans = MealPlan.objects.filter(user=user)
    items = {}
    for p in plans:
        meal = p.recipe
        if meal and (meal.ingredients_text or meal.description):
            ingredients_text = meal.ingredients_text or meal.description
            ingredients_text = re.sub(r'^Ингредиенты[:\s]*', '', ingredients_text, flags=re.IGNORECASE)
            parts = re.split(r'[,\n;]', ingredients_text)
            for part in parts:
                part = part.strip()
                if not part: continue
                match = re.search(r'([^–—:-]+)[–—:-]\s*(\d+(?:[.,]\d+)?)\s*(гр|г|мл|л|кг|шт|ст\.л|ч\.л)?', part,
                                  re.IGNORECASE)
                if match:
                    name = match.group(1).strip().capitalize()
                    amount = float(match.group(2).replace(',', '.'))
                    unit = match.group(3).lower() if match.group(3) else ""
                    if unit:
                        name = f"{name} ({unit})"
                    items[name] = items.get(name, 0) + amount
                else:
                    name = part.capitalize()
                    if name and len(name) > 2:
                        items[name] = items.get(name, 0) + 1
    return sorted([(name, amount) for name, amount in items.items()], key=lambda x: x[0])


@login_required
def shopping(request):
    items = shopping_items(request.user)
    return render(request, 'shopping.html', {'items': items})


# --- PDF и Email ---
@login_required
def shopping_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="shopping_list.pdf"'
    p = canvas.Canvas(response)
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
        p.setFont('Arial', 14)
    except:
        p.setFont('Helvetica', 14)
    p.drawString(100, 800, "Список покупок")
    y = 780
    for name, amount in shopping_items(request.user):
        p.drawString(100, y, f"- {name} ({amount})")
        y -= 20
    p.showPage()
    p.save()
    return response


@login_required
def shopping_email(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        items = shopping_items(request.user)
        message = "Список покупок:\n" + "\n".join([f"- {name} ({amount})" for name, amount in items])
        send_mail('Ваш список покупок', message, settings.DEFAULT_FROM_EMAIL, [email])
    return redirect('shopping')


# --- Импорт (Парсинг) ---
def recipe_import(request):
    if request.method == 'POST':
        url = request.POST.get('url')
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            response = requests.get(url, headers=headers, timeout=15)
            soup = BeautifulSoup(response.text, 'html.parser')

            title = "Без названия"
            ingredients_list = []
            instructions = ""
            calories = 0
            photo_url = None

            # 1. Название
            h1 = soup.find('h1')
            if h1:
                title = h1.text.strip()

            # 2. Универсальный поиск в JSON-LD
            scripts = soup.find_all('script', type='application/ld+json')
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, list):
                        for item in data:
                            if item.get('@type') == 'Recipe':
                                data = item
                                break
                    if isinstance(data, dict) and data.get('@type') == 'Recipe':
                        if data.get('name'):
                            title = data['name']
                        if 'recipeIngredient' in data:
                            for ing in data['recipeIngredient']:
                                match = re.search(r'(\d+(?:[.,]\d+)?)', ing)
                                if match:
                                    amount = match.group(1)
                                    name = ing[:match.start()].strip(' -—')
                                else:
                                    amount = "1"
                                    name = ing.strip()
                                ingredients_list.append(f"{name}: {amount}")
                        if 'recipeInstructions' in data:
                            for step in data['recipeInstructions']:
                                if isinstance(step, dict):
                                    instructions += step.get('text', '') + "\n"
                                else:
                                    instructions += str(step) + "\n"
                        if 'nutrition' in data and isinstance(data['nutrition'], dict):
                            cal_str = data['nutrition'].get('calories', '0')
                            cal_digits = re.findall(r'\d+', str(cal_str))
                            if cal_digits:
                                calories = int(cal_digits[0])
                        break
                except:
                    continue

            # 3. Специальный блок для 1000.menu
            domain = url.split('/')[2] if '//' in url else url
            if '1000.menu' in domain and not instructions:
                page_text = soup.get_text(separator='\n')
                if "Пошаговое приготовление" in page_text:
                    instr_part = page_text.split("Пошаговое приготовление")[1]
                    if "Пожаловаться" in instr_part:
                        instr_part = instr_part.split("Пожаловаться")[0]
                    lines = [line.strip() for line in instr_part.split('\n') if line.strip()]
                    for line in lines:
                        if re.match(r'^Шаг \d+', line, re.IGNORECASE) or len(line) > 30:
                            clean_line = re.sub(r'\s+', ' ', line)
                            instructions += clean_line + "\n"
                if not ingredients_list:
                    ingredients_list.append("Введите ингредиенты вручную при редактировании.")

            # 4. Если JSON-LD не помог, ищем в тексте
            if not ingredients_list:
                page_text = soup.get_text(separator='\n')
                if "Ингредиенты" in page_text:
                    ingr_part = page_text.split("Ингредиенты")[1]
                    if "Пошаговое" in ingr_part:
                        ingr_part = ingr_part.split("Пошаговое")[0]
                    elif "Рецепт приготовления" in ingr_part:
                        ingr_part = ingr_part.split("Рецепт приготовления")[0]
                    lines = [line.strip() for line in ingr_part.split('\n') if line.strip()]
                    for line in lines[:30]:
                        if re.search(r'[–—:-]', line) and re.search(r'\d', line):
                            clean_line = re.sub(r'\s+', ' ', line)
                            if len(clean_line) < 100:
                                if not any(word in clean_line.lower() for word in
                                           ['ложка', 'стакан', 'порция', 'вес', 'состав', 'коммент']):
                                    ingredients_list.append(clean_line)

            # 5. Если инструкции нет, ищем в тексте
            if not instructions:
                page_text = soup.get_text(separator='\n')
                if "Рецепт приготовления" in page_text:
                    instr_part = page_text.split("Рецепт приготовления")[1]
                    paragraphs = [p.strip() for p in instr_part.split('\n') if p.strip()]
                    for p in paragraphs[:15]:
                        if len(p) > 20 and not any(word in p.lower() for word in ['коммент', 'спасибо', 'поделиться']):
                            instructions += p + "\n"

            # 6. Калории
            if calories == 0:
                page_text = soup.get_text()
                match_kcal = re.search(r'(\d+)\s*(?:ккал|калори[йя])', page_text, re.IGNORECASE)
                if match_kcal:
                    calories = int(match_kcal.group(1))

            # 7. Фото
            og_image = soup.find('meta', property='og:image')
            if og_image and og_image.get('content'):
                photo_url = og_image['content']
            else:
                img = soup.find('img', class_=re.compile(r'recipe|main|photo', re.IGNORECASE))
                if img and img.get('src'):
                    photo_url = img['src']

            # 8. Сохраняем
            description = ", ".join(ingredients_list) if ingredients_list else "Ингредиенты не найдены."
            if not instructions:
                instructions = "Инструкция не найдена."

            recipe = Recipe.objects.create(
                title=title,
                ingredients_text=description,
                description=description,
                instructions=instructions,
                calories=calories,
                difficulty='easy',
                author=request.user
            )

            # Скачиваем фото
            if photo_url:
                try:
                    if not photo_url.startswith('http'):
                        photo_url = 'https:' + photo_url
                    if any(ext in photo_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                        img_response = requests.get(photo_url, headers=headers, timeout=10)
                        if img_response.status_code == 200:
                            from django.core.files.base import ContentFile
                            recipe.photo.save(f"recipe_{recipe.pk}.jpg", ContentFile(img_response.content), save=True)
                except:
                    pass

            return redirect('recipe_list')

        except Exception as e:
            return render(request, 'import.html', {'error': f"Ошибка: {str(e)}"})

    return render(request, 'import.html')