from django.db import migrations


WATERBODY_SLUG = "yama"
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Валёк": ((1200, 1), (1399, 1)),
    "Голец арктический": ((11000, 1), (13499, 1)),
    "Голец Леванидова": ((1600, 1), (1849, 1)),
    "Голец сибирский-усач": ((20, 3), (24, 3), (30, 4), (47, 4)),
    "Горбуша": ((3000, 1), (3499, 1)),
    "Кета": ((1800, 3), (4899, 3), (8000, 1), (8999, 1)),
    "Кижуч": ((5500, 1), (6249, 1)),
    "Колюшка девятииглая": ((10, 3), (17, 3), (25, 4), (47, 4)),
    "Корюшка азиатская": ((80, 6), (174, 6), (270, 1), (294, 1)),
    "Краснопёр монгольский": ((2500, 1), (2849, 1)),
    "Краснопёр-Угай крупночешуйчатый": ((200, 2), (699, 2), (1200, 1), (1349, 1)),
    "Кунджа": ((10000, 1), (11999, 1)),
    "Ленок острорылый": ((5500, 1), (6249, 1)),
    "Ленок тупорылый": ((7500, 1), (8249, 1)),
    "Мальма": ((7500, 1), (8749, 1)),
    "Микижа": ((8000, 1), (8999, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Нейва": ((1400, 1), (1549, 1)),
    "Нерка": ((4500, 1), (5249, 1)),
    "Окунь": ((50, 1), (199, 1), (350, 1), (974, 1), (1600, 1), (2050, 1)),
    "Сима": ((6500, 1), (7249, 1)),
    "Сима жилая": ((5000, 1), (5749, 1)),
    "Хариус восточносибирский": ((300, 2), (1149, 2), (2000, 1), (2249, 1)),
    "Чавыча": ((40000, 1), (49999, 1)),
    "Чукучан": ((400, 1), (1099, 1), (1800, 1), (1999, 1)),
}


def load_yama_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0011_seed_norwegian_sea_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_yama_cafe_orders)]
