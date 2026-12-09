from django.urls import path

from finance.views import (
    FiscalYearListCreateView,
    FiscalYearDetailView,
    AccountingPeriodListCreateView,
    AccountingPeriodDetailView,
    AccountListCreateView,
    AccountDetailView,
    JournalEntryListCreateView,
    JournalEntryDetailView,
    JournalLineListCreateView,
    JournalLineDetailView,
    PostJournalEntryView,
    ReverseJournalEntryView,
    GeneralLedgerView,
    TrialBalanceView,
    ProfitAndLossView,
    BalanceSheetView,
    CloseAccountingPeriodView,
    CloseFiscalYearView,
    CustomerListCreateView,
    CustomerDetailView,
    InvoiceListCreateView,
    InvoiceDetailView,
    InvoiceLineListCreateView,
    InvoiceLineDetailView,
    IssueInvoiceView,
    CustomerPaymentListCreateView,
    CustomerPaymentDetailView,
    PaymentAllocationListCreateView,
    PaymentAllocationDetailView,
    PostCustomerPaymentView,
    SupplierListCreateView,
    SupplierDetailView,
    SupplierBillListCreateView,
    SupplierBillDetailView,
    SupplierBillLineListCreateView,
    SupplierBillLineDetailView,
    PostSupplierBillView,
    SupplierPaymentListCreateView,
    SupplierPaymentDetailView,
    SupplierPaymentAllocationListCreateView,
    SupplierPaymentAllocationDetailView,
    PostSupplierPaymentView,
)

urlpatterns = [
    # Fiscal years
    path(
        "fiscal-years/",
        FiscalYearListCreateView.as_view(),
        name="fiscal-year-list",
    ),
    path(
        "fiscal-years/<uuid:pk>/",
        FiscalYearDetailView.as_view(),
        name="fiscal-year-detail",
    ),

    # Accounting periods
    path(
        "periods/",
        AccountingPeriodListCreateView.as_view(),
        name="accounting-period-list",
    ),
    path(
        "periods/<uuid:pk>/",
        AccountingPeriodDetailView.as_view(),
        name="accounting-period-detail",
    ),
    path(
        "periods/<uuid:pk>/close/",
        CloseAccountingPeriodView.as_view(),
        name="accounting-period-close",
    ),

    path(
        "fiscal-years/<uuid:pk>/close/",
        CloseFiscalYearView.as_view(),
        name="fiscal-year-close",
    ),

    # Accounts receivable
    path(
        "customers/",
        CustomerListCreateView.as_view(),
        name="customer-list",
    ),
    path(
        "customers/<uuid:pk>/",
        CustomerDetailView.as_view(),
        name="customer-detail",
    ),
    path(
        "invoices/",
        InvoiceListCreateView.as_view(),
        name="invoice-list",
    ),
    path(
        "invoices/<uuid:pk>/",
        InvoiceDetailView.as_view(),
        name="invoice-detail",
    ),
    path(
        "invoices/<uuid:pk>/issue/",
        IssueInvoiceView.as_view(),
        name="invoice-issue",
    ),
    # Invoice lines
    path(
        "invoices/<uuid:invoice_id>/lines/",
        InvoiceLineListCreateView.as_view(),
        name="invoice-line-list",
    ),
    path(
        "invoices/<uuid:invoice_id>/lines/<uuid:pk>/",
        InvoiceLineDetailView.as_view(),
        name="invoice-line-detail",
    ),
    # Customer payments
    path(
        "payments/",
        CustomerPaymentListCreateView.as_view(),
        name="customer-payment-list",
    ),
    path(
        "payments/<uuid:pk>/",
        CustomerPaymentDetailView.as_view(),
        name="customer-payment-detail",
    ),
    path(
        "payments/<uuid:pk>/post/",
        PostCustomerPaymentView.as_view(),
        name="customer-payment-post",
    ),
    # Payment allocations
    path(
        "payments/<uuid:payment_id>/allocations/",
        PaymentAllocationListCreateView.as_view(),
        name="payment-allocation-list",
    ),
    path(
        "payments/<uuid:payment_id>/allocations/<uuid:pk>/",
        PaymentAllocationDetailView.as_view(),
        name="payment-allocation-detail",
    ),

    # Chart of accounts
    path(
        "accounts/",
        AccountListCreateView.as_view(),
        name="account-list",
    ),
    path(
        "accounts/<uuid:pk>/",
        AccountDetailView.as_view(),
        name="account-detail",
    ),

    # Journal entries
    path(
        "journals/",
        JournalEntryListCreateView.as_view(),
        name="journal-list",
    ),
    path(
        "journals/<uuid:pk>/",
        JournalEntryDetailView.as_view(),
        name="journal-detail",
    ),
    path(
        "journals/<uuid:pk>/post/",
        PostJournalEntryView.as_view(),
        name="journal-post",
    ),

    # Journal lines
    path(
        "journals/<uuid:entry_id>/lines/",
        JournalLineListCreateView.as_view(),
        name="journal-line-list",
    ),
    path(
        "journals/<uuid:entry_id>/lines/<uuid:pk>/",
        JournalLineDetailView.as_view(),
        name="journal-line-detail",
    ),

    path(
        "journals/<uuid:pk>/reverse/",
        ReverseJournalEntryView.as_view(),
        name="journal-reverse",
    ),

    # Financial reports
    path(
        "reports/legacy/general-ledger/",
        GeneralLedgerView.as_view(),
        name="general-ledger",
    ),
    path(
        "reports/legacy/trial-balance/",
        TrialBalanceView.as_view(),
        name="trial-balance",
    ),
    path(
        "reports/legacy/profit-and-loss/",
        ProfitAndLossView.as_view(),
        name="profit-and-loss",
    ),
    path(
        "reports/legacy/balance-sheet/",
        BalanceSheetView.as_view(),
        name="balance-sheet",
    ),

        # Accounts Payable
    path("suppliers/", SupplierListCreateView.as_view(), name="supplier-list"),
    path("suppliers/<uuid:pk>/", SupplierDetailView.as_view(), name="supplier-detail"),

    path("supplier-bills/", SupplierBillListCreateView.as_view(), name="supplier-bill-list"),
    path("supplier-bills/<uuid:pk>/", SupplierBillDetailView.as_view(), name="supplier-bill-detail"),
    path("supplier-bills/<uuid:pk>/post/", PostSupplierBillView.as_view(), name="supplier-bill-post"),

    path(
        "supplier-bills/<uuid:bill_id>/lines/",
        SupplierBillLineListCreateView.as_view(),
        name="supplier-bill-lines",
    ),
    path(
        "supplier-bills/<uuid:bill_id>/lines/<uuid:pk>/",
        SupplierBillLineDetailView.as_view(),
        name="supplier-bill-line-detail",
    ),

    path("supplier-payments/", SupplierPaymentListCreateView.as_view(), name="supplier-payment-list"),
    path("supplier-payments/<uuid:pk>/", SupplierPaymentDetailView.as_view(), name="supplier-payment-detail"),
    path("supplier-payments/<uuid:pk>/post/", PostSupplierPaymentView.as_view(), name="supplier-payment-post"),

    path(
        "supplier-payments/<uuid:payment_id>/allocations/",
        SupplierPaymentAllocationListCreateView.as_view(),
        name="supplier-payment-allocations",
    ),
    path(
        "supplier-payments/<uuid:payment_id>/allocations/<uuid:pk>/",
        SupplierPaymentAllocationDetailView.as_view(),
        name="supplier-payment-allocation-detail",
    ),
]

from finance.report_views import (
    TrialBalanceReportView,
    GeneralLedgerReportView,
    ProfitAndLossReportView,
    BalanceSheetReportView,
    CashBankMovementReportView,
)

urlpatterns += [
    path(
        "reports/trial-balance/",
        TrialBalanceReportView.as_view(),
        name="trial-balance-report",
    ),
    path(
        "reports/general-ledger/",
        GeneralLedgerReportView.as_view(),
        name="general-ledger-report",
    ),
    path(
        "reports/profit-and-loss/",
        ProfitAndLossReportView.as_view(),
        name="profit-and-loss-report",
    ),
    path(
        "reports/balance-sheet/",
        BalanceSheetReportView.as_view(),
        name="balance-sheet-report",
    ),
    path(
        "reports/cash-bank-movement/",
        CashBankMovementReportView.as_view(),
        name="cash-bank-movement-report",
    ),
]