from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.forms.models import BaseInlineFormSet, ModelChoiceIterator
from django.utils.html import format_html

from fish.models import Fish

from .models import Quest, QuestFish, QuestGroup, QuestSet, QuestStage, QuestTag

ROD_LABEL = "Удилище"
ROD_POWER_LABEL = "Мощность удилища"
FISH_SIZE_LABEL = "Размер рыбы"
FISH_SIZES = ("Трофей", "Редкий трофей")
FISH_RARITIES = ("Редкий вид", "Редчайший вид")
ROD_POWERS = ("Среднелёгкое", "Лёгкое", "Ультралёгкое")
ROD_TYPES = (
    "Маховое", "Болонское", "Матчевое", "Спиннинговое",
    "Кастинговое", "Пикерное", "Фидерное", "Карповое",
)


class RodSelectWidget(FilteredSelectMultiple):
    def render(self, name, value, attrs=None, renderer=None):
        select = super().render(name, value, attrs=attrs, renderer=renderer)
        return format_html('<div class="quest-rod-select">{}</div>', select)


class QuestAdminForm(forms.ModelForm):
    baits = forms.MultipleChoiceField(
        label="Наживка",
        choices=[(value, value) for value in Quest.BAIT_OPTIONS],
        required=False,
        widget=RodSelectWidget("наживки", is_stacked=False),
    )
    lures = forms.MultipleChoiceField(
        label="Приманка",
        choices=[(value, value) for value in Quest.LURE_OPTIONS],
        required=False,
        widget=RodSelectWidget("приманки", is_stacked=False),
    )
    rods = forms.MultipleChoiceField(
        label=ROD_LABEL,
        choices=[(rod, rod) for rod in ROD_TYPES],
        required=False,
        widget=RodSelectWidget("удилища", is_stacked=False),
        help_text="При пустом выборе тег «Удилище» удаляется.",
    )
    rod_power = forms.MultipleChoiceField(
        label=ROD_POWER_LABEL,
        choices=[(power, power) for power in ROD_POWERS],
        required=False,
        widget=RodSelectWidget("варианты мощности", is_stacked=False),
    )
    fish_sizes = forms.MultipleChoiceField(
        label=FISH_SIZE_LABEL,
        choices=[(size, size) for size in FISH_SIZES],
        required=False,
        widget=RodSelectWidget("размеры рыбы", is_stacked=False),
    )
    fish_rarities = forms.MultipleChoiceField(
        label="Редкость вида",
        choices=[(rarity, rarity) for rarity in FISH_RARITIES],
        required=False,
        widget=RodSelectWidget("категории редкости", is_stacked=False),
    )

    class Meta:
        model = Quest
        fields = "__all__"
        labels = {"bait_variety_count": "Количество наживок"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, options in (("baits", Quest.BAIT_OPTIONS), ("lures", Quest.LURE_OPTIONS)):
            values = dict.fromkeys((*options, *getattr(self.instance, name)))
            self.fields[name].choices = [(value, value) for value in values]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("bait_variety_count") and "Разная" not in (cleaned.get("baits") or []):
            self.add_error("bait_variety_count", "Выберите «Разная» в поле «Наживка».")
        return cleaned

    def clean_rods(self):
        selected = self.cleaned_data["rods"]
        return [rod for rod in ROD_TYPES if rod in selected]

    def clean_rod_power(self):
        selected = self.cleaned_data["rod_power"]
        return [power for power in ROD_POWERS if power in selected]

    def clean_fish_sizes(self):
        selected = self.cleaned_data["fish_sizes"]
        return [size for size in FISH_SIZES if size in selected]

    def clean_fish_rarities(self):
        selected = self.cleaned_data["fish_rarities"]
        return [rarity for rarity in FISH_RARITIES if rarity in selected]


class QuestTagInlineForm(forms.ModelForm):
    def clean(self):
        cleaned = super().clean()
        label = cleaned.get("label")
        is_carp_family = label == "Вид рыбы" and cleaned.get("value") == "Карповые"
        if not is_carp_family and label in {
            ROD_LABEL, ROD_POWER_LABEL, "Вид рыбы", "Любой вид", "Разные виды", "Наживка", "Приманка",
        }:
            self.add_error("label", f"Используйте отдельное поле «{label}» выше.")
        if not is_carp_family and cleaned.get("icon") == QuestTag.Icon.FISH_CATALOG:
            self.add_error("icon", "Добавьте конкретную рыбу в блок «Вид рыбы».")
        return cleaned


@admin.register(QuestSet)
class QuestSetAdmin(admin.ModelAdmin):
    list_display = ("title", "archived")
    list_filter = ("archived",)
    search_fields = ("title",)
    prepopulated_fields = {"slug": ("title",)}


@admin.register(QuestGroup)
class QuestGroupAdmin(admin.ModelAdmin):
    list_display = ("title", "quest_set", "position")
    list_filter = ("quest_set",)
    autocomplete_fields = ("quest_set",)
    search_fields = ("title", "quest_set__title")


@admin.register(QuestStage)
class QuestStageAdmin(admin.ModelAdmin):
    list_display = ("number", "group")
    list_filter = ("group__quest_set", "group")
    autocomplete_fields = ("group",)
    search_fields = ("group__title", "group__quest_set__title", "=number")


class QuestTagInline(admin.StackedInline):
    model = QuestTag
    form = QuestTagInlineForm
    extra = 0
    fields = (
        ("group_index", "order", "separator"),
        ("label", "value"),
        ("icon", "icon_position"),
        "icon_reference",
    )


class FishChoiceIterator(ModelChoiceIterator):
    def __iter__(self):
        yield ("any", "Любой вид")
        yield ("distinct", "Разные виды")
        yield from super().__iter__()

    def __len__(self):
        return super().__len__() + 2


class FishChoiceField(forms.ModelChoiceField):
    iterator = FishChoiceIterator

    def clean(self, value):
        return None if value in ("any", "distinct") else super().clean(value)

    def has_changed(self, initial, data):
        if initial in ("any", "distinct") or data in ("any", "distinct"):
            return initial != data
        return super().has_changed(initial, data)


class QuestFishInlineForm(forms.ModelForm):
    fish = FishChoiceField(label="Вид рыбы", queryset=Fish.objects.all())

    class Meta:
        model = QuestFish
        fields = ("fish", "weight_limit", "weight_g", "quantity")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.fish_id is None:
            self.initial["fish"] = "distinct" if self.instance.distinct_species else "any"

    def clean(self):
        cleaned = super().clean()
        self.instance.distinct_species = self["fish"].data == "distinct"
        return cleaned


class QuestFishInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        used_modes = set()
        for form in self.forms:
            if form.cleaned_data.get("DELETE") or "fish" not in form.cleaned_data:
                continue
            mode = form["fish"].data
            if mode in ("any", "distinct"):
                if mode in used_modes:
                    form.add_error("fish", "Этот вариант можно добавить только один раз.")
                used_modes.add(mode)


class QuestFishInline(admin.TabularInline):
    model = QuestFish
    form = QuestFishInlineForm
    formset = QuestFishInlineFormSet
    extra = 0


class QuestSetFilter(admin.SimpleListFilter):
    title = "Наборы заданий"
    parameter_name = "quest_set"
    template = "quests/admin/dropdown_filter.html"

    def lookups(self, request, model_admin):
        return QuestSet.objects.values_list("pk", "title")

    def queryset(self, request, queryset):
        if self.value() is not None:
            if not self.value().isdecimal():
                return queryset.none()
            return queryset.filter(stage__group__quest_set_id=self.value())
        return queryset

    def choices(self, changelist):
        for value, label in [(None, "Все наборы"), *self.lookup_choices]:
            yield {
                "selected": self.value() == (str(value) if value is not None else None),
                "query_string": changelist.get_query_string(
                    {self.parameter_name: value}, remove=["quest_group"],
                ),
                "display": label,
            }


class QuestGroupFilter(admin.SimpleListFilter):
    title = "Подгруппа"
    parameter_name = "quest_group"
    template = "quests/admin/dropdown_filter.html"

    def lookups(self, request, model_admin):
        groups = QuestGroup.objects.select_related("quest_set")
        set_id = request.GET.get(QuestSetFilter.parameter_name)
        if set_id is not None:
            if not set_id.isdecimal():
                return ()
            return groups.filter(quest_set_id=set_id).values_list("pk", "title")
        return [(group.pk, str(group)) for group in groups]

    def queryset(self, request, queryset):
        if self.value() is not None:
            if not self.value().isdecimal():
                return queryset.none()
            return queryset.filter(stage__group_id=self.value())
        return queryset


@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    form = QuestAdminForm
    change_form_template = "quests/admin/change_quest.html"
    fieldsets = (
        (None, {"fields": ("stage", "number", "description", "amount", "waterbodies")}),
        ("Вид рыбы", {"fields": ("fish_join",)}),
        (None, {"fields": ("fish_sizes", "fish_rarities", "fish_size_or_rarity")}),
        (None, {"fields": ("rods", "rod_power", "baits", "bait_variety_count", "lures")}),
    )
    list_display = ("task_description", "task_set", "task_group", "task_stage", "task_number")
    list_display_links = ("task_description",)
    list_select_related = ("stage__group__quest_set",)
    list_filter = (QuestSetFilter, QuestGroupFilter)
    autocomplete_fields = ("stage",)
    filter_horizontal = ("waterbodies",)
    search_fields = ("description",)
    inlines = (QuestFishInline, QuestTagInline)

    class Media:
        css = {"all": ("css/quest-admin-selectors.css",)}

    @admin.display(description="Задание", ordering="description")
    def task_description(self, obj):
        return obj.description

    @admin.display(description="Набор", ordering="stage__group__quest_set__title")
    def task_set(self, obj):
        return obj.stage.group.quest_set.title

    @admin.display(description="Подгруппа", ordering="stage__group__title")
    def task_group(self, obj):
        return obj.stage.group.title

    @admin.display(description="Этап", ordering="stage__number")
    def task_stage(self, obj):
        return obj.stage.number

    @admin.display(description="№ в этапе", ordering="number")
    def task_number(self, obj):
        return obj.number
