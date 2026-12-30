from django.urls import path
from . import views

app_name = "student"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("book/<int:slot_id>/", views.book_slot_view, name="book_slot"),
    path("cancel/<int:booking_id>/", views.cancel_booking_view, name="cancel_booking"),
]
