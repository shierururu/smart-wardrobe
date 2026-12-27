from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    pass

class Category(models.Model):
    name = models.TextField(
        verbose_name="Название",
        unique=True,
    )

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name

class Color(models.Model):
    name = models.TextField(
        verbose_name="Название",
        unique=True,
    )

    class Meta:
        verbose_name = "Цвет"
        verbose_name_plural = "Цвета"

    def __str__(self):
        return self.name

class TagGroup(models.Model):
    name = models.TextField(
        verbose_name="Название",
        unique=True,
    )

    class Meta:
        verbose_name = "Группа тегов"
        verbose_name_plural = "Группы тегов"

    def __str__(self):
        return self.name

class Tag(models.Model):
    group = models.ForeignKey(
        TagGroup,
        on_delete=models.PROTECT,
        related_name="tags",
        verbose_name="Группа тегов",
    )

    name = models.TextField(
        verbose_name="Название",
    )

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"

        constraints = [
            models.UniqueConstraint(
                fields=["group", "name"],
                name="unique_tag_name_per_group",
            ),
        ]

    def __str__(self):
        return self.name

class Subcategory(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="subcategories",
        verbose_name="Категория",
    )

    name = models.TextField(
        verbose_name="Название",
    )

    available_tags = models.ManyToManyField(
        Tag,
        through="SubcategoryTag",
        related_name="subcategories",
        verbose_name="Допустимые теги",
        blank=True,
    )

    class Meta:
        verbose_name = "Подкатегория"
        verbose_name_plural = "Подкатегории"

        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_subcategory_name_per_category",
            ),
        ]

    def __str__(self):
        return self.name

class Item(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Владелец",
    )

    color = models.ForeignKey(
        Color,
        on_delete=models.PROTECT,
        related_name="items",
        verbose_name="Основной цвет",
    )

    subcategory = models.ForeignKey(
        Subcategory,
        on_delete=models.PROTECT,
        related_name="items",
        verbose_name="Подкатегория",
    )

    name = models.TextField(
        verbose_name="Название",
    )

    photo = models.ImageField(
        upload_to="wardrobe/",
        max_length=255,
        verbose_name="Фотография",
    )

    description = models.TextField(
        verbose_name="Описание",
        blank=True,
    )

    tags = models.ManyToManyField(
        Tag,
        through="ItemTag",
        related_name="items",
        verbose_name="Теги",
        blank=True,
    )

    class Meta:
        verbose_name = "Вещь"
        verbose_name_plural = "Вещи"

    def __str__(self):
        return self.name

class SubcategoryTag(models.Model):
    pk = models.CompositePrimaryKey(
        "subcategory_id",
        "tag_id",
    )

    subcategory = models.ForeignKey(
        Subcategory,
        on_delete=models.CASCADE,
        related_name="subcategory_tags",
        verbose_name="Подкатегория",
    )

    tag = models.ForeignKey(
        Tag,
        on_delete=models.CASCADE,
        related_name="subcategory_tags",
        verbose_name="Тег",
    )

    class Meta:
        verbose_name = "Допустимый тег подкатегории"
        verbose_name_plural = "Допустимые теги подкатегорий"

    def __str__(self):
        return f"{self.subcategory} - {self.tag}"

class ItemTag(models.Model):
    pk = models.CompositePrimaryKey(
        "item_id",
        "tag_id",
    )

    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name="item_tags",
        verbose_name="Вещь",
    )

    tag = models.ForeignKey(
        Tag,
        on_delete=models.PROTECT,
        related_name="item_tags",
        verbose_name="Тег",
    )

    class Meta:
        verbose_name = "Тег вещи"
        verbose_name_plural = "Теги вещей"

    def __str__(self):
        return f"{self.item} - {self.tag}"