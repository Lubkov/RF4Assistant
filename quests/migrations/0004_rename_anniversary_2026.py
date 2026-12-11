from django.db import migrations


def rename(apps, schema_editor, old_title, new_title):
    QuestSet = apps.get_model("quests", "QuestSet")
    QuestSet.objects.using(schema_editor.connection.alias).filter(
        slug="anniversary-2026", title=old_title
    ).update(title=new_title)


def forward(apps, schema_editor):
    rename(apps, schema_editor, "Юбилейные задания 2026", "Юбилейные задания 2026 года")


def backward(apps, schema_editor):
    rename(apps, schema_editor, "Юбилейные задания 2026 года", "Юбилейные задания 2026")


class Migration(migrations.Migration):
    dependencies = [("quests", "0003_seed_new_year_2026")]
    operations = [migrations.RunPython(forward, backward)]
