from django.db import migrations


WATERBODY_SLUG = "ladozhskiy-arkhipelag"
FISH_NAME_ALIASES = {"Ерш": "Ёрш", "Форель озерная": "Форель озёрная"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Белоглазка": ((110, 3), (354, 3), (600, 1), (749, 1)),
    "Голавль": ((750, 1), (2374, 1), (4000, 1), (5499, 1)),
    "Гольян": ((15, 4), (24, 4)),
    "Густера": ((30, 4), (84, 4), (140, 5), (469, 5), (800, 1), (999, 1)),
    "Елец": ((60, 1), (154, 1), (250, 1), (319, 1)),
    "Ерш": ((20, 4), (29, 4), (40, 5), (89, 5)),
    "Карась золотой": ((30, 1), (189, 1), (350, 1), (1074, 1)),
    "Карась серебряный": ((30, 2), (189, 2), (350, 2), (1124, 2)),
    "Карп чешуйчатый": ((3000, 1), (11000, 1), (20000, 1), (22500, 1)),
    "Колюшка трёхиглая": ((10, 3), (17, 3), (25, 4), (47, 4)),
    "Корюшка": ((40, 5), (84, 5), (130, 1), (164, 1)),
    "Лещ": ((1000, 4), (2699, 4), (4400, 1), (5699, 1)),
    "Лосось атлантический": ((30000, 1), (32499, 1)),
    "Лосось ладожский": ((14000, 1), (16999, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Окунь": ((50, 5), (199, 5), (350, 6), (974, 6), (1600, 1), (2149, 1)),
    "Осётр балтийский": ((200000, 1), (249999, 1)),
    "Палия кряжевая": ((3000, 1), (3749, 1)),
    "Палия лудожная": ((5000, 1), (6299, 1)),
    "Палия обыкновенная": ((5000, 1), (6299, 1)),
    "Плотва обыкновенная": ((50, 3), (174, 3), (300, 4), (749, 4), (1200, 1), (1599, 1)),
    "Рипус": ((200, 3), (699, 3), (1200, 1), (1449, 1)),
    "Рыбец": ((300, 1), (899, 1), (1500, 1), (1949, 1)),
    "Ряпушка": ((120, 5), (309, 5), (500, 1), (649, 1)),
    "Сиг валаамский": ((1500, 1), (1999, 1)),
    "Сиг волховский": ((4000, 1), (5499, 1)),
    "Сиг вуоксинский": ((3000, 1), (3999, 1)),
    "Сиг ладожский озёрный": ((500, 1), (1749, 1), (3000, 1), (3499, 1)),
    "Сиг чёрный": ((500, 1), (1749, 1), (3500, 1), (4249, 1)),
    "Сиг-лудога": ((600, 1), (1799, 1), (3000, 1), (3999, 1)),
    "Синец": ((130, 1), (439, 1), (750, 1), (924, 1)),
    "Сом": ((100000, 1), (149999, 1)),
    "Судак": ((1500, 1), (4749, 1), (8000, 1), (9999, 1)),
    "Угорь": ((4000, 1), (5749, 1)),
    "Уклейка": ((20, 3), (27, 3), (35, 4), (72, 4)),
    "Форель озерная": ((1600, 1), (5799, 1), (10000, 1), (12499, 1)),
    "Хариус европейский": ((800, 1), (1999, 1), (3200, 1), (4349, 1)),
    "Щука обыкновенная": ((2000, 1), (6999, 1), (12000, 1), (15999, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_ladoga_archipelago_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0017_seed_yantarnoe_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_ladoga_archipelago_cafe_orders)]
