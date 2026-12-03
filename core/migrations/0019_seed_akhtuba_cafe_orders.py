from django.db import migrations


WATERBODY_SLUG = "akhtuba"
FISH_NAME_ALIASES = {"Ерш": "Ёрш"}
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Амур белый": ((4000, 1), (15999, 1), (28000, 1), (33999, 1)),
    "Белоглазка": ((110, 3), (354, 3), (600, 1), (749, 1)),
    "Белорыбица": ((15000, 1), (19999, 1)),
    "Буффало большеротый": ((2000, 1), (8499, 1), (15000, 1), (17499, 1)),
    "Вобла": ((130, 2), (314, 2), (500, 1), (649, 1)),
    "Вьюн": ((20, 2), (49, 2), (80, 2), (139, 2), (200, 1), (224, 1)),
    "Голавль": ((750, 3), (2374, 3), (4000, 1), (5499, 1)),
    "Густера": ((30, 5), (84, 5), (140, 6), (469, 6), (800, 1), (999, 1)),
    "Дрейссена речная": ((20, 1), (31, 1), (45, 1), (97, 1), (150, 1), (179, 1)),
    "Елец": ((60, 2), (154, 2), (250, 1), (319, 1)),
    "Ерш": ((20, 5), (29, 5), (40, 6), (89, 6)),
    "Жерех": ((8000, 1), (10499, 1)),
    "Карась золотой": ((30, 1), (189, 1), (350, 2), (1074, 2)),
    "Карась серебряный": ((30, 5), (189, 5), (350, 6), (1124, 6)),
    "Карп чешуйчатый": ((3000, 1), (11000, 1), (20000, 1), (24999, 1)),
    "Колюшка малая южная": ((10, 2), (17, 2), (25, 3), (47, 3)),
    "Краснопёрка": ((250, 3), (874, 3), (1500, 1), (1749, 1)),
    "Кутум": ((5000, 1), (5999, 1)),
    "Лещ": ((1000, 3), (2699, 3), (4400, 1), (5699, 1)),
    "Лещ восточный": ((1000, 2), (2699, 2), (4400, 1), (5699, 1)),
    "Линь": ((1000, 1), (2699, 1), (4000, 1), (4999, 1)),
    "Лосось каспийский": ((30000, 1), (39999, 1)),
    "Лягушка": ((30, 1), (64, 1)),
    "Налим": ((1200, 1), (5099, 1), (9000, 1), (11499, 1)),
    "Окунь": ((50, 6), (199, 6), (350, 8), (974, 8), (1600, 1), (2149, 1)),
    "Осётр русский": ((50000, 1), (74999, 1)),
    "Перловица": ((30, 1), (47, 1), (65, 1), (127, 1), (190, 1), (234, 1)),
    "Пескарь обыкновенный": ((15, 3), (24, 3)),
    "Плотва обыкновенная": ((50, 6), (174, 6), (300, 8), (749, 8), (1200, 1), (1599, 1)),
    "Подуст": ((150, 2), (474, 2), (800, 1), (1049, 1)),
    "Пузанок каспийский": ((60, 1), (154, 1), (250, 1), (294, 1)),
    "Рак речной": ((100, 1), (149, 1), (200, 1), (264, 1)),
    "Сазан": ((25000, 1), (29999, 1)),
    "Севрюга": ((50000, 1), (59999, 1)),
    "Сельдь Бражникова": ((700, 1), (849, 1)),
    "Сельдь Кесслера": ((350, 3), (774, 3), (1200, 1), (1449, 1)),
    "Синец": ((130, 1), (439, 1), (750, 1), (924, 1)),
    "Сом": ((100000, 1), (149999, 1)),
    "Стерлядь": ((9000, 1), (11499, 1)),
    "Судак": ((1500, 1), (4749, 1), (8000, 1), (9999, 1)),
    "Толстолобик белый": ((25000, 1), (32499, 1)),
    "Толстолобик пёстрый": ((30000, 1), (37499, 1)),
    "Уклейка": ((20, 6), (27, 6), (35, 8), (72, 8)),
    "Усач короткоголовый": ((13000, 1), (15499, 1)),
    "Чехонь": ((50, 6), (149, 6), (250, 8), (874, 8), (1500, 1), (1749, 1)),
    "Шемая каспийская": ((130, 1), (364, 1), (600, 1), (749, 1)),
    "Щука обыкновенная": ((2000, 2), (6999, 2), (12000, 1), (15999, 1)),
    "Язь": ((650, 1), (2324, 1), (4000, 1), (5249, 1)),
}


def load_akhtuba_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0018_seed_ladoga_archipelago_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_akhtuba_cafe_orders)]
