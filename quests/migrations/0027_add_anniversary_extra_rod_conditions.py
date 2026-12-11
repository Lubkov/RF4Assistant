from django.db import migrations


LIGHT_POWERS = ["Среднелёгкое", "Лёгкое", "Ультралёгкое"]
RULES = (
    (1, 3, "rod_power", LIGHT_POWERS),
    (2, 2, "rods", ["Маховое"]),
    (2, 3, "rods", ["Спиннинговое", "Кастинговое"]),
    (2, 3, "rod_power", LIGHT_POWERS),
    (3, 1, "rods", ["Пикерное", "Фидерное"]),
    (5, 3, "rods", ["Маховое"]),
    (7, 2, "rod_power", ["Ультралёгкое"]),
)


def update_conditions(apps, schema_editor, reverse=False):
    Quest = apps.get_model("quests", "Quest")
    quests = Quest.objects.using(schema_editor.connection.alias).filter(
        stage__group__quest_set__slug="anniversary-2026", stage__group__slug="extra",
    )
    for stage, number, field, values in RULES:
        before, after = (values, []) if reverse else ([], values)
        quests.filter(stage__number=stage, number=number, **{field: before}).update(**{field: after})


def forward(apps, schema_editor):
    update_conditions(apps, schema_editor)


def backward(apps, schema_editor):
    update_conditions(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [("quests", "0026_add_anniversary_rod_conditions")]
    operations = [migrations.RunPython(forward, backward)]
