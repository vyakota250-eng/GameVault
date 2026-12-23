from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path

from accounts.views import signup
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
    path("accounts/login/", LoginView.as_view(template_name="accounts/auth.html",
                                               redirect_authenticated_user=True), name="login"),
    path("accounts/signup/", signup, name="signup"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("integrations/", include("integrations.urls")),
    path("games/", include("games.urls")),
    path("library/", include("library.urls")),
]
