from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    User,
    Category,
    Subcategory,
    Color,
    TagGroup,
    Tag,
    Item,
)

admin.site.site_header = "Умный гардероб"
admin.site.site_title = "Умный гардероб"
admin.site.index_title = "Управление приложением"

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "id",
        "username",
        "email",
        "is_staff",
        "is_active",
    )

    search_fields = (
        "username",
        "email",
    )

    ordering = ("id",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )

    search_fields = ("name",)

    ordering = ("id",)

@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
    )

    list_filter = ("category",)

    search_fields = (
        "name",
        "category__name",
    )

    ordering = ("category__id", "id")

    list_select_related = ("category",)

    readonly_fields = ("display_available_tags",)

    @admin.display(description="Допустимые теги")
    def display_available_tags(self, obj):
        if not obj or not obj.pk:
            return "—"

        tags = obj.available_tags.select_related(
            "group"
        ).order_by("group__name", "name")

        return ", ".join(
            f"{tag.group.name} — {tag.name}"
            for tag in tags
        ) or "—"

@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )

    search_fields = ("name",)

    ordering = ("id",)


@admin.register(TagGroup)
class TagGroupAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )

    search_fields = ("name",)

    ordering = ("id",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "group",
    )

    list_filter = ("group",)

    search_fields = (
        "name",
        "group__name",
    )

    ordering = ("group__id", "id")

    list_select_related = ("group",)

    list_per_page = 30


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "owner",
        "display_category",
        "subcategory",
        "color",
    )

    list_filter = (
        "subcategory__category",
        "subcategory",
        "color",
    )

    search_fields = (
        "name",
        "description",
        "owner__username",
        "subcategory__name",
    )

    ordering = ("-id",)

    list_select_related = (
        "owner",
        "color",
        "subcategory__category",
    )

    readonly_fields = ("display_tags",)

    @admin.display(
        description="Категория",
        ordering="subcategory__category__name",
    )
    def display_category(self, obj):
        return obj.subcategory.category.name

    @admin.display(description="Присвоенные теги")
    def display_tags(self, obj):
        if not obj or not obj.pk:
            return "—"

        tags = obj.tags.select_related(
            "group"
        ).order_by("group__name", "name")

        return ", ".join(
            f"{tag.group.name} — {tag.name}"
            for tag in tags
        ) or "—"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


