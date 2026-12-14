from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class AccountLoginName(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    normalized_name = models.CharField(max_length=450, unique=True)


class SMTPSettings(models.Model):
    class Encryption(models.TextChoices):
        SSL = "ssl", "SSL/TLS"
        STARTTLS = "starttls", "STARTTLS"

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    host = models.CharField("SMTP-сервер", max_length=253, default="smtp.ukr.net")
    port = models.PositiveSmallIntegerField("Порт", default=465)
    encryption = models.CharField("Шифрование", max_length=8, choices=Encryption.choices, default=Encryption.SSL)
    username = models.EmailField("Логин SMTP")
    sender = models.EmailField("Адрес отправителя")
    public_url = models.URLField("Публичный URL сайта", blank=True, help_text="Например, https://example.com.")

    class Meta:
        verbose_name = "Настройки SMTP"
        verbose_name_plural = "Настройки SMTP"

    def __str__(self):
        return self.host


MAX_CAFE_ORDER_POSITIONS = 6


class CafeOrder(models.Model):
    waterbody = models.ForeignKey(
        "waterbodies.Waterbody", on_delete=models.CASCADE, verbose_name="Водоём"
    )
    fish = models.ForeignKey("fish.Fish", on_delete=models.CASCADE, verbose_name="Вид рыбы")
    position = models.PositiveSmallIntegerField(
        "Позиция",
        choices=[(number, str(number)) for number in range(1, MAX_CAFE_ORDER_POSITIONS + 1)],
    )
    weight_g = models.PositiveIntegerField("Вес, г", validators=[MinValueValidator(1)])
    quantity = models.PositiveIntegerField("Количество", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "Заказ кафе"
        verbose_name_plural = "Заказы кафе"
        ordering = ("fish__name", "fish_id", "weight_g", "position")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(position__range=(1, MAX_CAFE_ORDER_POSITIONS)),
                name="cafe_order_position_range",
            ),
            models.UniqueConstraint(
                fields=("waterbody", "fish", "position"), name="unique_cafe_order_position"
            ),
            models.CheckConstraint(
                condition=models.Q(weight_g__gt=0, quantity__gt=0),
                name="cafe_order_positive_values",
            ),
        ]

    def __str__(self):
        return f"{self.waterbody} — {self.fish} ({self.weight_g} г, x{self.quantity})"
