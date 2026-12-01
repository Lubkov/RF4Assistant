from django.db import migrations


def correct_losinoe_hybrid_bass_order(apps, schema_editor):
    db = schema_editor.connection.alias
    Waterbody = apps.get_model("waterbodies", "Waterbody")
    Fish = apps.get_model("fish", "Fish")
    CafeOrder = apps.get_model("core", "CafeOrder")

    waterbody = Waterbody.objects.using(db).filter(slug="losinoe").first()
    if waterbody is None:
        raise RuntimeError("Исправление заказов кафе: не найден водоём 'losinoe'.")

    striped_bass = "Лаврак полосатый"
    hybrid_bass = "Лаврак полосатый гибридный"
    fish_names = {striped_bass, hybrid_bass}
    fish_ids = dict(
        Fish.objects.using(db).filter(name__in=fish_names).values_list("name", "pk")
    )
    missing = fish_names - fish_ids.keys()
    if missing:
        raise RuntimeError(
            f"Исправление заказов кафе ({waterbody.name}): в справочнике рыб отсутствуют "
            + ", ".join(sorted(missing))
        )

    orders = CafeOrder.objects.using(db)
    orders.update_or_create(
        waterbody_id=waterbody.pk,
        fish_id=fish_ids[hybrid_bass],
        position=2,
        defaults={"weight_g": 8999, "quantity": 1},
    )
    orders.filter(
        waterbody_id=waterbody.pk,
        fish_id=fish_ids[striped_bass],
        position=1,
        weight_g=8999,
        quantity=1,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0004_seed_losinoe_cafe_orders")]
    operations = [migrations.RunPython(correct_losinoe_hybrid_bass_order)]
