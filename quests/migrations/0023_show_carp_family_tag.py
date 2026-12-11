from django.db import migrations


OLD_TAG = dict(label="Карповые виды рыбы", value="", icon="", icon_reference="", icon_position="label")
NEW_TAG = dict(
    label="Вид рыбы", value="Карповые", icon="fish_catalog",
    icon_reference="Карп чешуйчатый", icon_position="value",
)


def update_tag(apps, schema_editor, before, after):
    QuestTag = apps.get_model("quests", "QuestTag")
    QuestTag.objects.using(schema_editor.connection.alias).filter(
        quest__stage__group__quest_set__slug="new-year-2026",
        quest__stage__group__slug="base",
        quest__stage__number=6,
        quest__number=2,
        **before,
    ).update(**after)


def forward(apps, schema_editor):
    update_tag(apps, schema_editor, OLD_TAG, NEW_TAG)


def backward(apps, schema_editor):
    update_tag(apps, schema_editor, NEW_TAG, OLD_TAG)


class Migration(migrations.Migration):
    dependencies = [("quests", "0022_anniversary_bait_variety")]
    operations = [migrations.RunPython(forward, backward)]
