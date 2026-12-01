from django.db import migrations


WATERBODY_SLUG = "komarinoe"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Вьюн": ((20, 2), (34, 2), (50, 2), (124, 2), (200, 1), (224, 1)),
    "Голавль": ((750, 2), (2374, 2), (4000, 1), (4500, 1)),
    "Густера": ((30, 5), (84, 5), (140, 6), (469, 6), (800, 1), (999, 1)),
    "Ерш": ((20, 5), (29, 5), (40, 6), (89, 6)),
    "Карась золотой": ((30, 5), (189, 5), (350, 6), (1074, 6)),
    "Карась серебряный": ((30, 3), (189, 3), (350, 3), (1124, 3)),
    "Карп зеркальный": ((4000, 1), (14499, 1), (25000, 1), (26000, 1)),
    "Карп чешуйчатый": ((3000, 1), (11499, 1), (20000, 1), (23500, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5699, 1)),
    "Линь": ((1000, 1), (2699, 1), (4000, 1), (5699, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Окунь": ((50, 5), (199, 5), (350, 7), (974, 7), (1600, 1), (2149, 1)),
    "Плотва обыкновенная": ((50, 5), (174, 5), (300, 7), (749, 7), (1200, 1), (1599, 1)),
    "Ротан": ((20, 3), (49, 3)),
    "Уклейка": ((20, 5), (27, 5), (35, 6), (72, 6)),
    "Щука обыкновенная": ((2000, 1), (6999, 1), (12000, 1), (12500, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_komarinoe_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0002_expand_cafe_order_positions")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_komarinoe_cafe_orders)]
