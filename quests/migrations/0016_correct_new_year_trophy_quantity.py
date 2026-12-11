from django.db import migrations


def update_quantity(apps, schema_editor, old, new):
    QuestFish = apps.get_model("quests", "QuestFish")
    QuestFish.objects.using(schema_editor.connection.alias).filter(
        quest__stage__group__quest_set__slug="new-year-2026",
        quest__stage__group__slug="base",
        quest__stage__number=7,
        quest__number=2,
        fish__isnull=True,
        distinct_species=False,
        quantity=old,
    ).update(quantity=new)


def forward(apps, schema_editor):
    update_quantity(apps, schema_editor, 1, 2)


def backward(apps, schema_editor):
    update_quantity(apps, schema_editor, 2, 1)


class Migration(migrations.Migration):
    dependencies = [("quests", "0015_fish_size_tags")]
    operations = [migrations.RunPython(forward, backward)]
