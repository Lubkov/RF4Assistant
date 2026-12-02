from bs4 import BeautifulSoup
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from fish.models import Fish
from waterbodies.models import Waterbody

from .models import CafeOrder


class CafePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.komarinoe = Waterbody.objects.get(slug="komarinoe")
        cls.losinoe = Waterbody.objects.get(slug="losinoe")
        CafeOrder.objects.filter(waterbody__in=(cls.komarinoe, cls.losinoe)).delete()
        cls.fish = Fish.objects.create(
            name="Тестовая рыба кафе", trophy_weight=3000, super_trophy_weight=3999,
            image="fish/icons/test-cafe.webp",
        )
        for position, (weight, quantity) in enumerate(
            [(500, 2), (1749, 2), (3000, 1), (3999, 1), (4500, 1), (5000, 1)], start=1
        ):
            CafeOrder.objects.create(
                waterbody=cls.komarinoe, fish=cls.fish, position=position,
                weight_g=weight, quantity=quantity,
            )
        CafeOrder.objects.create(
            waterbody=cls.losinoe, fish=cls.fish, position=1, weight_g=750, quantity=3,
        )

    def test_default_waterbody_chips_and_trophy_icons(self):
        url = reverse("core:cafe")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        page = BeautifulSoup(response.content, "html.parser")
        self.assertIsNotNone(page.select_one(f'nav a[href="{url}"][aria-current="page"] svg'))
        self.assertEqual(page.select_one("option[selected]").get_text(), "оз. Комариное")
        self.assertTrue(page.select_one("tbody th img")["src"].endswith("test-cafe.webp"))
        chips = page.select("tbody .records-bait-item")
        self.assertEqual(
            [chip.get_text(" | ", strip=True) for chip in chips],
            ["500 г | x2", "1.749 кг | x2", "3 кг | x1", "3.999 кг | x1", "4.5 кг | x1", "5 кг | x1"],
        )
        self.assertEqual(
            [icon["alt"] for icon in page.select("tbody .records-trophy-icon")],
            ["Трофей", "Редкий трофей", "Редкий трофей", "Редкий трофей"],
        )

    def test_filter_and_unknown_waterbody_fallback(self):
        url = reverse("core:cafe")
        response = self.client.get(url, {"waterbody": self.losinoe.slug})
        self.assertEqual(response.context["selected_waterbody"], self.losinoe)
        self.assertContains(response, "750 г")
        self.assertNotContains(response, "500 г")
        response = self.client.get(url, {"waterbody": "unknown"})
        self.assertEqual(response.context["selected_waterbody"], self.komarinoe)

    def test_fish_filter_lists_only_species_with_orders_in_selected_waterbody(self):
        other = Fish.objects.create(name="Другая рыба кафе", trophy_weight=3000)
        CafeOrder.objects.create(
            waterbody=self.komarinoe, fish=other, position=1, weight_g=250, quantity=1,
        )
        url = reverse("core:cafe")
        response = self.client.get(url, {"fish_id": other.pk})
        page = BeautifulSoup(response.content, "html.parser")
        self.assertEqual(page.select_one("#cafe-fish option[selected]")["value"], str(other.pk))
        self.assertCountEqual(
            [option["value"] for option in page.select("#cafe-fish option")],
            ["", str(self.fish.pk), str(other.pk)],
        )
        self.assertEqual([row["fish"] for row in response.context["rows"]], [other])

        response = self.client.get(url, {"waterbody": self.losinoe.slug, "fish_id": other.pk})
        self.assertEqual(response.context["fishes"], [self.fish])
        self.assertIsNone(response.context["selected_fish"])
        self.assertEqual([row["fish"] for row in response.context["rows"]], [self.fish])

    def test_empty_message_distinguishes_medvezhye_from_waterbody_without_orders(self):
        url = reverse("core:cafe")
        response = self.client.get(url, {"waterbody": "medvezhye"})
        self.assertContains(response, "На оз. Медвежье нет кафе.")
        waterbody = Waterbody.objects.create(name="Тестовый водоём", slug="empty-cafe", level=1)
        response = self.client.get(url, {"waterbody": waterbody.slug})
        self.assertContains(response, "Для этого водоёма пока нет заказов кафе.")

    def test_database_rejects_seventh_order_for_same_fish_and_waterbody(self):
        for position in (1, 7):
            with self.subTest(position=position), self.assertRaises(IntegrityError), transaction.atomic():
                CafeOrder.objects.create(
                    waterbody=self.komarinoe, fish=self.fish, position=position,
                    weight_g=1000, quantity=1,
                )


class HomePageTests(TestCase):
    def test_home_renders_and_has_bootstrap(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'RF4 Assistant')
        self.assertContains(response, 'bootstrap@5.3.3')
        self.assertContains(response, 'data-bs-theme="dark"')

    def test_home_shows_only_active_waterbodies_in_level_order(self):
        low = Waterbody.objects.create(name='Нижний уровень', slug='low', level=1)
        high = Waterbody.objects.create(name='Верхний уровень', slug='high', level=20)
        Waterbody.objects.create(name='Скрытый водоём', slug='hidden', level=1, is_active=False)
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, low.name)
        self.assertContains(response, high.name)
        self.assertNotContains(response, 'Скрытый водоём')
        self.assertLess(response.content.index(low.name.encode()), response.content.index(high.name.encode()))
        self.assertContains(response, f'#waterbody-{low.pk}')
        self.assertContains(response, 'waterbody-placeholder.svg')

    def test_uploaded_image_is_used_for_card(self):
        Waterbody.objects.create(name='С картинкой', slug='with-image', level=1, image='waterbodies/test.webp')
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, '/media/waterbodies/test.webp')


class ShopPricesTests(TestCase):
    def test_shop_prices_page_and_navigation(self):
        from bs4 import BeautifulSoup

        url = reverse("core:shop_prices")
        home = BeautifulSoup(self.client.get(reverse("core:home")).content, "html.parser")
        link = home.select_one(f'nav a[href="{url}"]')
        self.assertEqual(link.get_text(strip=True), "Цены в магазинах")
        self.assertIsNotNone(link.find("svg"))

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        page = BeautifulSoup(response.content, "html.parser")
        self.assertIsNotNone(page.select_one(f'nav a[href="{url}"][aria-current="page"]'))
        main_table, branded_table = page.select("main table")
        headings = [cell.get_text(strip=True) for cell in main_table.select("thead th")]
        self.assertEqual(len(headings), 6)
        self.assertNotIn("Фирменный магазин", headings)
        self.assertNotIn("Фирменная мастерская", headings)
        rows = main_table.select("tbody tr")
        self.assertEqual(len(rows), 18)
        self.assertCountEqual(
            [row.th.get_text(strip=True) for row in rows],
            [label.get_text(strip=True) for label in page.select(".map-dropdown a span")],
        )
        self.assertTrue(all(len(row.select("td")) == 5 for row in rows))
        for row in rows:
            for cell in row.select("td"):
                self.assertRegex(cell.get_text(strip=True), r"^(?:\d+%|—)$")
        self.assertEqual(rows[0].get_text(" ", strip=True), "оз. Комариное 100% 100% 100% 100% 90%")
        self.assertEqual(rows[-1].get_text(" ", strip=True), "Норвежское море 120% 100% 150% 116% 200%")
        self.assertEqual(
            [row.get_text(" ", strip=True) for row in branded_table.select("tbody tr")],
            [
                "Фирменный магазин Zeiman оз. Янтарное 100% 81%",
                "Фирменный магазин Beluga Ладожское оз. 100% 81%",
            ],
        )


class MapDropdownTests(TestCase):
    def test_waterbody_menu_shows_access_levels(self):
        Waterbody.objects.create(name='Тестовое озеро', slug='test-lake', level=7)
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, '<small class="map-dropdown-level text-body-secondary">7 ур.</small>', html=False)
        self.assertContains(response, 'Тестовое озеро')

    def test_map_menu_uses_column_first_grid(self):
        from django.conf import settings
        css = (settings.BASE_DIR / 'static/css/site.css').read_text(encoding='utf-8')
        self.assertIn('grid-template-rows: repeat(9, auto)', css)
        self.assertIn('grid-auto-flow: column', css)
