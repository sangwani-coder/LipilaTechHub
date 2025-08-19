from django.urls import reverse

def features_list(request):
    return {
        "features": [
            {"name": "LBS-Sales", "icon": "fas fa-shopping-cart", "url": reverse("sales:index")},
            # {"name": "LBS-Kwacha", "icon": "fas fa-money-bill-wave", "url": reverse("kwacha:index")},
            # {"name": "LBS-HR", "icon": "fas fa-users", "url": reverse("hr:index")},
            # {"name": "LBS-Investment", "icon": "fas fa-chart-line", "url": reverse("investment:index")},
            {"name": "LBS-School Manager", "icon": "fas fa-school", "url": reverse("school:index")},
            {"name": "LBS-Patron", "icon": "fas fa-hand-holding-heart", "url": reverse("patron:index")},
        ]
    }
