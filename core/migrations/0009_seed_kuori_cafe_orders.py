from django.db import migrations


WATERBODY_SLUG = "kuori"
FISH_NAME_ALIASES = {"Ерш": "Ёрш", "Форель озерная": "Форель озёрная"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Голец арктический": ((11000, 1), (13499, 1)),
    "Голец Куорский": ((22000, 1), (25999, 1)),
    "Гольян": ((15, 3), (24, 3)),
    "Густера": ((30, 5), (84, 5), (140, 6), (469, 6), (800, 1), (999, 1)),
    "Ерш": ((20, 5), (29, 5), (40, 6), (89, 6)),
    "Карась золотой": ((30, 3), (189, 3), (350, 4), (1074, 4)),
    "Карась серебряный": ((30, 3), (189, 3), (350, 3), (1124, 3)),
    "Карп чешуйчатый": ((3000, 1), (11499, 1), (20000, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5450, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1)),
    "Окунь": ((50, 6), (199, 6), (350, 8), (974, 8), (1600, 1), (2149, 1)),
    "Палия обыкновенная": ((5000, 1), (6299, 1)),
    "Пелядь": ((500, 1), (1749, 1), (3000, 1), (3499, 1)),
    "Плотва обыкновенная": ((50, 6), (174, 6), (300, 8), (749, 8), (1200, 1), (1599, 1)),
    "Ряпушка": ((120, 5), (309, 5), (500, 1), (649, 1)),
    "Сиг куорский": ((3500, 1), (4249, 1)),
    "Форель озерная": ((1600, 4), (5799, 4), (10000, 1), (12499, 1)),
    "Форель радужная": ((10000, 1), (11499, 1)),
    "Форель ручьевая": ((500, 1), (1749, 1)),
    "Форель севанская": ((9000, 1), (11999, 1)),
    "Хариус европейский": ((800, 1), (1999, 1), (3200, 1), (4100, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (15000, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_kuori_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0008_seed_belaya_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_kuori_cafe_orders)]
