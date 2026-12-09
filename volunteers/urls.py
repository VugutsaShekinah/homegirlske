from django.urls import path

from . import views

app_name = "volunteers"

urlpatterns = [
    path("", views.ApplyView.as_view(), name="apply"),
    path("thank-you/", views.ThanksView.as_view(), name="thanks"),
]
