from django.db import migrations


FLOAT = ["Маховое", "Болонское", "Матчевое"]
SPIN = ["Спиннинговое", "Кастинговое"]
BOTTOM = ["Пикерное", "Фидерное", "Карповое"]
RULES = (
    (1, 1, FLOAT, []),
    (3, 2, SPIN, []),
    (3, 3, BOTTOM, []),
    (4, 3, SPIN, ["Лёгкое", "Ультралёгкое"]),
    (7, 3, BOTTOM, []),
)


def update_conditions(apps, schema_editor, reverse=False):
    Quest = apps.get_model("quests", "Quest")
    quests = Quest.objects.using(schema_editor.connection.alias).filter(
        stage__group__quest_set__slug="anniversary-2026", stage__group__slug="base",
    )
    for stage, number, rods, power in RULES:
        quest = quests.filter(stage__number=stage, number=number)
        for field, selected in (("rods", rods), ("rod_power", power)):
            if selected:
                before, after = (selected, []) if reverse else ([], selected)
                quest.filter(**{field: before}).update(**{field: after})


def forward(apps, schema_editor):
    update_conditions(apps, schema_editor)


def backward(apps, schema_editor):
    update_conditions(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [("quests", "0025_count_distinct_new_year_trophies")]
    operations = [migrations.RunPython(forward, backward)]
