from django.core.validators import MinValueValidator
from django.db import models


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
