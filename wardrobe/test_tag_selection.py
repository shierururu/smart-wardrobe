from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.http import QueryDict
from django.test import TestCase, override_settings
from PIL import Image

from .forms import ItemForm
from .models import Color, Item, Subcategory, Tag
from .tag_selection import is_additional


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class TagSelectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_wardrobe", stdout=StringIO())
        cls.owner = get_user_model().objects.create_user(username="test_owner")
        cls.color = Color.objects.get(name="Белый")
        cls.jeans = Subcategory.objects.get(name="Джинсы")
        cls.item = Item.objects.create(
            name="Джинсы", subcategory=cls.jeans, color=cls.color,
            owner=cls.owner, photo="wardrobe/test.png",
        )

    def tag(self, name):
        return Tag.objects.get(name=name)

    def form(self, subcategory, *names):
        return ItemForm(
            data={
                "name": "Вещь",
                "subcategory": Subcategory.objects.get(name=subcategory).pk,
                "color": self.color.pk,
                "tags": [self.tag(name).pk for name in names],
            },
            instance=self.item,
        )

    def test_optional(self):
        form = self.form("Джинсы")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.save().tags.exists())

    def test_several_materials_and_occasions(self):
        form = self.form("Джинсы", "Деним", "Хлопок", "Эластан", "Офис", "Учеба")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().tags.count(), 5)

    def test_all_subcategories_have_all_materials(self):
        for subcategory in Subcategory.objects.all():
            with self.subTest(subcategory=subcategory.name):
                form = ItemForm(initial={"subcategory": subcategory})
                tags = form.fields["tags"].queryset
                self.assertEqual(tags.filter(group__name="Материал").count(), 16)

    def test_single_choice(self):
        cases = [
            ("Футболки", "Прямой", "Свободный"),
            ("Юбки", "Мини", "Макси"),
            ("Рубашки", "Без рукавов", "Длинный рукав"),
            ("Джинсы", "Низкая", "Высокая"),
            ("Куртки", "Легкое утепление", "Сильное утепление"),
            ("Туфли", "На каблуке", "На танкетке"),
        ]
        for subcategory, first, second in cases:
            with self.subTest(group=first):
                form = self.form(subcategory, first, second)
                self.assertIn("только один", str(form.errors["tags"]))

    def test_unavailable_tag(self):
        for subcategory, tag in [
            ("Джинсы", "Длинный рукав"),
            ("Кроссовки", "Многослойность"),
            ("Сумки", "Многослойность"),
            ("Пуховики", "Без утеплителя"),
        ]:
            with self.subTest(subcategory=subcategory):
                form = self.form(subcategory, tag)
                self.assertTrue(form.has_error("tags", "invalid_choice"))

    def test_incompatible_tags(self):
        cases = [
            ("Рубашки", "Без рисунка", "Клетка"),
            ("Жакеты", "Однобортный", "Двубортный"),
            ("Юбки", "Карандаш", "Трапеция"),
            ("Юбки", "Карандаш", "Клеш"),
        ]
        for subcategory, first, second in cases:
            with self.subTest(pair=(first, second)):
                form = self.form(subcategory, first, second)
                self.assertIn("tags", form.errors)
                self.assertFalse(form.has_error("tags", "invalid_choice"))

    def test_compatible_styles(self):
        form = self.form("Юбки", "С запахом", "Трапеция")
        self.assertTrue(form.is_valid(), form.errors)

    def test_change_subcategory(self):
        self.item.tags.add(self.tag("Высокая"))
        form = self.form("Топы", "Высокая")
        self.assertFalse(form.is_valid())
        self.item.refresh_from_db()
        self.assertEqual(self.item.subcategory, self.jeans)
        self.assertEqual(self.item.tags.count(), 1)
        updated = self.form("Топы", "На одно плечо")
        self.assertTrue(updated.is_valid(), updated.errors)
        self.assertEqual(list(updated.save().tags.values_list("name", flat=True)), ["На одно плечо"])

    def test_additional_groups(self):
        self.assertTrue(is_additional("Низ", "Защитные свойства"))
        self.assertFalse(is_additional("Обувь", "Защитные свойства"))
        self.assertFalse(is_additional("Верхняя одежда", "Степень утепления"))
        self.assertFalse(is_additional("Верх", "Материал"))

    def test_widget(self):
        self.item.tags.add(self.tag("Высокая"), self.tag("Защита от ветра"))
        html = str(ItemForm(instance=self.item)["tags"])
        self.assertIn("Не указывать", html)
        self.assertIn('type="radio"', html)
        self.assertIn('type="checkbox"', html)
        self.assertIn('class="tag-group-extra" open', html)
        self.assertNotIn("Длинный рукав", html)
        self.assertIn(f'value="{self.tag("Высокая").pk}" checked', html)

    def test_create_from_browser_fields(self):
        fit = self.tag("Высокая")
        data = QueryDict(mutable=True)
        data["name"] = "Вторая пара"
        data["subcategory"] = str(self.jeans.pk)
        data["color"] = str(self.color.pk)
        data.setlist("tags", [str(self.tag("Деним").pk), str(self.tag("Хлопок").pk)])
        data[f"tags__{fit.group_id}"] = str(fit.pk)
        data[f'tags__{self.tag("Прямой").group_id}'] = ""
        image = BytesIO()
        Image.new("RGB", (2, 2)).save(image, format="PNG")
        photo = SimpleUploadedFile("test.png", image.getvalue(), content_type="image/png")
        form = ItemForm(data, {"photo": photo})
        self.assertTrue(form.is_valid(), form.errors)
        item = form.save(commit=False)
        item.owner = self.owner
        item.save()
        form.save_m2m()
        self.assertEqual(item.tags.count(), 3)

    def test_clear_all_tags_on_edit(self):
        fit = self.tag("Высокая")
        self.item.tags.add(fit, self.tag("Деним"))
        form = ItemForm(
            data={
                "name": self.item.name,
                "subcategory": self.jeans.pk,
                "color": self.color.pk,
                f"tags__{fit.group_id}": "",
            },
            instance=self.item,
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.save().tags.exists())

    def test_repeated_radio_parameter(self):
        high, low = self.tag("Высокая"), self.tag("Низкая")
        data = QueryDict(mutable=True)
        data["name"] = self.item.name
        data["color"] = str(self.color.pk)
        data["subcategory"] = str(self.jeans.pk)
        data.setlist(f"tags__{high.group_id}", [str(high.pk), str(low.pk)])
        form = ItemForm(data, instance=self.item)
        self.assertIn("только один", str(form.errors["tags"]))
