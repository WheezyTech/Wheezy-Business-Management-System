
from rest_framework.routers import DefaultRouter

from .views import (
    CRMAccountViewSet,
    LeadViewSet,
    CRMContactViewSet,
    OpportunityViewSet,
    CRMActivityViewSet,
    CRMFollowUpViewSet,
)

router = DefaultRouter()
router.register("accounts", CRMAccountViewSet, basename="crm-account")
router.register("leads", LeadViewSet, basename="crm-lead")
router.register("contacts", CRMContactViewSet, basename="crm-contact")
router.register("opportunities", OpportunityViewSet, basename="crm-opportunity")
router.register("activities", CRMActivityViewSet, basename="crm-activity")
router.register("follow-ups", CRMFollowUpViewSet, basename="crm-follow-up")

urlpatterns = router.urls
