from itertools import groupby
from urllib.parse import urlencode

from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from fish.models import Fish
from records.models import Bait
from waterbodies.models import Waterbody

from .models import Quest, QuestFish, QuestSet, QuestTag

TAG_STATIC_ICONS = {
    QuestTag.Icon.TROPHY: "images/trophy.svg",
    QuestTag.Icon.RARE: "images/rarity-2.svg",
    QuestTag.Icon.RAREST: "images/rarity-3.svg",
}
FISH_CLASSIFICATION_ICONS = {
    "Трофей": "images/trophy.svg",
    "Редкий трофей": "images/rare-trophy.svg",
    "Редкий вид": TAG_STATIC_ICONS[QuestTag.Icon.RARE],
    "Редчайший вид": TAG_STATIC_ICONS[QuestTag.Icon.RAREST],
}
BAIT_TAG_FIELDS = (
    ("Наживка", "baits", Quest.BAIT_OPTIONS),
    ("Приманка", "lures", Quest.LURE_OPTIONS),
)


def tag_icon(tag, fish_by_name, bait_by_name):
    kind = tag.icon
    if kind == QuestTag.Icon.FISH_CATALOG:
        fish = fish_by_name.get(tag.icon_reference)
        return {"image": fish.image} if fish and fish.image else {"kind": QuestTag.Icon.FISH}
    if kind == QuestTag.Icon.BAIT_CATALOG:
        bait = bait_by_name.get(tag.icon_reference)
        return {"image": bait.image} if bait and bait.image else {}
    if kind == QuestTag.Icon.STATIC:
        return {"static_path": tag.icon_reference}
    if kind in TAG_STATIC_ICONS:
        return {"static_path": TAG_STATIC_ICONS[kind]}
    return {"kind": kind}


def fish_mass(requirement):
    grams = requirement.weight_g
    if grams is None:
        return ""
    if grams < 1000:
        weight = f"{grams} г"
    else:
        whole, fraction = divmod(grams, 1000)
        number = f"{whole},{fraction:03d}".rstrip("0").rstrip(",")
        weight = f"{number} кг"
    return f"{requirement.get_weight_limit_display()} {weight}"


def mass_tag(mass):
    return {
        "tag": {"label": "Масса", "value": mass, "icon_position": "label"},
        "icon": {"kind": QuestTag.Icon.MASS},
    }


def fish_tags_for(quest):
    requirements = list(quest.fish_requirements.all())
    shared_mass = ""
    if requirements and all(requirement.fish_id is not None for requirement in requirements):
        masses = {fish_mass(requirement) for requirement in requirements}
        if len(masses) == 1:
            shared_mass = masses.pop()

    for requirement in requirements:
        fish = requirement.fish
        mass = fish_mass(requirement)
        if fish:
            label = fish.name
            value = f"x {requirement.quantity}"
        else:
            label = "Вид рыбы"
            quantity = requirement.quantity
            if quantity == 1:
                value = "Любой"
            elif requirement.distinct_species:
                suffix = "разный вид" if quantity % 10 == 1 and quantity % 100 != 11 else "разных"
                value = f"{quantity} {suffix}"
            elif "Разная" in quest.baits and quest.bait_variety_count == quantity:
                value = "Любой"
            else:
                value = f"Любой x {quantity}"
        yield {
            "tag": {
                "label": label, "value": value, "icon_position": "label",
                "separator": quest.get_fish_join_display(),
                "mass": f"Масса {mass}" if fish and mass and not shared_mass else "",
            },
            "icon": {"image": fish.image} if fish and fish.image else {"kind": QuestTag.Icon.FISH},
        }
        if mass and not fish:
            yield mass_tag(mass)
    if shared_mass:
        yield mass_tag(shared_mass)


def index(request):
    return render(request, "quests/index.html", {"quest_sets": QuestSet.objects.filter(archived=False)})


def archive(request):
    return render(request, "quests/index.html", {
        "archived": True,
        "quest_sets": QuestSet.objects.filter(archived=True),
    })


def detail(request, slug, archived=False):
    quest_set = get_object_or_404(QuestSet, slug=slug, archived=archived)
    groups = list(quest_set.groups.prefetch_related(
        "stages__quests__waterbodies", "stages__quests__tags",
        Prefetch("stages__quests__fish_requirements", queryset=QuestFish.objects.select_related("fish")),
    ))
    active_group = next((group for group in groups if group.slug == request.GET.get("group")), None)
    search = request.GET.get("q", "").strip()
    search_text = search.casefold()
    waterbodies = list(Waterbody.objects.filter(is_active=True).order_by("sort_order", "name"))
    waterbody_slug = request.GET.get("waterbody", "")
    if waterbody_slug not in {waterbody.slug for waterbody in waterbodies}:
        waterbody_slug = ""

    filters = {}
    if search:
        filters["q"] = search
    if waterbody_slug:
        filters["waterbody"] = waterbody_slug

    tabs = [{
        "title": "Все",
        "url": f"{request.path}?{urlencode(filters)}" if filters else request.path,
        "active": active_group is None,
    }]
    for group in groups:
        tabs.append({
            "title": group.title,
            "icon": group.icon,
            "url": f"{request.path}?{urlencode(dict(filters, group=group.slug))}",
            "active": group == active_group,
        })

    sections = []
    for group in [active_group] if active_group else groups:
        stages = []
        for stage in group.stages.all():
            rows = []
            for quest in stage.quests.all():
                locations = list(quest.waterbodies.all())
                if search_text not in quest.description.casefold():
                    continue
                matches_waterbody = any(location.slug == waterbody_slug for location in locations)
                if waterbody_slug and locations and not matches_waterbody:
                    continue
                rows.append({"quest": quest, "locations": locations})
            if rows:
                stages.append({"number": stage.number, "rows": rows})
        if stages:
            sections.append({"group": group, "stages": stages})

    visible_rows = [row for section in sections for stage in section["stages"] for row in stage["rows"]]
    fish_names, bait_names = set(), set()
    for row in visible_rows:
        quest = row["quest"]
        for _, field, options in BAIT_TAG_FIELDS:
            bait_names.update(options[value] for value in getattr(quest, field) if options.get(value))
        for tag in quest.tags.all():
            if tag.icon == QuestTag.Icon.FISH_CATALOG:
                fish_names.add(tag.icon_reference)
            elif tag.icon == QuestTag.Icon.BAIT_CATALOG:
                bait_names.add(tag.icon_reference)
    fish_by_name = Fish.objects.in_bulk(fish_names, field_name="name")
    bait_by_name = Bait.objects.in_bulk(bait_names, field_name="name")
    for row in visible_rows:
        quest = row["quest"]
        tag_groups = [
            [{"tag": tag, "icon": tag_icon(tag, fish_by_name, bait_by_name)} for tag in tags]
            for _, tags in groupby(quest.tags.all(), key=lambda tag: tag.group_index)
        ]
        fish_tags = list(fish_tags_for(quest))
        sizes = [size for size in quest.fish_sizes if size in FISH_CLASSIFICATION_ICONS]
        rarities = [rarity for rarity in quest.fish_rarities if rarity in FISH_CLASSIFICATION_ICONS]
        fish_tags.extend(
            {
                "tag": {
                    "label": label, "icon_position": "label",
                    "separator": "или" if quest.fish_size_or_rarity and sizes and index == len(sizes) else "",
                },
                "icon": {"static_path": FISH_CLASSIFICATION_ICONS[label]},
            }
            for index, label in enumerate(sizes + rarities)
        )
        if fish_tags:
            tag_groups.insert(0, fish_tags)
        for label, selected, icon in (
            ("Удилище", quest.rods, QuestTag.Icon.ROD),
            ("Мощность удилища", quest.rod_power, ""),
        ):
            if not selected:
                continue
            if not tag_groups:
                tag_groups.append([])
            tag_groups[-1].append({
                "tag": {"label": label, "value": ", ".join(selected), "icon_position": "label"},
                "icon": {"kind": icon},
            })
        for label, field, options in BAIT_TAG_FIELDS:
            for value in getattr(quest, field):
                if not tag_groups:
                    tag_groups.append([])
                bait = bait_by_name.get(options.get(value))
                display_value = value
                if field == "baits" and value == "Разная" and quest.bait_variety_count:
                    display_value = f"Разная x {quest.bait_variety_count}"
                tag_groups[-1].append({
                    "tag": {"label": label, "value": display_value, "icon_position": "value"},
                    "icon": {"image": bait.image} if bait and bait.image else {},
                })
        row["tag_groups"] = tag_groups

    return render(request, "quests/detail.html", {
        "quest_set": quest_set,
        "tabs": tabs,
        "active_group": active_group,
        "search": search,
        "waterbody_slug": waterbody_slug,
        "waterbodies": waterbodies,
        "sections": sections,
    })
