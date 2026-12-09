from django.urls import path

from . import views

app_name = "donations"

urlpatterns = [
    path("", views.ContributeView.as_view(), name="contribute"),
]
