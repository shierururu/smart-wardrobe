from django import forms

from .models import Item, Subcategory, Tag
from .tag_selection import SINGLE_CHOICE, is_additional, validate_combination


class GroupedTagWidget(forms.SelectMultiple):
    """Показать одно поле tags в виде нескольких групп переключателей и флажков."""

    template_name = "wardrobe/widgets/tag_groups.html"
    category_name = None

    def get_context(self, name, value, attrs):
        context = forms.Widget.get_context(self, name, value, attrs)
        selected = set(context["widget"]["value"] or [])
        groups = {}
        for tag in self.choices.queryset:
            group = tag.group
            if group.pk not in groups:
                groups[group.pk] = {
                    "name": group.name,
                    "single": group.name in SINGLE_CHOICE,
                    "field_name": f"{name}__{group.pk}",
                    "additional": is_additional(self.category_name, group.name),
                    "selected": False,
                    "options": [],
                }

            row = groups[group.pk]
            checked = str(tag.pk) in selected
            row["selected"] = row["selected"] or checked
            row["options"].append({"tag": tag, "checked": checked})

        context["groups"] = sorted(groups.values(), key=lambda row: row["additional"])
        return context

    def value_from_datadict(self, data, files, name):
        values = []
        for key in data:
            if key == name or key.startswith(f"{name}__"):
                if hasattr(data, "getlist"):
                    items = data.getlist(key)
                else:
                    items = data[key]
                    if not isinstance(items, (list, tuple)):
                        items = [items]
                values.extend(v for v in items if v not in ("", None))
        return values


class ItemForm(forms.ModelForm):
    tags = forms.ModelMultipleChoiceField(
        label="Теги",
        queryset=Tag.objects.none(),
        required=False,
        widget=GroupedTagWidget,
        error_messages={
            "invalid_choice": "Один из тегов недоступен для этой подкатегории.",
            "invalid_pk_value": "Некорректный идентификатор тега.",
        },
    )

    class Meta:
        model = Item
        fields = ("name", "photo", "description", "subcategory", "color", "tags")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound:
            raw_id = self.data.get(self.add_prefix("subcategory"))
        else:
            raw_id = self.initial.get("subcategory")

        if isinstance(raw_id, Subcategory):
            raw_id = raw_id.pk

        try:
            subcategory_id = int(raw_id)
        except (TypeError, ValueError):
            return

        if not 0 < subcategory_id < 2**63:
            return

        subcategory = Subcategory.objects.select_related("category").filter(
            pk=subcategory_id
        ).first()
        if subcategory is None:
            return

        field = self.fields["tags"]
        field.queryset = subcategory.available_tags.select_related("group").order_by(
            "group_id", "id"
        )
        field.widget.category_name = subcategory.category.name

    def clean_tags(self):
        tags = self.cleaned_data["tags"]
        validate_combination(tags)
        return tags
