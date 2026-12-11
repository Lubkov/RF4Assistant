from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class QuestSet(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["title", "pk"]
        verbose_name = "Набор заданий"
        verbose_name_plural = "Наборы заданий"

    def __str__(self):
        return self.title


class QuestGroup(models.Model):
    quest_set = models.ForeignKey(QuestSet, on_delete=models.CASCADE, related_name="groups")
    slug = models.SlugField()
    title = models.CharField(max_length=100)
    position = models.PositiveIntegerField()
    icon = models.CharField(max_length=200, blank=True, help_text="Путь к статической иконке")

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "Подгруппа"
        verbose_name_plural = "Подгруппы"
        constraints = [
            models.UniqueConstraint(fields=["quest_set", "slug"], name="unique_quest_group_slug"),
        ]

    def __str__(self):
        return f"{self.quest_set} / {self.title}"


class QuestStage(models.Model):
    group = models.ForeignKey(QuestGroup, on_delete=models.CASCADE, related_name="stages")
    number = models.PositiveIntegerField()

    class Meta:
        ordering = ["number"]
        verbose_name = "Этап"
        verbose_name_plural = "Этапы"
        constraints = [
            models.UniqueConstraint(fields=["group", "number"], name="unique_quest_stage_number"),
        ]

    def __str__(self):
        return f"{self.group} / Этап {self.number}"


class Quest(models.Model):
    BAIT_OPTIONS = {
        "Разная": "",
        "Натуральная": "",
        "Червь": "Червь",
        "Навозный червь": "Червь навозный",
        "Личинка короеда": "Личинка короеда",
        "Каша или тесто": "Каша перловая",
        "Насекомое": "Кузнечик",
    }
    LURE_OPTIONS = {
        "Джиг с опушкой": "Brisk Flippin Jig 1/2 oz 002",
        "Искусственный грызун": "Mouse Gray 35",
    }

    class FishJoin(models.TextChoices):
        AND = "and", "и"
        OR = "or", "или"

    stage = models.ForeignKey(QuestStage, on_delete=models.CASCADE, related_name="quests")
    number = models.PositiveIntegerField()
    description = models.TextField()
    amount = models.CharField(max_length=100)
    rods = models.JSONField("Удилище", default=list, blank=True)
    rod_power = models.JSONField("Мощность удилища", default=list, blank=True)
    fish_sizes = models.JSONField("Размер рыбы", default=list, blank=True)
    fish_rarities = models.JSONField("Редкость вида", default=list, blank=True)
    fish_size_or_rarity = models.BooleanField("Размер или редкость вида", default=False)
    baits = models.JSONField("Наживка", default=list, blank=True)
    bait_variety_count = models.PositiveIntegerField(
        "Количество разных наживок", null=True, blank=True, validators=[MinValueValidator(1)],
    )
    lures = models.JSONField("Приманка", default=list, blank=True)
    fish_join = models.CharField(
        "Связь между видами рыб", max_length=3, choices=FishJoin.choices, default=FishJoin.AND
    )
    # An empty relation means the quest can be completed on any waterbody.
    waterbodies = models.ManyToManyField("waterbodies.Waterbody", blank=True)

    class Meta:
        ordering = ["number"]
        verbose_name = "Задание"
        verbose_name_plural = "Задания"
        constraints = [
            models.UniqueConstraint(fields=["stage", "number"], name="unique_quest_number"),
        ]

    def __str__(self):
        return f"{self.stage} / Задание {self.number}"


class QuestFish(models.Model):
    class WeightLimit(models.TextChoices):
        MINIMUM = "min", "от"
        MAXIMUM = "max", "до"

    quest = models.ForeignKey(Quest, on_delete=models.CASCADE, related_name="fish_requirements")
    fish = models.ForeignKey(
        "fish.Fish", on_delete=models.PROTECT, null=True, blank=True, verbose_name="Вид рыбы"
    )
    distinct_species = models.BooleanField(default=False)
    weight_limit = models.CharField(
        "Условие по массе", max_length=3, choices=WeightLimit.choices, default=WeightLimit.MINIMUM
    )
    weight_g = models.PositiveIntegerField(
        "Масса, г", null=True, blank=True, validators=[MinValueValidator(1)]
    )
    quantity = models.PositiveIntegerField("Количество", default=1, validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["pk"]
        verbose_name = "Вид рыбы"
        verbose_name_plural = "Вид рыбы"
        constraints = [
            models.UniqueConstraint(fields=["quest", "fish"], name="unique_quest_fish"),
            models.UniqueConstraint(
                fields=["quest", "distinct_species"],
                condition=models.Q(fish__isnull=True),
                name="unique_quest_general_fish_mode",
            ),
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="quest_fish_positive_quantity"),
        ]

    def __str__(self):
        if self.fish_id is not None:
            return str(self.fish)
        return "Разные виды" if self.distinct_species else "Любой вид"


class QuestTag(models.Model):
    class Icon(models.TextChoices):
        FISH = "fish", "Рыба"
        MASS = "mass", "Масса"
        LINE = "line", "Леска"
        REEL = "reel", "Катушка"
        FLOAT = "float", "Поплавок"
        LURE = "lure", "Воблер"
        FEEDER = "feeder", "Кормушка"
        ROD = "rod", "Удилище"
        BOAT = "boat", "Лодка"
        TROPHY = "trophy", "Трофей"
        RARE = "rare", "Редкий вид"
        RAREST = "rarest", "Редчайший вид"
        FISH_CATALOG = "fish_catalog", "Из справочника рыб"
        BAIT_CATALOG = "bait_catalog", "Из справочника наживок"
        STATIC = "static", "Статический файл"

    class IconPosition(models.TextChoices):
        LABEL = "label", "Перед названием"
        VALUE = "value", "Перед дополнительным текстом"

    quest = models.ForeignKey(Quest, on_delete=models.CASCADE, related_name="tags")
    group_index = models.PositiveIntegerField("Строка", default=1)
    order = models.PositiveIntegerField("Порядок в строке")
    label = models.CharField("Название", max_length=150)
    value = models.CharField("Дополнительный текст", max_length=255, blank=True)
    separator = models.CharField("Связь с предыдущим тегом", max_length=30, blank=True)
    icon = models.CharField("Иконка", max_length=20, choices=Icon.choices, blank=True)
    icon_reference = models.CharField(
        "Название в справочнике или путь к статическому файлу", max_length=255, blank=True
    )
    icon_position = models.CharField(
        "Позиция иконки", max_length=5, choices=IconPosition.choices, default=IconPosition.LABEL
    )

    class Meta:
        ordering = ["group_index", "order"]
        verbose_name = "Тег задания"
        verbose_name_plural = "Теги задания"
        constraints = [
            models.UniqueConstraint(
                fields=["quest", "group_index", "order"], name="unique_quest_tag_position"
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.icon and self.icon_position == self.IconPosition.VALUE and not self.value:
            errors["icon_position"] = "Заполните дополнительный текст или выберите другую позицию."
        if self.icon in {self.Icon.FISH_CATALOG, self.Icon.BAIT_CATALOG, self.Icon.STATIC} and not self.icon_reference:
            errors["icon_reference"] = "Укажите название в справочнике или путь к файлу."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.label
