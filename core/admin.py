from django.contrib import admin

from .models import CafeOrder


@admin.register(CafeOrder)
class CafeOrderAdmin(admin.ModelAdmin):
    list_display = ("waterbody", "fish", "position", "weight_g", "quantity")
    list_filter = ("waterbody",)
    list_select_related = ("waterbody", "fish")
    search_fields = ("fish__name",)
    autocomplete_fields = ("fish",)
