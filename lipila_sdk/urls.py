from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (
    logout_view,
    submit_bill_collection,
    signup_view,
    login_view,
    dashboard_view,
    docs_view,
)

urlpatterns = [
    path(
        "submit_bill_collection/", submit_bill_collection, name="submit_bill_collection"
    ),
    path("documentation/", docs_view, name="docs"),
    path("signup/", signup_view, name="signup"),
    path("login/", login_view, name="login"),
    path("manage-apps/", dashboard_view, name="console"),
    path("logout/", logout_view, name="logout"),
]
