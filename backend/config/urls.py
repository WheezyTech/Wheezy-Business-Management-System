from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/hr/", include("hr.urls")),
    path("api/v1/organizations/", include("organizations.urls")),
    path("api/v1/payroll/", include("payroll.urls")),
    path("api/v1/finance/", include("finance.urls")),
    path("api/v1/banking/", include("banking.urls")),
    path("api/v1/recruitment/", include("recruitment.urls")),
    path("api/v1/crm/", include("crm.urls")),
]
