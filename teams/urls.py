from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("", views.TeamListView.as_view(), name="list"),
    path("new/", views.TeamCreateView.as_view(), name="create"),
    path("<int:pk>/", views.TeamDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.TeamUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.TeamDeleteView.as_view(), name="delete"),
    path("<int:pk>/members/add/", views.TeamAddMemberView.as_view(), name="add_member"),
    path(
        "<int:pk>/members/<int:user_pk>/remove/",
        views.TeamRemoveMemberView.as_view(),
        name="remove_member",
    ),
]
