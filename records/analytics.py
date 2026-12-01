"""Summary of distinct weekly catches, grouped by waterbody, fish and bait combination."""
from datetime import date
from itertools import zip_longest

from django.db.models import Exists, OuterRef

from fish.models import Fish
from .models import Bait, Catch, WeeklyCatchRegion
from .sources import REGION_NAMES


SORT_OPTIONS = (
    ("count", "Количество рекордов"),
    ("weight", "Максимальный вес"),
    ("fish", "Название рыбы"),
)


def _bait_combination(catch):
    names = [part.strip() for part in (catch["bait"] or "").split(";") if part.strip()]
    ids = (catch["bait1_id"], catch["bait2_id"])
    indices = sorted(range(len(names)), key=names.__getitem__)
    return (
        tuple(names[index] for index in indices) or ("(не указана)",),
        tuple(ids[index] if index < len(ids) else None for index in indices),
    )


def format_weight(weight_g, *, trim_zeros=False):
    """Human-readable weight with no loss of gram precision."""
    if weight_g < 1000:
        return f"{weight_g} г"
    kilograms = f"{weight_g / 1000:,.3f}".replace(",", " ")
    if trim_zeros:
        kilograms = kilograms.rstrip("0").rstrip(".")
    return f"{kilograms} кг"


def trophy_tier(catch):
    weight = catch["weight_g"]
    trophy_weight = catch["fish__trophy_weight"]
    rare_weight = catch["fish__super_trophy_weight"]
    if rare_weight is not None and weight >= rare_weight:
        return 2
    if trophy_weight is not None:
        return 1 if weight >= trophy_weight else 0
    return -1


def update_max_weight(row, catch, tier):
    weight = catch["weight_g"]
    if weight < row["max_weight_g"]:
        return

    # A bait row can contain equally heavy catches of different species.
    if weight == row["max_weight_g"]:
        tier = max(tier, row["max_weight_trophy"])
    row["max_weight_g"] = weight
    row["max_weight_trophy"] = tier


def _catch_details(catch, tier):
    return {
        "date": catch["caught_date"].isoformat(),
        "date_display": catch["caught_date"].strftime("%d.%m.%Y"),
        "weight_g": catch["weight_g"],
        "weight_display": format_weight(catch["weight_g"]),
        "trophy": tier,
        "player": catch["player"],
    }


def report(
    *, date_from, date_to, waterbody_id=None, fish_id=None, region="ALL", sort="count",
    bait_limit=None, fish_name=None, waterbody_name=None,
):
    if isinstance(date_from, str):
        date_from = date.fromisoformat(date_from)
    if isinstance(date_to, str):
        date_to = date.fromisoformat(date_to)
    if date_from > date_to:
        raise ValueError("date_from must be <= date_to")
    region = region.upper()
    if region != "ALL" and region not in REGION_NAMES:
        raise ValueError("Unknown region")
    if sort not in dict(SORT_OPTIONS):
        raise ValueError("Unknown sort order")

    weekly = WeeklyCatchRegion.objects.filter(catch_id=OuterRef("pk"))
    if region != "ALL":
        weekly = weekly.filter(region=region)
    qs = Catch.objects.annotate(in_weekly=Exists(weekly)).filter(
        in_weekly=True,
        caught_date__range=(date_from, date_to),
    )
    if waterbody_id is not None:
        qs = qs.filter(waterbody_id=waterbody_id)
    elif waterbody_name is not None:
        qs = qs.filter(waterbody_id__isnull=True, waterbody_name=waterbody_name)
    if fish_id is not None:
        qs = qs.filter(fish_id=fish_id)
    elif fish_name is not None:
        qs = qs.filter(fish_id__isnull=True, fish_name=fish_name)

    groups = {}
    include_catches = bait_limit is None
    # The query reads only required fields and avoids a DB request per record.
    values = (
        "waterbody_id", "waterbody_name", "fish_id", "fish_name", "weight_g",
        "bait", "bait1_id", "bait2_id",
        "fish__trophy_weight", "fish__super_trophy_weight",
    )
    if include_catches:
        values += ("caught_date", "player")
    for catch in qs.values(*values).iterator():
        key = (
            ("id", catch["waterbody_id"]) if catch["waterbody_id"] is not None else ("name", catch["waterbody_name"]),
            ("id", catch["fish_id"]) if catch["fish_id"] is not None else ("name", catch["fish_name"]),
        )
        row = groups.setdefault(key, {
            "waterbody_id": catch["waterbody_id"],
            "waterbody": catch["waterbody_name"],
            "fish_id": catch["fish_id"],
            "fish": catch["fish_name"],
            "max_weight_g": 0,
            "max_weight_trophy": -1,
            "total_weight_g": 0,
            "record_count": 0,
            "baits": {},
            "catches": [],
        })
        row["record_count"] += 1
        row["total_weight_g"] += catch["weight_g"]
        tier = trophy_tier(catch)
        update_max_weight(row, catch, tier)
        bait_names, ids = _bait_combination(catch)
        if include_catches:
            row["catches"].append({
                **_catch_details(catch, tier),
                "bait_names": bait_names,
                "bait_ids": ids,
            })
        bait = row["baits"].setdefault(bait_names, {
            "count": 0, "total_weight_g": 0,
            "max_weight_g": 0, "max_weight_trophy": -1,
            "ids": (None, None),
        })
        bait["count"] += 1
        if include_catches:
            bait["total_weight_g"] += catch["weight_g"]
            update_max_weight(bait, catch, tier)
        # Only the first bait has an icon on the source website, but both can
        # have local icons once they have appeared in the first position.
        if not any(bait["ids"]):
            bait["ids"] = ids

    fish_ids = {g["fish_id"] for g in groups.values() if g["fish_id"] is not None}
    fish_images = {
        pk: image for pk, image in Fish.objects.filter(pk__in=fish_ids).values_list("pk", "image")
        if image
    }
    for item in groups.values():
        item["bait_count"] = len(item["baits"])
        ranked_baits = sorted(
            item["baits"].items(), key=lambda entry: (-entry[1]["count"], " и ".join(entry[0])),
        )
        item["ranked_baits"] = ranked_baits[:bait_limit]

    bait_ids = {
        bid for group in groups.values() for _, bait in group["ranked_baits"]
        for bid in bait["ids"] if bid is not None
    }
    bait_ids.update(
        bid for group in groups.values() for catch in group["catches"]
        for bid in catch["bait_ids"] if bid is not None
    )
    bait_images = {
        pk: image for pk, image in Bait.objects.filter(pk__in=bait_ids).values_list("pk", "image")
        if image
    }
    # ImageField stores paths relative to MEDIA_URL; do not construct guessed URLs.
    from django.core.files.storage import default_storage

    def image_url(path):
        if not path:
            return None
        return default_storage.url(path)

    def bait_components(names, ids):
        return [
            {"name": name, "image_url": image_url(bait_images.get(bid))}
            for name, bid in zip_longest(names, ids)
            if name is not None
        ]

    waterbodies = {}
    for item in groups.values():
        item["catches"].sort(key=lambda catch: (catch["weight_g"], catch["date"]), reverse=True)
        for catch in item["catches"]:
            catch["baits"] = bait_components(catch.pop("bait_names"), catch.pop("bait_ids"))
        item["fish_image_url"] = image_url(fish_images.get(item["fish_id"]))
        item["weight_display"] = format_weight(item["max_weight_g"])
        item["average_weight_display"] = format_weight(round(item["total_weight_g"] / item["record_count"]))
        item["bait_details"] = []
        for names, bait in item.pop("ranked_baits"):
            detail = {
                "bait": " и ".join(names),
                "count": bait["count"],
                "components": bait_components(names, bait["ids"]),
            }
            if include_catches:
                detail.update(
                    images=[image_url(bait_images.get(bid)) for bid in bait["ids"] if bid],
                    average_weight_display=format_weight(round(bait["total_weight_g"] / bait["count"])),
                    weight_display=format_weight(bait["max_weight_g"]),
                    max_weight_trophy=bait["max_weight_trophy"],
                )
            item["bait_details"].append(detail)
        item["baits"] = [{"bait": b["bait"], "count": b["count"]} for b in item["bait_details"]]
        wb_key = ("id", item["waterbody_id"]) if item["waterbody_id"] is not None else ("name", item["waterbody"])
        wb = waterbodies.setdefault(wb_key, {
            "id": item["waterbody_id"], "name": item["waterbody"],
            "record_count": 0, "fish_count": 0, "rows": [],
        })
        wb["record_count"] += item["record_count"]
        wb["fish_count"] += 1
        wb["rows"].append(item)

    def row_sort(item):
        if sort == "weight":
            return (-item["max_weight_g"], -item["record_count"], item["fish"].casefold())
        if sort == "fish":
            return (item["fish"].casefold(), -item["record_count"])
        return (-item["record_count"], -item["max_weight_g"], item["fish"].casefold())

    result_groups = list(waterbodies.values())
    for wb in result_groups:
        wb["rows"].sort(key=row_sort)
    result_groups.sort(key=lambda wb: (-wb["record_count"], wb["name"].casefold()))
    for index, wb in enumerate(result_groups):
        wb["expanded"] = index == 0 or waterbody_id is not None

    # Keep the flat representation for callers that already use report()['rows'].
    rows = [row for wb in result_groups for row in wb["rows"]]
    return {
        "date_from": date_from.isoformat(), "date_to": date_to.isoformat(),
        "region": region, "sort": sort,
        "total_unique_catches": sum(wb["record_count"] for wb in result_groups),
        "total_groups": len(rows),
        "total_waterbodies": len(result_groups),
        "waterbody_groups": result_groups,
        "rows": rows,
    }


# Alternative presentation of the very same weekly catches: waterbody -> bait
# combination -> fish species.  One catch is counted in exactly one combination.
def bait_report(
    *, date_from, date_to, waterbody_id=None, fish_id=None, region="ALL", sort="count",
    include_catches=True, selected_bait=None, waterbody_name=None,
):
    if isinstance(date_from, str):
        date_from = date.fromisoformat(date_from)
    if isinstance(date_to, str):
        date_to = date.fromisoformat(date_to)
    if date_from > date_to:
        raise ValueError("date_from must be <= date_to")
    region = region.upper()
    if region != "ALL" and region not in REGION_NAMES:
        raise ValueError("Unknown region")
    if sort not in ("count", "weight", "name"):
        raise ValueError("Unknown sort order")

    weekly = WeeklyCatchRegion.objects.filter(catch_id=OuterRef("pk"))
    if region != "ALL":
        weekly = weekly.filter(region=region)
    qs = Catch.objects.annotate(in_weekly=Exists(weekly)).filter(
        in_weekly=True, caught_date__range=(date_from, date_to)
    )
    if waterbody_id is not None:
        qs = qs.filter(waterbody_id=waterbody_id)
    elif waterbody_name is not None:
        qs = qs.filter(waterbody_id__isnull=True, waterbody_name=waterbody_name)
    if fish_id is not None:
        qs = qs.filter(fish_id=fish_id)

    groups = {}
    fields = (
        "waterbody_id", "waterbody_name", "fish_id", "fish_name",
        "weight_g", "bait", "bait1_id", "bait2_id",
        "fish__trophy_weight", "fish__super_trophy_weight",
    )
    if include_catches:
        fields += ("caught_date", "player")
    for catch in qs.values(*fields).iterator():
        bait_names, ids = _bait_combination(catch)
        if selected_bait is not None and bait_names != selected_bait:
            continue
        wb_key = ("id", catch["waterbody_id"]) if catch["waterbody_id"] is not None else ("name", catch["waterbody_name"])
        group_key = (wb_key, bait_names)
        row = groups.setdefault(group_key, {
            "waterbody_id": catch["waterbody_id"], "waterbody": catch["waterbody_name"],
            "bait": " и ".join(bait_names), "bait_ids": (None, None),
            "bait_names": bait_names,
            "max_weight_g": 0, "max_weight_trophy": -1,
            "total_weight_g": 0, "record_count": 0, "fishes": {},
        })
        row["record_count"] += 1
        row["total_weight_g"] += catch["weight_g"]
        tier = trophy_tier(catch)
        update_max_weight(row, catch, tier)
        if not any(row["bait_ids"]):
            row["bait_ids"] = ids
        fish_key = ("id", catch["fish_id"]) if catch["fish_id"] is not None else ("name", catch["fish_name"])
        fish = row["fishes"].setdefault(fish_key, {
            "fish_id": catch["fish_id"], "fish": catch["fish_name"], "count": 0,
            "key": f"{fish_key[0]}:{fish_key[1]}",
            "total_weight_g": 0, "max_weight_g": 0, "max_weight_trophy": -1,
            "catches": [],
        })
        fish["count"] += 1
        fish["total_weight_g"] += catch["weight_g"]
        update_max_weight(fish, catch, tier)
        if include_catches:
            fish["catches"].append(_catch_details(catch, tier))

    fish_ids = {fish["fish_id"] for g in groups.values() for fish in g["fishes"].values() if fish["fish_id"] is not None}
    bait_ids = {bid for g in groups.values() for bid in g["bait_ids"] if bid is not None}
    fish_images = dict(Fish.objects.filter(pk__in=fish_ids).exclude(image="").values_list("pk", "image"))
    bait_images = dict(Bait.objects.filter(pk__in=bait_ids).exclude(image="").values_list("pk", "image"))
    from django.core.files.storage import default_storage

    def image_url(path):
        return default_storage.url(path) if path else None

    waterbodies = {}
    for row in groups.values():
        row["weight_display"] = format_weight(row["max_weight_g"])
        row["average_weight_display"] = format_weight(round(row["total_weight_g"] / row["record_count"]))
        row["bait_images"] = [image_url(bait_images.get(bid)) for bid in row["bait_ids"] if bid and bait_images.get(bid)]
        row["fish_details"] = sorted((
            {
                **fish,
                "image_url": image_url(fish_images.get(fish["fish_id"])),
                "average_weight_display": format_weight(round(fish["total_weight_g"] / fish["count"])),
                "weight_display": format_weight(fish["max_weight_g"]),
                "catches": sorted(fish["catches"], key=lambda catch: (catch["weight_g"], catch["date"]), reverse=True),
            }
            for fish in row["fishes"].values()
        ), key=lambda item: (-item["count"], item["fish"].casefold()))
        del row["bait_ids"]
        del row["fishes"]
        wb_key = ("id", row["waterbody_id"]) if row["waterbody_id"] is not None else ("name", row["waterbody"])
        wb = waterbodies.setdefault(wb_key, {
            "id": row["waterbody_id"], "name": row["waterbody"],
            "record_count": 0, "bait_count": 0, "rows": [],
        })
        wb["record_count"] += row["record_count"]
        wb["bait_count"] += 1
        wb["rows"].append(row)

    def row_sort(item):
        if sort == "weight":
            return (-item["max_weight_g"], -item["record_count"], item["bait"].casefold())
        if sort == "name":
            return (item["bait"].casefold(), -item["record_count"])
        return (-item["record_count"], -item["max_weight_g"], item["bait"].casefold())

    result_groups = list(waterbodies.values())
    for wb in result_groups:
        wb["rows"].sort(key=row_sort)
    result_groups.sort(key=lambda wb: (-wb["record_count"], wb["name"].casefold()))
    for index, wb in enumerate(result_groups):
        wb["expanded"] = index == 0 or waterbody_id is not None
    rows = [row for wb in result_groups for row in wb["rows"]]
    return {
        "date_from": date_from.isoformat(), "date_to": date_to.isoformat(),
        "region": region, "sort": sort,
        "total_unique_catches": sum(wb["record_count"] for wb in result_groups),
        "total_groups": len(rows), "total_waterbodies": len(result_groups),
        "waterbody_groups": result_groups, "rows": rows,
    }
