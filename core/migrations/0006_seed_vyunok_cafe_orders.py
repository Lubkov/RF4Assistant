from django.db import migrations


WATERBODY_SLUG = "vyunok"
FISH_NAME_ALIASES = {"Ерш": "Ёрш", "Ерш-носарь": "Ёрш-носарь"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Белоглазка": ((110, 2), (354, 2), (600, 1), (749, 1)),
    "Берш": ((270, 2), (834, 2), (1400, 1), (1799, 1)),
    "Голавль": ((750, 4), (2374, 4), (4000, 1), (5499, 1)),
    "Густера": ((30, 4), (84, 4), (140, 5), (469, 5), (800, 1), (999, 1)),
    "Дрейссена речная": ((20, 1), (31, 1), (45, 1), (97, 1), (150, 1), (179, 1)),
    "Елец": ((60, 2), (154, 2), (250, 1), (319, 1)),
    "Ерш": ((20, 2), (29, 2), (40, 2), (89, 2)),
    "Ерш-носарь": ((80, 1), (164, 1), (250, 1), (299, 1)),
    "Жерех": ((8000, 1),),
    "Карась золотой": ((30, 1), (189, 1), (350, 2), (1074, 2)),
    "Карась серебряный": ((30, 4), (189, 4), (350, 5), (1124, 5)),
    "Лещ": ((1000, 4), (2699, 4), (4400, 1), (5200, 1)),
    "Линь": ((1000, 1), (2699, 1), (4000, 1), (4500, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11000, 1)),
    "Окунь": ((50, 5), (199, 5), (350, 6), (974, 6), (1600, 1), (2149, 1)),
    "Перловица": ((30, 1), (47, 1), (65, 1), (127, 1), (190, 1), (234, 1)),
    "Пескарь обыкновенный": ((15, 5), (24, 5)),
    "Плотва обыкновенная": ((50, 4), (174, 4), (300, 5), (749, 5), (1200, 1), (1599, 1)),
    "Подуст": ((150, 1), (474, 1), (800, 1), (1049, 1)),
    "Рак речной": ((100, 1), (149, 1), (200, 1), (264, 1)),
    "Ротан": ((20, 2), (49, 2)),
    "Синец": ((130, 1), (439, 1), (750, 1), (924, 1)),
    "Судак": ((1500, 1), (4749, 1), (8000, 1), (8250, 1)),
    "Уклейка": ((20, 5), (27, 5), (35, 6), (72, 6)),
    "Щука обыкновенная": ((2000, 2),),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_vyunok_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0005_correct_losinoe_hybrid_bass_order")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_vyunok_cafe_orders)]
