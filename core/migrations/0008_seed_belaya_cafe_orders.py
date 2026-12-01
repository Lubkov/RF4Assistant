from django.db import migrations


WATERBODY_SLUG = "belaya"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Белоглазка": ((110, 2), (354, 2), (600, 1), (749, 1)),
    "Голавль": ((750, 3), (2374, 3), (4000, 1), (5499, 1)),
    "Густера": ((30, 4), (84, 4), (140, 5), (469, 5), (800, 1), (999, 1)),
    "Елец": ((60, 2), (154, 2), (250, 1), (319, 1)),
    "Ерш": ((20, 5), (29, 5), (40, 6), (89, 6)),
    "Жерех": ((8000, 1), (9000, 1)),
    "Карась золотой": ((30, 1), (189, 1), (350, 1), (1074, 1)),
    "Карась серебряный": ((30, 3), (189, 3), (350, 4), (1124, 4)),
    "Карп чешуйчатый": ((3000, 1), (11499, 1), (20000, 1), (23500, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5450, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Окунь": ((50, 6), (199, 6), (350, 8), (974, 8), (1600, 1), (2149, 1)),
    "Перловица": ((30, 1), (47, 1), (65, 1), (127, 1), (190, 1), (234, 1)),
    "Пескарь обыкновенный": ((15, 5), (24, 5)),
    "Плотва обыкновенная": ((50, 5), (174, 5), (300, 7), (749, 7), (1200, 1), (1599, 1)),
    "Подуст": ((150, 1), (474, 1), (800, 1), (1049, 1)),
    "Рак речной": ((100, 1), (149, 1), (200, 1), (264, 1)),
    "Сиг-пыжьян": ((700, 1), (2599, 1), (4500, 1), (5000, 1)),
    "Стерлядь": ((9000, 1), (9500, 1)),
    "Судак": ((1500, 1), (4749, 1), (8000, 1), (9500, 1)),
    "Таймень": ((50000, 1), (55000, 1)),
    "Уклейка": ((20, 5), (27, 5), (35, 6), (72, 6)),
    "Форель ручьевая": ((500, 2), (1749, 2), (3000, 1), (3999, 1)),
    "Хариус европейский": ((800, 2), (1999, 2), (3200, 1), (4349, 1)),
    "Хариус западносибирский": ((300, 1), (1149, 1), (2000, 1), (2249, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (14000, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (4750, 1)),
}


def load_belaya_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0007_seed_stary_ostrog_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_belaya_cafe_orders)]
