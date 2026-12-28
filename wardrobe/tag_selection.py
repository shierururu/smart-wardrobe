"""Правила выбора тегов из разделов 6.3.1 и 6.3.2."""

from collections import defaultdict

from django.core.exceptions import ValidationError


SINGLE_CHOICE = {
    "Крой", "Длина изделия", "Длина рукава", "Посадка",
    "Степень утепления", "Подошва и каблук",
}

ADDITIONAL_GROUPS = {"Степень утепления", "Защитные свойства"}
WEATHER_CATEGORIES = {"Верхняя одежда", "Обувь"}

INCOMPATIBLE_STYLES = (
    ("Однобортный", "Двубортный"),
    ("Карандаш", "Трапеция"),
    ("Карандаш", "Клеш"),
)


def is_additional(category_name, group_name):
    """Дополнительную группу можно раскрыть по желанию."""
    return group_name in ADDITIONAL_GROUPS and category_name not in WEATHER_CATEGORIES


def validate_combination(tags):
    """Проверить сочетание тегов после проверки доступности для подкатегории."""
    selected = defaultdict(set)
    for tag in tags:
        selected[tag.group.name].add(tag.name)

    errors = []
    for group, names in selected.items():
        if group in SINGLE_CHOICE and len(names) > 1:
            errors.append(f"В группе «{group}» можно выбрать только один тег.")

    patterns = selected["Рисунок"]
    if "Без рисунка" in patterns and len(patterns) > 1:
        errors.append("Снимите отметку «Без рисунка» или уберите остальные рисунки.")

    for first, second in INCOMPATIBLE_STYLES:
        if {first, second} <= selected["Фасон"]:
            errors.append(f"Фасоны «{first}» и «{second}» нельзя выбрать одновременно.")

    if errors:
        raise ValidationError(errors)
