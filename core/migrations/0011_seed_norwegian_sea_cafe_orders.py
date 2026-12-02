from django.db import migrations


WATERBODY_SLUG = "norvezhskoe-more"
# Entries are (weight in grams, quantity), in ascending weight order.
ORDERS = {
    "Бельдюга европейская": ((180, 2), (539, 2), (800, 1), (1099, 1)),
    "Берикс красный": ((9000, 1), (10499, 1)),
    "Гребешок исландский": ((100, 1), (224, 1), (350, 1), (399, 1)),
    "Зубатка полосатая": ((2000, 1), (8249, 1), (14500, 1), (16749, 1)),
    "Зубатка пятнистая": ((17000, 1), (19499, 1)),
    "Зубатка синяя": ((13000, 1), (14999, 1)),
    "Кальмар обыкновенный": ((2000, 1), (2199, 1)),
    "Камбала морская": ((800, 2), (2649, 2), (4500, 1), (4999, 1)),
    "Камбала палтусовидная": ((700, 1), (2349, 1), (4000, 1), (4499, 1)),
    "Камбала хоботная": ((450, 1), (1724, 1), (3000, 1), (3499, 1)),
    "Катран": ((7000, 1), (8499, 1)),
    "Керчак европейский": ((600, 6), (1799, 6), (3000, 1), (3499, 1)),
    "Конгер": ((60000, 1), (67499, 1)),
    "Краб камчатский": ((7500, 1), (8249, 1)),
    "Краб съедобный": ((500, 1), (1149, 1), (1800, 1), (1999, 1)),
    "Ликод полуголый": ((1200, 1), (1349, 1)),
    "Ликод Эсмарка": ((2500, 1), (2899, 1)),
    "Макрель атлантическая": ((400, 4), (1199, 4), (2000, 1), (2399, 1)),
    "Менёк": ((2500, 2), (10249, 2), (18000, 1), (20999, 1)),
    "Мерланг": ((3000, 1), (3499, 1)),
    "Мерлуза": ((1500, 1), (5249, 1), (9000, 1), (10499, 1)),
    "Мидия": ((40, 1), (84, 1), (130, 1), (139, 1)),
    "Мольва голубая": ((25000, 1), (29999, 1)),
    "Мольва обыкновенная": ((30000, 1), (34999, 1)),
    "Морской чёрт": ((35000, 1), (39999, 1)),
    "Окунь морской золотистый": ((9000, 1), (9999, 1)),
    "Окунь морской норвежский": ((600, 6), (1799, 6), (3000, 1), (3499, 1)),
    "Окунь-клювач": ((1100, 1), (3299, 1), (5500, 1), (6249, 1)),
    "Палтус атлантический": ((150000, 1), (184999, 1)),
    "Палтус синекорый": ((25000, 1), (28499, 1)),
    "Пикша": ((1500, 3), (6249, 3), (11000, 1), (11999, 1)),
    "Пинагор": ((6000, 1), (6749, 1)),
    "Поллак": ((1500, 1), (6249, 1), (11000, 1), (12499, 1)),
    "Путассу северная": ((200, 6), (549, 6), (900, 1), (1049, 1)),
    "Сайда": ((3000, 4), (10999, 4), (19000, 1), (21999, 1)),
    "Сайра атлантическая": ((150, 4), (374, 4), (600, 1), (674, 1)),
    "Сардина европейская": ((50, 3), (114, 3), (180, 1), (209, 1)),
    "Сельдь атлантическая": ((180, 1), (489, 1), (800, 1), (899, 1)),
    "Скат колючий": ((11000, 1), (12499, 1)),
    "Скат полярный": ((8000, 1), (8999, 1)),
    "Треска атлантическая": ((50000, 1), (57499, 1)),
    "Тюрбо": ((14000, 1), (15999, 1)),
    "Центролоф чёрный": ((24000, 1), (26499, 1)),
}


def load_norwegian_sea_cafe_orders(apps, schema_editor):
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
    dependencies = [("core", "0010_seed_volkhov_cafe_orders")]
    # Reversing would require the original values of overwritten orders.
    operations = [migrations.RunPython(load_norwegian_sea_cafe_orders)]
