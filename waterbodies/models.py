from .upload_paths import waterbody_image_path, waterbody_map_path
from django.core.validators import MinValueValidator
from django.db import models


class Waterbody(models.Model):
    name = models.CharField("Название", max_length=150)
    level = models.PositiveSmallIntegerField("Уровень доступа")
    slug = models.SlugField("URL-идентификатор", max_length=150, unique=True)
    description = models.TextField("Описание", blank=True)
    image = models.ImageField(
        "Изображение", upload_to=waterbody_image_path, blank=True
    )
    sort_order = models.PositiveIntegerField("Порядок сортировки", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Водоём"
        verbose_name_plural = "Водоёмы"
        ordering = ("level", "id")

    def __str__(self):
        return self.name


class WaterbodyMap(models.Model):
    """Game map image, independent from the waterbody's landscape card image."""

    waterbody = models.OneToOneField(
        Waterbody, on_delete=models.CASCADE, related_name="game_map",
        verbose_name="Водоём",
    )
    image = models.ImageField(
        "Игровая карта", upload_to=waterbody_map_path,
    )
    source_url = models.URLField("Источник изображения", blank=True)
    # The left and bottom coordinates exclude their respective offsets.
    game_x_min = models.FloatField("Игровая координата X слева", null=True, blank=True)
    game_x_max = models.FloatField("Игровая координата X справа", null=True, blank=True)
    game_y_min = models.FloatField("Игровая координата Y снизу", null=True, blank=True)
    game_y_max = models.FloatField("Игровая координата Y сверху", null=True, blank=True)
    game_x_offset = models.FloatField(
        "Отступ координаты X слева", default=0, validators=[MinValueValidator(0)],
        help_text="В игровых единицах. Вычитается из координаты X слева.",
    )
    game_y_offset = models.FloatField(
        "Отступ координаты Y снизу", default=0, validators=[MinValueValidator(0)],
        help_text="В игровых единицах. Вычитается из координаты Y снизу.",
    )

    @property
    def image_x_min(self):
        return self.game_x_min - self.game_x_offset

    @property
    def image_y_min(self):
        return self.game_y_min - self.game_y_offset

    @property
    def has_game_coordinates(self):
        values = (self.game_x_min, self.game_x_max, self.game_y_min, self.game_y_max)
        return (all(value is not None for value in values)
                and self.game_x_min < self.game_x_max
                and self.game_y_min < self.game_y_max)


    class Meta:
        verbose_name = "Карта водоёма"
        verbose_name_plural = "Карты водоёмов"

    def __str__(self):
        return f"Карта: {self.waterbody.name}"
