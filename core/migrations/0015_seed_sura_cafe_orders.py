from django.db import migrations


WATERBODY_SLUG = "sura"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Белоглазка": ((110, 3), (354, 3), (600, 1), (749, 1)),
    "Берш": ((270, 3), (834, 3), (1400, 1), (1799, 1)),
    "Голавль": ((750, 3), (2374, 3), (4000, 1), (5499, 1)),
    "Густера": ((30, 5), (84, 5), (140, 6), (469, 6), (800, 1), (999, 1)),
    "Дрейссена речная": ((20, 1), (31, 1), (45, 1), (97, 1), (150, 1), (179, 1)),
    "Елец": ((60, 2), (154, 2), (250, 1), (319, 1)),
    "Ерш": ((20, 4), (29, 4), (40, 5), (89, 5)),
    "Жерех": ((8000, 1), (10499, 1)),
    "Карась золотой": ((30, 2), (189, 2), (350, 2), (1074, 2)),
    "Карась серебряный": ((30, 4), (189, 4), (350, 5), (1124, 5)),
    "Карп чешуйчатый": ((3000, 1), (11000, 1), (20000, 1), (24999, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5699, 1)),
    "Линь": ((1000, 1), (2699, 1), (4000, 1), (4999, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Окунь": ((50, 6), (199, 6), (350, 8), (974, 8), (1600, 1), (2149, 1)),
    "Осётр русский": ((50000, 1),),
    "Перловица": ((30, 1), (47, 1), (65, 1), (127, 1), (190, 1), (234, 1)),
    "Пескарь обыкновенный": ((15, 3), (24, 3)),
    "Плотва обыкновенная": ((50, 5), (174, 5), (300, 6), (749, 6), (1200, 1), (1599, 1)),
    "Подуст": ((150, 2), (474, 2), (800, 1), (1049, 1)),
    "Рак речной": ((100, 1), (149, 1), (200, 1), (264, 1)),
    "Ротан": ((20, 2), (49, 2)),
    "Рыбец": ((300, 1), (899, 1), (1500, 1), (1949, 1)),
    "Сазан": ((25000, 1), (29999, 1)),
    "Синец": ((130, 1), (439, 1), (750, 1), (924, 1)),
    "Сом": ((100000, 1), (125000, 1)),
    "Стерлядь": ((9000, 1), (11499, 1)),
    "Судак": ((1500, 1), (4749, 1), (8000, 1), (9999, 1)),
    "Толстолобик белый": ((25000, 1), (32499, 1)),
    "Толстолобик пёстрый": ((30000, 1), (37499, 1)),
    "Угорь": ((4000, 1), (5749, 1)),
    "Уклейка": ((20, 5), (27, 5), (35, 6), (72, 6)),
    "Чехонь": ((50, 3), (149, 3), (250, 4), (874, 4), (1500, 1), (1749, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (15999, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_sura_cafe_orders(apps, schema_editor):
    db = schema_editor.connection.alias
    Waterbody = apps.get_model("waterbodies", "Waterbody")
    Fish = apps.get_model("fish", "Fish")
    CafeOrder = apps.get_model("core", "CafeOrder")

    waterbody = Waterbody.objects.using(db).filter(slug=WATERBODY_SLUG).first()
    if waterbody is None:
        raise RuntimeError(f"Импорт заказов кафе: не найден водоём {WATERBODY_SLUG!r}.")

    catalog_names = set(ORDERS) | set(FISH_NAME_ALIASES.values())
    fish_ids = dict(
        Fish.objects.using(db).filter(name__in=catalog_names).values_list("name", "pk")
    )
    for name, alias in FISH_NAME_ALIASES.items():
        if alias in fish_ids:
            fish_ids.setdefault(name, fish_ids[alias])
    missing = ORDERS.keys() - fish_ids.keys()
    if missing:
        raise RuntimeError(
            f"Импорт заказов кафе ({waterbody.name}): в справочнике рыб отсутствуют "
            + ", ".join(sorted(missing))
        )

    orders = [
        CafeOrder(
            waterbody_id=waterbody.pk,
            fish_id=fish_ids[name],
            position=position,
            weight_g=weight_g,
            quantity=quantity,
        )
        for name, entries in ORDERS.items()
        for position, (weight_g, quantity) in enumerate(entries, start=1)
    ]
    CafeOrder.objects.using(db).bulk_create(
        orders,
        update_conflicts=True,
        unique_fields=["waterbody", "fish", "position"],
        update_fields=["weight_g", "quantity"],
    )


class Migration(migrations.Migration):
    dependencies = [("core", "0014_seed_seversky_donets_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_sura_cafe_orders)]
