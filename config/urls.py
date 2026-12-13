from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
                  path("admin/", admin.site.urls),

                  # Кастомные страницы (должны быть ДО include, чтобы переопределить стандартные)
                  path("accounts/login/", auth_views.LoginView.as_view(
                      template_name="form.html", extra_context={"title": "Вход", "button": "Войти"}), name="login"),
                  path("accounts/password_change/", auth_views.PasswordChangeView.as_view(
                      template_name="form.html", extra_context={"title": "Смена пароля", "button": "Сменить"}),
                       name="password_change"),
                  path("accounts/password_reset/", auth_views.PasswordResetView.as_view(
                      template_name="form.html", extra_context={"title": "Сброс пароля", "button": "Отправить письмо"}),
                       name="password_reset"),

                  # Стандартные пути (logout, password_reset_done и т.д.)
                  path("accounts/", include("django.contrib.auth.urls")),

                  # Приложение recipes
                  path("", include("recipes.urls")),
              ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)