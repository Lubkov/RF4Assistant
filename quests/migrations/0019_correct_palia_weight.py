from django.db import migrations


DESCRIPTION = (
    "Поймать на водоемах оз. Куори, Ладожское оз. либо Ладожский архипелаг "
    "палию обыкновенную, палию кряжевую, либо палию лудожную массой не менее 3 "
)
PALIA = ("Палия обыкновенная", "Палия кряжевая", "Палия лудожная")


def update_quest(apps, schema_editor, old_unit, new_unit, old_weight, new_weight):
    db = schema_editor.connection.alias
    Quest = apps.get_model("quests", "Quest")
    quest = Quest.objects.using(db).get(
        stage__group__quest_set__slug="anniversary-2026",
        stage__group__slug="extra",
        stage__number=6,
        number=2,
    )
    if quest.description == DESCRIPTION + old_unit:
        quest.description = DESCRIPTION + new_unit
        quest.save(using=db, update_fields=["description"])

    QuestFish = apps.get_model("quests", "QuestFish")
    QuestFish.objects.using(db).filter(
        quest_id=quest.pk, fish__name__in=PALIA, weight_limit="min", weight_g=old_weight,
    ).update(weight_g=new_weight)


def forward(apps, schema_editor):
    update_quest(apps, schema_editor, "кш", "кг", None, 3000)


def backward(apps, schema_editor):
    update_quest(apps, schema_editor, "кг", "кш", 3000, None)


class Migration(migrations.Migration):
    dependencies = [("quests", "0018_anniversary_fish_classification")]
    operations = [migrations.RunPython(forward, backward)]
