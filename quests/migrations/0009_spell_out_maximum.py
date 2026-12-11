from django.db import migrations
from django.db.models import Value
from django.db.models.functions import Replace


def archive_tags(apps, schema_editor):
    QuestTag = apps.get_model("quests", "QuestTag")
    return QuestTag.objects.using(schema_editor.connection.alias).filter(
        quest__stage__group__quest_set__slug__in=("anniversary-2026", "new-year-2026")
    )


def forward(apps, schema_editor):
    archive_tags(apps, schema_editor).filter(value__contains="≤ ").update(
        value=Replace("value", Value("≤ "), Value("до "))
    )


def backward(apps, schema_editor):
    archive_tags(apps, schema_editor).filter(value__startswith="до ").update(
        value=Replace("value", Value("до "), Value("≤ "))
    )


class Migration(migrations.Migration):
    dependencies = [("quests", "0008_spell_out_minimum_weight")]
    operations = [migrations.RunPython(forward, backward)]
