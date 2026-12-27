from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from wardrobe.models import Category, Color, Subcategory, Tag, TagGroup
from wardrobe.reference_data import CATEGORIES, COLORS, TAG_GROUPS


class Command(BaseCommand):
    help = "Заполнить справочники гардероба без удаления существующих записей."

    def add_arguments(self, parser):
        parser.add_argument(
            "--check",
            action="store_true",
            help="Проверить наличие всех записей без изменения базы данных.",
        )

    def handle(self, *args, **options):
        if options["check"]:
            self.check_data()
            return

        created_count = 0

        with transaction.atomic():
            for name, subcategories in CATEGORIES.items():
                category, created = Category.objects.get_or_create(name=name)
                created_count += int(created)

                for subcategory in subcategories:
                    _, created = Subcategory.objects.get_or_create(
                        category=category, name=subcategory
                    )
                    created_count += int(created)

            for color in COLORS:
                _, created = Color.objects.get_or_create(name=color)
                created_count += int(created)

            for name, tags in TAG_GROUPS.items():
                group, created = TagGroup.objects.get_or_create(name=name)
                created_count += int(created)

                for tag in tags:
                    _, created = Tag.objects.get_or_create(group=group, name=tag)
                    created_count += int(created)

        self.stdout.write(self.style.SUCCESS(f"Добавлено записей: {created_count}"))

    def check_data(self):
        # Для подкатегорий и тегов проверяем также их связь с родителем.
        checks = [
            ("Категории", set(CATEGORIES), Category.objects.values_list("name", flat=True)),
            (
                "Подкатегории",
                {(c, s) for c, names in CATEGORIES.items() for s in names},
                Subcategory.objects.values_list("category__name", "name"),
            ),
            ("Цвета", set(COLORS), Color.objects.values_list("name", flat=True)),
            ("Группы тегов", set(TAG_GROUPS), TagGroup.objects.values_list("name", flat=True)),
            (
                "Теги",
                {(g, t) for g, names in TAG_GROUPS.items() for t in names},
                Tag.objects.values_list("group__name", "name"),
            ),
        ]
        missing_count = 0
        for label, expected, rows in checks:
            actual = set(rows)
            missing = expected - actual
            extra = actual - expected
            missing_count += len(missing)
            self.stdout.write(
                f"{label}: {len(expected) - len(missing)}/{len(expected)}"
                f" | дополнительных: {len(extra)}"
            )
            for entry in sorted(missing):
                self.stdout.write(f"  Отсутствует: {entry}")
            for entry in sorted(extra):
                self.stdout.write(f"  Вне списка: {entry}")

        if missing_count:
            raise CommandError(f"Недостающих записей: {missing_count}")
        self.stdout.write(self.style.SUCCESS("Все записи из справочников найдены."))
