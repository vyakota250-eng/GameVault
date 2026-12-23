from django.conf import settings
from django.db import models

DEFAULT_COLORS = {
    "accent": "#aa83ff",
    "background": "#0d0e15",
    "panel": "#171822",
    "border": "#2b2c39",
    "text": "#f6f6fc",
}
HEX = r"^#[0-9a-fA-F]{6}$"


class Appearance(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="appearance", verbose_name="Игрок")
    accent = models.CharField("Акцент", max_length=7, default=DEFAULT_COLORS["accent"])
    background = models.CharField("Фон", max_length=7, default=DEFAULT_COLORS["background"])
    panel = models.CharField("Панели", max_length=7, default=DEFAULT_COLORS["panel"])
    border = models.CharField("Границы", max_length=7, default=DEFAULT_COLORS["border"])
    text = models.CharField("Текст", max_length=7, default=DEFAULT_COLORS["text"])

    class Meta:
        verbose_name = "оформление"
        verbose_name_plural = "Оформление"
        constraints = [
            models.CheckConstraint(
                # Native SQLite GLOB works in external database viewers as well.
                condition=models.Func(
                    models.F(key), output_field=models.BooleanField(),
                    template="%(expressions)s GLOB '#" + "[0-9a-fA-F]" * 6 + "'",
                ),
                name=f"valid_color_{key}",
            )
            for key in DEFAULT_COLORS
        ]

    def __str__(self):
        return str(self.user)

    def palette(self):
        return {key: getattr(self, key) for key in DEFAULT_COLORS}
