from django.db import migrations


WATERBODY_SLUG = "nizhnyaya-tunguska"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Валёк": ((1200, 1), (1399, 1)),
    "Голец арктический": ((11000, 1), (13499, 1)),
    "Голец Дрягина": ((10000, 1), (11999, 1)),
    "Голец сибирский-усач": ((20, 3), (24, 3), (30, 3), (47, 3)),
    "Гольян озёрный": ((15, 5), (24, 5), (35, 6), (67, 6)),
    "Горбуша": ((3000, 1), (3499, 1)),
    "Елец сибирский": ((60, 3), (154, 3), (250, 1), (319, 1)),
    "Ерш": ((20, 3), (29, 3), (40, 4), (89, 4)),
    "Карась золотой": ((30, 1), (189, 1), (350, 2), (1074, 2)),
    "Карась серебряный": ((30, 2), (189, 2), (350, 2), (1124, 2)),
    "Колюшка трёхиглая": ((10, 3), (17, 3), (25, 4), (47, 4)),
    "Корюшка азиатская": ((80, 6), (174, 6), (270, 1), (294, 1)),
    "Ленок острорылый": ((5500, 1), (6249, 1)),
    "Лещ восточный": ((1000, 2), (2699, 2), (4400, 1), (5699, 1)),
    "Линь": ((650, 1), (2324, 1), (4000, 1), (4999, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Муксун": ((6000, 1), (7499, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Нельма": ((25000, 1), (27499, 1)),
    "Окунь": ((50, 5), (199, 5), (350, 6), (974, 6), (1600, 1), (2149, 1)),
    "Омуль арктический": ((500, 1), (1749, 1), (3000, 1), (3499, 1)),
    "Омуль байкальский": ((6000, 1), (6499, 1)),
    "Осётр восточносибирский": ((100000, 1), (124999, 1)),
    "Пелядь": ((500, 4), (1749, 4), (3000, 1), (3499, 1)),
    "Перловица": ((30, 1), (47, 1), (65, 1), (127, 1), (190, 1), (234, 1)),
    "Пескарь сибирский": ((15, 2), (24, 2), (35, 3), (92, 3)),
    "Плотва сибирская": ((30, 5), (89, 5), (150, 6), (374, 6), (600, 1), (649, 1)),
    "Подкаменщик сибирский": ((10, 3), (14, 3), (20, 4), (31, 4)),
    "Ряпушка сибирская": ((130, 4), (464, 4), (800, 1), (949, 1)),
    "Сиг-пыжьян": ((700, 1), (2599, 1), (4500, 1), (5249, 1)),
    "Сом амурский": ((1000, 1), (2999, 1), (5000, 1), (5999, 1)),
    "Стерлядь сибирская": ((9000, 1), (11499, 1)),
    "Таймень": ((50000, 1), (64999, 1)),
    "Тугун": ((20, 2), (39, 2), (60, 1), (64, 1)),
    "Форель ручьевая": ((500, 2), (1749, 2), (3000, 1), (3999, 1)),
    "Хариус восточносибирский": ((300, 2), (1149, 2), (2000, 1), (2249, 1)),
    "Хариус западносибирский": ((300, 2), (1149, 2), (2000, 1), (2249, 1)),
    "Чир": ((1000, 3), (3999, 3), (7000, 1), (8499, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (15999, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_nizhnyaya_tunguska_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0012_seed_yama_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_nizhnyaya_tunguska_cafe_orders)]
