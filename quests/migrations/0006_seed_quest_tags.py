from django.db import migrations

from ._tag_data import ROWS


def quest_ids(apps, db):
    Quest = apps.get_model("quests", "Quest")
    slugs = {row[0] for row in ROWS}
    return {
        (slug, group, stage, number): pk
        for slug, group, stage, number, pk in Quest.objects.using(db)
        .filter(stage__group__quest_set__slug__in=slugs)
        .values_list("stage__group__quest_set__slug", "stage__group__slug", "stage__number", "number", "pk")
    }


def load(apps, schema_editor):
    db = schema_editor.connection.alias
    QuestTag = apps.get_model("quests", "QuestTag")
    ids = quest_ids(apps, db)
    QuestTag.objects.using(db).bulk_create([
        QuestTag(
            quest_id=ids[(slug, group, stage, number)], group_index=1, order=order,
            label=label, value=value, separator=separator, icon=icon,
            icon_reference=reference, icon_position=position,
        )
        for slug, group, stage, number, order, label, value, separator, icon, reference, position in ROWS
    ])


def remove(apps, schema_editor):
    db = schema_editor.connection.alias
    QuestTag = apps.get_model("quests", "QuestTag")
    ids = quest_ids(apps, db)
    orders = {}
    for slug, group, stage, number, order, *_ in ROWS:
        if (quest_id := ids.get((slug, group, stage, number))) is not None:
            orders.setdefault(quest_id, []).append(order)
    for quest_id, positions in orders.items():
        QuestTag.objects.using(db).filter(
            quest_id=quest_id, group_index=1, order__in=positions
        ).delete()


class Migration(migrations.Migration):
    dependencies = [("quests", "0005_alter_quest_options_alter_questgroup_options_and_more")]
    operations = [migrations.RunPython(load, remove)]
