from django.urls import path

from .views import (
    OrganizationListCreateView,
    OrganizationAdminCreateView,
    OrganizationAdminDetailView,
    OrganizationDetailView,
    OrganizationStatusView,
    OrganizationAdminStatusView,
    OrganizationDistributionView,
    SuperAdminActivityLogsView,
    OrganizationDashboardOverviewView,
)

urlpatterns = [
    path("organizations/",OrganizationListCreateView.as_view(),name="organization-list-create",),
    path("organizations/<int:organization_id>/admins/",OrganizationAdminCreateView.as_view(),name="organization-admin-create",),
    path(
    "organizations/<int:organization_id>/admins/<int:admin_id>/",
    OrganizationAdminDetailView.as_view(),
    name="organization-admin-detail",),
    path(
    "organizations/<int:organization_id>/",
    OrganizationDetailView.as_view(),
    name="organization-detail",),
    path(
    "organizations/<int:organization_id>/status/",
    OrganizationStatusView.as_view(),
    name="organization-status",),
    path(
    "organizations/<int:organization_id>/admins/<int:admin_id>/status/",
    OrganizationAdminStatusView.as_view(),
    name="organization-admin-status",),
    path(
    "dashboard/organization-distribution/",
    OrganizationDistributionView.as_view(),
    name="organization-distribution",),
    path(
    "dashboard/activity-logs/",
    SuperAdminActivityLogsView.as_view(),
    name="super-admin-activity-logs",),
    path(
    "organizations/<int:organization_id>/dashboard/overview/",
    OrganizationDashboardOverviewView.as_view(),
    name="organization-dashboard-overview",
    ),
]