from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("", views.ProjectListView.as_view(), name="list"),
    path("new/", views.ProjectCreateView.as_view(), name="create"),
    path("<int:pk>/", views.ProjectDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ProjectUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.ProjectDeleteView.as_view(), name="delete"),
    path("<int:pk>/teams/add/", views.ProjectAddTeamView.as_view(), name="add_team"),
    path(
        "<int:pk>/teams/<int:team_pk>/remove/",
        views.ProjectRemoveTeamView.as_view(),
        name="remove_team",
    ),
]
