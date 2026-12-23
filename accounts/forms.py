from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

from .models import DEFAULT_COLORS, HEX


class SignUpForm(UserCreationForm):
    def clean_username(self):
        name = self.cleaned_data["username"]
        if get_user_model().objects.filter(username__iexact=name).exists():
            raise forms.ValidationError("Это имя уже занято.")
        return name


class PaletteForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key, label in zip(DEFAULT_COLORS, ("Акцент", "Фон сайта", "Панели", "Границы", "Текст")):
            self.fields[key] = forms.RegexField(
                label=label, regex=HEX, max_length=7, min_length=7,
                error_messages={"invalid": "Введите цвет в формате #RRGGBB."},
            )
