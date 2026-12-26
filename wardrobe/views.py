from django.shortcuts import render

# Create your views here.

def home(request):
    categories = [
        "Верх",
        "Низ",
        "Платья и комбинезоны",
        "Верхняя одежда",
        "Обувь",
        "Аксессуары",
    ]

    context = {
        "categories": categories,
    }

    return render(request, "wardrobe/home.html", context)