from django.db import migrations


WATERBODY_SLUG = "losinoe"
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Вармоус": ((30, 5), (69, 5), (110, 7), (379, 7)),
    "Горбыль речной": ((1200, 1), (7349, 1), (13500, 1), (16249, 1)),
    "Доросома северная": ((30, 6), (114, 6), (200, 8), (649, 8)),
    "Краппи белый": ((50, 5), (144, 5), (240, 7), (794, 7), (1350, 1), (1674, 1)),
    "Краппи чёрный": ((240, 3), (919, 3), (1600, 1), (1899, 1)),
    "Лаврак полосатый": ((8999, 1), (30000, 1), (37499, 1)),
    "Лаврак полосатый гибридный": ((8000, 1),),
    "Окунь белый": ((250, 5), (999, 5)),
    "Окунь большеротый": ((800, 1), (3399, 1), (6000, 1), (6749, 1)),
    "Окунь малоротый": ((400, 2), (1699, 2), (3000, 1), (3749, 1)),
    "Окунь павлиний": ((500, 1), (2249, 1), (4000, 1), (4749, 1)),
    "Окунь пятнистый": ((400, 1), (1699, 1), (3000, 1), (3499, 1)),
    "Панцирник пятнистый": ((3000, 1), (3499, 1)),
    "Солнечник красноухий": ((230, 2), (964, 2), (1700, 1), (1999, 1)),
    "Солнечник синежаберный": ((50, 6), (134, 6), (220, 8), (709, 8)),
    "Сомик канальный": ((1200, 1), (7599, 1), (14000, 1), (16999, 1)),
    "Сомик оливковый": ((30000, 1), (37499, 1)),
    "Судак светлопёрый": ((800, 1), (3899, 1), (7000, 1), (7999, 1)),
}


def load_losinoe_cafe_orders(apps, schema_editor):
    db = schema_editor.connection.alias
    Waterbody = apps.get_model("waterbodies", "Waterbody")
    Fish = apps.get_model("fish", "Fish")
    CafeOrder = apps.get_model("core", "CafeOrder")

    waterbody = Waterbody.objects.using(db).filter(slug=WATERBODY_SLUG).first()
    if waterbody is None:
        raise RuntimeError(f"Импорт заказов кафе: не найден водоём {WATERBODY_SLUG!r}.")

    fish_ids = dict(
        Fish.objects.using(db).filter(name__in=ORDERS).values_list("name", "pk")
    )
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
    dependencies = [("core", "0003_seed_komarinoe_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_losinoe_cafe_orders)]
