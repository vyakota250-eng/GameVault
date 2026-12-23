from django.urls import path
from accounts.views import appearance
from . import views

urlpatterns = [
    path("", views.catalog, name="game-catalog"),
    path("<int:game_id>/", views.game_detail, name="game-detail"),
    path("<int:game_id>/review/", views.review, name="review"),
    path("appearance/", appearance, name="appearance-settings"),
]
