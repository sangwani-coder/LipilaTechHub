from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (
    logout_view,
    complete_payment,
    signup_view,
    login_view,
    dashboard_view,
    docs_view,
)

urlpatterns = [
    path(
        "complete_payment/", complete_payment, name="complete_payment"
    ),
    path("documentation/", docs_view, name="docs"),
    path("signup/", signup_view, name="signup"),
    path("login/", login_view, name="login"),
    path("manage-apps/", dashboard_view, name="console"),
    path("logout/", logout_view, name="logout"),
]
