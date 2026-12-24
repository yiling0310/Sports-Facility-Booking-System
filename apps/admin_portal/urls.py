from django.urls import path
from . import views

app_name = "admin_portal"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("users/", views.user_list_view, name="users"),
    path("users/create/", views.user_create_view, name="user_create"),
    path("users/<int:user_id>/edit/", views.user_update_view, name="user_edit"),
    path("sports/", views.sport_list_view, name="sports"),
    path("sports/create/", views.sport_create_view, name="sport_create"),
    path("sports/<int:sport_id>/edit/", views.sport_update_view, name="sport_edit"),
    path("sports/<int:sport_id>/delete/", views.sport_delete_view, name="sport_delete"),
    path("facilities/", views.facility_list_view, name="facilities"),
    path("facilities/create/", views.facility_create_view, name="facility_create"),
    path("facilities/<int:facility_id>/edit/", views.facility_update_view, name="facility_edit"),
    path("facilities/<int:facility_id>/delete/", views.facility_delete_view, name="facility_delete"),
    path("booking-slots/", views.slot_list_view, name="booking_slots"),
    path("booking-slots/create/", views.slot_create_view, name="slot_create"),
    path("booking-slots/<int:slot_id>/edit/", views.slot_update_view, name="slot_edit"),
    path("booking-slots/<int:slot_id>/delete/", views.slot_delete_view, name="slot_delete"),
    path("bookings/", views.booking_list_view, name="bookings"),
    path("audit-logs/", views.audit_logs, name="audit_logs"),
]
