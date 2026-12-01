from itertools import groupby

from django.shortcuts import render

from records.analytics import format_weight, trophy_tier
from waterbodies.models import Waterbody

from .models import CafeOrder


# Column order matches the headings in core/shop_prices.html.
SHOP_PRICES = (
    ("оз. Комариное", (100, 100, 100, 100, 90)),
    ("оз. Лосиное", (100, 100, 100, 100, 90)),
    ("р. Вьюнок", (100, 100, 85, 100, 90)),
    ("оз. Старый Острог", (110, 105, 90, 100, 80)),
    ("р. Белая", (110, 110, 100, 100, 100)),
    ("оз. Куори", (110, 115, 135, 150, 130)),
    ("оз. Медвежье", (115, None, None, None, 130)),
    ("р. Волхов", (115, 100, 100, 100, 100)),
    ("р. Северский Донец", (116, 100, 100, 100, 100)),
    ("р. Сура", (117, 100, 110, 100, 100)),
    ("Ладожское оз.", (120, 110, 125, 110, 125)),
    ("оз. Янтарное", (120, 103, 110, 105, 120)),
    ("Ладожский архипелаг", (120, 113, 137, None, 150)),
    ("оз. Медное", (120, 104, None, None, None)),
    ("р. Ахтуба", (120, 100, 100, 100, 130)),
    ("р. Нижняя Тунгуска", (120, 100, 110, 100, 130)),
    ("р. Яма", (120, 100, 100, 100, 130)),
    ("Норвежское море", (120, 100, 150, 116, 200)),
)


def home(request):
    waterbodies = Waterbody.objects.filter(is_active=True).order_by("sort_order", "name", "id")
    return render(request, "core/home.html", {"waterbodies": waterbodies})


def shop_prices(request):
    return render(request, "core/shop_prices.html", {"shop_prices": SHOP_PRICES})


def cafe(request):
    waterbodies = list(Waterbody.objects.filter(is_active=True).order_by("sort_order", "name", "id"))
    by_slug = {waterbody.slug: waterbody for waterbody in waterbodies}
    default_waterbody = by_slug.get("komarinoe") or next(iter(waterbodies), None)
    selected_waterbody = by_slug.get(request.GET.get("waterbody"), default_waterbody)
    fish_id = request.GET.get("fish_id")
    selected_fish = None
    fishes = []
    rows = []
    if selected_waterbody:
        orders = CafeOrder.objects.filter(waterbody=selected_waterbody, fish__is_active=True)
        orders = orders.select_related("fish")
        for fish, fish_orders in groupby(orders, key=lambda order: order.fish):
            fishes.append(fish)
            if fish_id == str(fish.pk):
                selected_fish = fish
            entries = []
            for order in fish_orders:
                tier = trophy_tier({
                    "weight_g": order.weight_g,
                    "fish__trophy_weight": fish.trophy_weight,
                    "fish__super_trophy_weight": fish.super_trophy_weight,
                })
                entries.append({
                    "weight": format_weight(order.weight_g, trim_zeros=True),
                    "quantity": order.quantity,
                    "trophy": tier,
                })
            rows.append({"fish": fish, "entries": entries})
    if selected_fish:
        rows = [row for row in rows if row["fish"] == selected_fish]
    return render(request, "core/cafe.html", {
        "waterbodies": waterbodies,
        "selected_waterbody": selected_waterbody,
        "fishes": fishes,
        "selected_fish": selected_fish,
        "rows": rows,
    })
