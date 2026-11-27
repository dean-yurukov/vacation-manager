from django.urls import path

from . import views

app_name = "leaves"

urlpatterns = [
    path("", views.MyLeaveListView.as_view(), name="my_list"),
    path("new/", views.LeaveTypeChoiceView.as_view(), name="choose_type"),
    path("new/<slug:leave_type>/", views.LeaveCreateView.as_view(), name="create"),
    path("approvals/", views.ApprovalListView.as_view(), name="approvals"),
    path("<int:pk>/", views.LeaveDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.LeaveUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.LeaveDeleteView.as_view(), name="delete"),
    path("<int:pk>/attachment/", views.LeaveAttachmentView.as_view(), name="attachment"),
    path("<int:pk>/approve/", views.LeaveApproveView.as_view(), name="approve"),
    path("<int:pk>/reject/", views.LeaveRejectView.as_view(), name="reject"),
]
