from django.db import migrations


def target_quest(apps, db):
    Quest = apps.get_model("quests", "Quest")
    return Quest.objects.using(db).get(
        stage__group__quest_set__slug="anniversary-2026",
        stage__group__slug="base", stage__number=1, number=1,
    )


def forward(apps, schema_editor):
    db = schema_editor.connection.alias
    quest = target_quest(apps, db)
    QuestTag = apps.get_model("quests", "QuestTag")
    QuestTag.objects.using(db).filter(quest_id=quest.pk, label="Наживка", value="× 8 видов").update(
        value="Разная"
    )
    QuestFish = apps.get_model("quests", "QuestFish")
    QuestFish.objects.using(db).update_or_create(
        quest_id=quest.pk, fish_id=None, distinct_species=False,
        defaults={"quantity": 8, "weight_g": None},
    )


def backward(apps, schema_editor):
    db = schema_editor.connection.alias
    quest = target_quest(apps, db)
    QuestTag = apps.get_model("quests", "QuestTag")
    QuestTag.objects.using(db).filter(quest_id=quest.pk, label="Наживка", value="Разная").update(
        value="× 8 видов"
    )
    QuestFish = apps.get_model("quests", "QuestFish")
    QuestFish.objects.using(db).filter(
        quest_id=quest.pk, fish_id=None, distinct_species=False, quantity=8, weight_g=None,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("quests", "0019_correct_palia_weight")]
    operations = [migrations.RunPython(forward, backward)]
