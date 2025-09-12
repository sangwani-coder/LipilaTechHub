from django.urls import reverse

def features_list(request):
    return {
        "features": [
            {"name": "QuickSale", "icon": "fas fa-shopping-cart", "url": reverse("quickquote:index")},
            # {"name": "LBS-Kwacha", "icon": "fas fa-money-bill-wave", "url": reverse("kwacha:index")},
            # {"name": "LBS-HR", "icon": "fas fa-users", "url": reverse("hr:index")},
            # {"name": "LBS-Investment", "icon": "fas fa-chart-line", "url": reverse("investment:index")},
            {"name": "SkoolBit", "icon": "fas fa-school", "url": reverse("skoolbit:index")},
            # {"name": "Chafwa", "icon": "fas fa-hand-holding-heart", "url": reverse("patron:index")},
        ]
    }
