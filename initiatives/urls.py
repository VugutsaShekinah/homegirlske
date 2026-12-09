from django.urls import path

from . import views

app_name = "initiatives"

urlpatterns = [
    path("", views.LandingView.as_view(), name="landing"),
    path("programmes/<slug:slug>/", views.ProgrammeDetailView.as_view(), name="programme_detail"),
]
