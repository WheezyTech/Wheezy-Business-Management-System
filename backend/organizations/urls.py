
from django.urls import path

from .views import (
    CompanyListCreateView,
    CompanyDetailView,
    BranchListCreateView,
    BranchDetailView,
    DepartmentListCreateView,
    DepartmentDetailView,
    TeamListCreateView,
    TeamDetailView,
    PositionListCreateView,
    PositionDetailView,
)

urlpatterns = [
    path("companies/", CompanyListCreateView.as_view()),
    path("companies/<uuid:pk>/", CompanyDetailView.as_view()),

    path("branches/", BranchListCreateView.as_view()),
    path("branches/<uuid:pk>/", BranchDetailView.as_view()),

    path("departments/", DepartmentListCreateView.as_view()),
    path("departments/<uuid:pk>/", DepartmentDetailView.as_view()),

    path("teams/", TeamListCreateView.as_view()),
    path("teams/<uuid:pk>/", TeamDetailView.as_view()),

    path("positions/", PositionListCreateView.as_view()),
    path("positions/<uuid:pk>/", PositionDetailView.as_view()),
]
