
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    WBMSLoginView,
    UserProfileView,
    WBMSLogoutView,
)

from accounts.views import (
    UserListCreateView,
    UserDetailView,
    RoleListView,
    UserRoleAssignmentListCreateView,
    UserRoleAssignmentDeleteView,
)

urlpatterns = [
    path("login/", WBMSLoginView.as_view(), name="wbms-login"),
    path("refresh/", TokenRefreshView.as_view(), name="wbms-refresh"),
    path("logout/", WBMSLogoutView.as_view(), name="wbms-logout"),
    path("me/", UserProfileView.as_view(), name="wbms-profile"),

    path("users/", UserListCreateView.as_view(), name="user-list-create"),
    path("users/<uuid:pk>/", UserDetailView.as_view(), name="user-detail"),
    path("roles/", RoleListView.as_view(), name="role-list"),
    path(
        "users/<uuid:user_id>/roles/",
        UserRoleAssignmentListCreateView.as_view(),
        name="user-role-list-create",
    ),
    path(
        "user-roles/<uuid:pk>/",
        UserRoleAssignmentDeleteView.as_view(),
        name="user-role-delete",
    ),
]
