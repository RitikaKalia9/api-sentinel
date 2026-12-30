from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("endpoints/", views.endpoint_list, name="endpoint_list"),
    path("endpoints/add/", views.endpoint_form, name="endpoint_add"),
    path("endpoints/<int:pk>/edit/", views.endpoint_form, name="endpoint_edit"),
    path("endpoints/<int:pk>/delete/", views.endpoint_delete, name="endpoint_delete"),
    path("endpoints/<int:pk>/run/", views.endpoint_run, name="endpoint_run"),
    path("endpoints/<int:pk>/history/", views.endpoint_history, name="endpoint_history"),
]
