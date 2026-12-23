from django.urls import path
from . import views

urlpatterns = [
    path("", views.my_library, name="my-library"),
    path("add/<int:game_id>/", views.add, name="add-game"),
    path("entry/<int:pk>/", views.edit, name="edit-game"),
]
