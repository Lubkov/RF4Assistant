def load_quest_set(apps, schema_editor, slug, title, rows):
    db = schema_editor.connection.alias
    quest_sets = apps.get_model("quests", "QuestSet").objects.using(db)
    groups = apps.get_model("quests", "QuestGroup").objects.using(db)
    stages = apps.get_model("quests", "QuestStage").objects.using(db)
    quests = apps.get_model("quests", "Quest").objects.using(db)
    waterbodies = apps.get_model("waterbodies", "Waterbody").objects.using(db)
    waterbody_ids = dict(waterbodies.values_list("slug", "pk"))

    quest_set = quest_sets.create(slug=slug, title=title, archived=True)
    for position, (group_slug, group_title) in enumerate(
        (("base", "Основные"), ("extra", "Экстра")), start=1
    ):
        group = groups.create(
            quest_set=quest_set, slug=group_slug, title=group_title, position=position
        )
        group_rows = [row for row in rows if row[0] == group_slug]
        stage_ids = {
            number: stages.create(group=group, number=number).pk
            for number in sorted({row[1] for row in group_rows})
        }
        for _, stage_number, number, description, amount, locations in group_rows:
            quest = quests.create(
                stage_id=stage_ids[stage_number], number=number,
                description=description, amount=amount,
            )
            quest.waterbodies.set([waterbody_ids[location] for location in locations])


def remove_quest_set(apps, schema_editor, slug):
    QuestSet = apps.get_model("quests", "QuestSet")
    QuestSet.objects.using(schema_editor.connection.alias).filter(slug=slug).delete()
