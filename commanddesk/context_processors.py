from django.urls import reverse

def features_list(request):
    return {
        "features": [
            {"name": "QuickSale", "icon": "fas fa-shopping-cart", "url": reverse("quickquote:index")},
            {"name": "School64", "icon": "fas fa-school", "url": reverse("skoolbit:index")},
        ]
    }
