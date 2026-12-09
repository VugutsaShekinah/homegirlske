from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("", views.CalendarView.as_view(), name="calendar"),
    path("past/", views.PastEventsView.as_view(), name="past"),
    path("<slug:slug>/", views.EventDetailView.as_view(), name="detail"),
    path("<slug:slug>/thank-you/", views.RegistrationThanksView.as_view(), name="thanks"),
]
