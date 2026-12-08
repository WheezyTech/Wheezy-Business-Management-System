
from django.urls import path

from . import views


urlpatterns = [
    path("periods/", views.PayrollPeriodListCreateView.as_view()),
    path("runs/", views.PayrollRunListCreateView.as_view()),
    path("runs/<uuid:pk>/process/", views.ProcessPayrollView.as_view()),
    path("runs/<uuid:pk>/submit/", views.SubmitPayrollView.as_view()),
    path("runs/<uuid:pk>/approve/", views.ApprovePayrollView.as_view()),
    path("payslips/", views.PayslipListView.as_view()),
    path("payments/", views.PayrollPaymentListCreateView.as_view()),
    path(
        "payments/<uuid:pk>/status/",
        views.PayrollPaymentStatusView.as_view(),
    ),

    path(
        "reconciliation/",
        views.PayrollReconciliationView.as_view(),
        name="payroll-reconciliation",
    ),
]
