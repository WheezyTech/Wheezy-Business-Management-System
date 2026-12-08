
from django.urls import path

from .views import (
    BankAccountListCreateView,
    BankAccountDetailView,
    BankStatementListCreateView,
    BankStatementDetailView,
    BankStatementLineListCreateView,
    BankStatementLineDetailView,
    BankReconciliationListView,
    CreateBankReconciliationView,
    RecalculateBankReconciliationView,
    MatchBankTransactionView,
    UnmatchBankTransactionView,
    BankMatchingCandidatesView,
    CompleteBankReconciliationView,
    ImportBankStatementCSVView,
    ReconciliationAdjustmentListCreateView,
    ReconciliationAdjustmentDeleteView,
)

urlpatterns = [
    # Bank accounts
    path("accounts/", BankAccountListCreateView.as_view(), name="bank-account-list"),
    path("accounts/<uuid:pk>/", BankAccountDetailView.as_view(), name="bank-account-detail"),

    # Bank statements
    path("statements/", BankStatementListCreateView.as_view(), name="bank-statement-list"),
    path("statements/<uuid:pk>/", BankStatementDetailView.as_view(), name="bank-statement-detail"),

    # Statement transactions
    path(
        "statements/<uuid:statement_id>/lines/",
        BankStatementLineListCreateView.as_view(),
        name="bank-statement-lines",
    ),
    path(
        "statements/<uuid:statement_id>/lines/<uuid:pk>/",
        BankStatementLineDetailView.as_view(),
        name="bank-statement-line-detail",
    ),

    # Reconciliation
    path(
        "reconciliations/",
        BankReconciliationListView.as_view(),
        name="bank-reconciliation-list",
    ),
    path(
        "statements/<uuid:statement_id>/reconcile/",
        CreateBankReconciliationView.as_view(),
        name="create-bank-reconciliation",
    ),
    path(
        "reconciliations/<uuid:reconciliation_id>/recalculate/",
        RecalculateBankReconciliationView.as_view(),
        name="recalculate-bank-reconciliation",
    ),
    path(
        "reconciliations/<uuid:reconciliation_id>/complete/",
        CompleteBankReconciliationView.as_view(),
        name="complete-bank-reconciliation",
    ),
    path(
        "reconciliations/<uuid:reconciliation_id>/adjustments/",
        ReconciliationAdjustmentListCreateView.as_view(),
        name="reconciliation-adjustments",
    ),
    path(
        "adjustments/<uuid:adjustment_id>/",
        ReconciliationAdjustmentDeleteView.as_view(),
        name="reconciliation-adjustment-delete",
    ),

    # Matching
    path(
        "lines/<uuid:statement_line_id>/match/",
        MatchBankTransactionView.as_view(),
        name="match-bank-transaction",
    ),
    path(
        "lines/<uuid:statement_line_id>/unmatch/",
        UnmatchBankTransactionView.as_view(),
        name="unmatch-bank-transaction",
    ),
    path(
        "lines/<uuid:statement_line_id>/candidates/",
        BankMatchingCandidatesView.as_view(),
        name="bank-matching-candidates",
    ),

    path(
        "statements/<uuid:statement_id>/import-csv/",
        ImportBankStatementCSVView.as_view(),
        name="import-bank-statement-csv",
    ),
]
