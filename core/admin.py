import os

from django.contrib import admin

from .models import CafeOrder, SMTPSettings


@admin.register(SMTPSettings)
class SMTPSettingsAdmin(admin.ModelAdmin):
    fields = ("host", "port", "encryption", "username", "sender", "public_url", "password_help")
    readonly_fields = ("password_help",)

    @admin.display(description="Пароль SMTP")
    def password_help(self, obj):
        if os.environ.get("SMTP_PASSWORD"):
            return "Переменная SMTP_PASSWORD доступна процессу Django."
        return "Переменная SMTP_PASSWORD недоступна процессу Django. Задайте её перед запуском сервера."

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser and not SMTPSettings.objects.exists()

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CafeOrder)
class CafeOrderAdmin(admin.ModelAdmin):
    list_display = ("waterbody", "fish", "position", "weight_g", "quantity")
    list_filter = ("waterbody",)
    list_select_related = ("waterbody", "fish")
    search_fields = ("fish__name",)
    autocomplete_fields = ("fish",)
