from django.db import migrations


def update_mode(apps, schema_editor, old, new):
    QuestFish = apps.get_model("quests", "QuestFish")
    QuestFish.objects.using(schema_editor.connection.alias).filter(
        quest__stage__group__quest_set__slug="new-year-2026",
        quest__stage__group__slug="base",
        quest__stage__number=7,
        quest__number=2,
        fish__isnull=True,
        quantity=2,
        distinct_species=old,
    ).update(distinct_species=new)


def forward(apps, schema_editor):
    update_mode(apps, schema_editor, False, True)


def backward(apps, schema_editor):
    update_mode(apps, schema_editor, True, False)


class Migration(migrations.Migration):
    dependencies = [("quests", "0024_boat_tag_icon")]
    operations = [migrations.RunPython(forward, backward)]
