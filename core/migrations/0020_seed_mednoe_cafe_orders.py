from django.db import migrations


WATERBODY_SLUG = "mednoe"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Голавль": ((750, 2), (2374, 2), (4000, 1), (5000, 1)),
    "Густера": ((30, 5), (84, 5), (140, 6), (469, 6), (800, 1), (999, 1)),
    "Ерш": ((20, 5), (29, 5), (40, 6), (89, 6)),
    "Карасекарп": ((450, 1), (1724, 1), (3000, 1), (3499, 1)),
    "Карась золотой": ((30, 3), (189, 3), (350, 4), (1074, 4)),
    "Карась серебряный": ((30, 4), (189, 4), (350, 5), (1124, 5)),
    "Карп голый": ((30000, 1), (37499, 1)),
    "Карп Динкенбюльский зеркальный": ((35000, 1), (39999, 1)),
    "Карп Динкенбюльский линейный": ((35000, 1), (39999, 1)),
    "Карп зеркальный": ((4000, 1), (14499, 1), (25000, 1), (32499, 1)),
    "Карп Кои Орэндзи Огон": ((25000, 1), (28499, 1)),
    "Карп Супер Фрикс": ((30000, 1), (34999, 1)),
    "Карп чешуйчатый": ((3000, 1), (11499, 1), (20000, 1), (24999, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5699, 1)),
    "Линь": ((1000, 1), (2699, 1), (4000, 1), (4999, 1)),
    "Линь Квольсдорфский": ((750, 1), (2374, 1), (4000, 1), (4999, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Окунь": ((50, 4), (199, 4), (350, 5), (974, 5), (1600, 1), (2149, 1)),
    "Плотва обыкновенная": ((50, 6), (174, 6), (300, 7), (749, 7), (1200, 1), (1599, 1)),
    "Ротан": ((20, 2), (49, 2)),
    "Уклейка": ((20, 4), (27, 4), (35, 5), (72, 5)),
    "Усач обыкновенный": ((8000, 1), (9999, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (13500, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_mednoe_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0019_seed_akhtuba_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_mednoe_cafe_orders)]
