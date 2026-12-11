from django.db import migrations
from django.db.models import Q, Value
from django.db.models.functions import Replace


def archive_tags(apps, schema_editor):
    return apps.get_model("quests", "QuestTag").objects.using(schema_editor.connection.alias).filter(
        quest__stage__group__quest_set__slug__in=("anniversary-2026", "new-year-2026")
    )


def forward(apps, schema_editor):
    archive_tags(apps, schema_editor).filter(value__contains="≥ ").update(
        value=Replace("value", Value("≥ "), Value("от "))
    )


def backward(apps, schema_editor):
    archive_tags(apps, schema_editor).filter(
        Q(value__startswith="от ") | Q(value__startswith="Масса от ")
    ).update(value=Replace("value", Value("от "), Value("≥ ")))


class Migration(migrations.Migration):
    dependencies = [("quests", "0007_update_rod_tags")]
    operations = [migrations.RunPython(forward, backward)]
