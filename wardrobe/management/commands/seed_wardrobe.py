from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from wardrobe.models import Category, Color, Subcategory, SubcategoryTag, Tag, TagGroup
from wardrobe.reference_data import CATEGORIES, COLORS, TAG_GROUPS
from wardrobe.tag_rules import expected_links


class Command(BaseCommand):
    help = "Заполнить справочники и добавить недостающие связи подкатегорий с тегами."

    def add_arguments(self, parser):
        parser.add_argument(
            "--check",
            action="store_true",
            help="Проверить наличие всех записей без изменения базы данных.",
        )

    def handle(self, *args, **options):
        try:
            links = expected_links()
        except (ValueError, KeyError) as error:
            raise CommandError(f"Ошибка в правилах тегов: {error}") from error

        if options["check"]:
            self.check_data(links)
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

            added = self.add_links(links)

        self.stdout.write(self.style.SUCCESS(f"Добавлено записей в справочники: {created_count}"))
        self.stdout.write(self.style.SUCCESS(f"Добавлено связей: {added}"))

    def add_links(self, links):
        # Идентификаторы на разных компьютерах могут различаться.
        subcategory_ids = {
            (category, name): pk
            for category, name, pk in Subcategory.objects.values_list(
                "category__name", "name", "id"
            )
        }
        tag_ids = {
            (group, name): pk
            for group, name, pk in Tag.objects.values_list("group__name", "name", "id")
        }

        required = {
            (subcategory_ids[category, subcategory], tag_ids[group, tag])
            for category, subcategory, group, tag in links
        }
        existing = set(SubcategoryTag.objects.values_list("subcategory_id", "tag_id"))
        missing = required - existing

        rows = [
            SubcategoryTag(subcategory_id=subcategory_id, tag_id=tag_id)
            for subcategory_id, tag_id in sorted(missing)
        ]
        SubcategoryTag.objects.bulk_create(rows, batch_size=500)
        return len(rows)

    def check_data(self, links):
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
        actual_links = set(
            SubcategoryTag.objects.values_list(
                "subcategory__category__name", "subcategory__name", "tag__group__name", "tag__name"
            )
        )
        missing_links = links - actual_links
        extra_links = actual_links - links
        self.stdout.write(
            f"Связи: {len(links) - len(missing_links)}/{len(links)}"
            f" | недостающих: {len(missing_links)} | лишних: {len(extra_links)}"
        )
        for label, differences in (("Отсутствует", missing_links), ("Вне правил", extra_links)):
            for entry in sorted(differences)[:5]:
                self.stdout.write(f"  {label}: {' / '.join(entry)}")
        if missing_links or extra_links:
            raise CommandError("Связи в базе данных отличаются от правил.")
        self.stdout.write(self.style.SUCCESS("Все записи и связи из справочников найдены."))
