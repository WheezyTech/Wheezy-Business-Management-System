from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from finance.models import Account, JournalLine

from .models import (
    BankAccount,
    BankStatement,
    BankStatementLine,
    BankReconciliation,
    BankTransactionMatch,
    ReconciliationAdjustment,
)


class BankAccountSerializer(serializers.ModelSerializer):
    ledger_account_code = serializers.CharField(
        source="ledger_account.code",
        read_only=True,
    )
    ledger_account_name = serializers.CharField(
        source="ledger_account.name",
        read_only=True,
    )

    class Meta:
        model = BankAccount
        fields = [
            "id",
            "company",
            "name",
            "bank_name",
            "branch_name",
            "account_name",
            "account_number_last4",
            "account_reference",
            "currency_code",
            "ledger_account",
            "ledger_account_code",
            "ledger_account_name",
            "opening_balance",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        ledger = attrs.get(
            "ledger_account",
            getattr(self.instance, "ledger_account", None),
        )

        if company and ledger:
            if ledger.company_id != company.id:
                raise serializers.ValidationError(
                    {"ledger_account": "Select a ledger account belonging to this company."}
                )

            if ledger.account_type != Account.AccountType.ASSET:
                raise serializers.ValidationError(
                    {"ledger_account": "The bank ledger account must be an ASSET account."}
                )

        return attrs

    def create(self, validated_data):
        instance = BankAccount(**validated_data)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)

        instance.save()
        return instance


class BankStatementSerializer(serializers.ModelSerializer):
    bank_account_name = serializers.CharField(
        source="bank_account.name",
        read_only=True,
    )
    transaction_count = serializers.IntegerField(
        source="lines.count",
        read_only=True,
    )

    class Meta:
        model = BankStatement
        fields = [
            "id",
            "bank_account",
            "bank_account_name",
            "statement_reference",
            "start_date",
            "end_date",
            "opening_balance",
            "closing_balance",
            "import_source",
            "source_file_name",
            "status",
            "transaction_count",
            "imported_by",
            "reconciled_by",
            "reconciled_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "imported_by",
            "reconciled_by",
            "reconciled_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None),
        )
        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None),
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before start date."}
            )

        if self.instance and self.instance.status != BankStatement.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft statements can be edited."
            )

        return attrs

    def create(self, validated_data):
        instance = BankStatement(**validated_data)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", exc.messages)
            )
        instance.save()
        return instance

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", exc.messages)
            )

        instance.save()
        return instance


class BankStatementLineSerializer(serializers.ModelSerializer):
    signed_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    is_matched = serializers.BooleanField(read_only=True)

    class Meta:
        model = BankStatementLine
        fields = [
            "id",
            "statement",
            "line_number",
            "transaction_date",
            "value_date",
            "description",
            "reference",
            "transaction_type",
            "amount",
            "signed_amount",
            "running_balance",
            "is_matched",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        statement = attrs.get(
            "statement",
            getattr(self.instance, "statement", None),
        )
        transaction_date = attrs.get(
            "transaction_date",
            getattr(self.instance, "transaction_date", None),
        )
        amount = attrs.get("amount", getattr(self.instance, "amount", None))

        if statement and statement.status != BankStatement.Status.DRAFT:
            raise serializers.ValidationError(
                "Transactions can only be added to draft statements."
            )

        if statement and transaction_date:
            if not statement.start_date <= transaction_date <= statement.end_date:
                raise serializers.ValidationError(
                    {"transaction_date": "Transaction date must fall within the statement period."}
                )

        if amount is not None and amount <= 0:
            raise serializers.ValidationError(
                {"amount": "Transaction amount must be greater than zero."}
            )

        return attrs

    def create(self, validated_data):
        instance = BankStatementLine(**validated_data)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", exc.messages)
            )
        instance.save()
        return instance

    def update(self, instance, validated_data):
        if instance.is_matched:
            raise serializers.ValidationError(
                "Unmatch this transaction before editing it."
            )

        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", exc.messages)
            )

        instance.save()
        return instance


class BankReconciliationSerializer(serializers.ModelSerializer):
    statement_reference = serializers.CharField(
        source="statement.statement_reference",
        read_only=True,
    )
    bank_account_name = serializers.CharField(
        source="statement.bank_account.name",
        read_only=True,
    )
    total_statement_lines = serializers.IntegerField(read_only=True)
    matched_statement_lines = serializers.IntegerField(read_only=True)
    unmatched_statement_lines = serializers.IntegerField(read_only=True)

    class Meta:
        model = BankReconciliation
        fields = [
            "id",
            "statement",
            "statement_reference",
            "bank_account_name",
            "statement_balance",
            "book_balance",
            "adjusted_statement_balance",
            "adjusted_book_balance",
            "difference",
            "total_statement_lines",
            "matched_statement_lines",
            "unmatched_statement_lines",
            "notes",
            "status",
            "prepared_by",
            "completed_by",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "statement_balance",
            "book_balance",
            "adjusted_statement_balance",
            "adjusted_book_balance",
            "difference",
            "status",
            "prepared_by",
            "completed_by",
            "completed_at",
            "created_at",
            "updated_at",
        ]


class ReconciliationAdjustmentSerializer(serializers.ModelSerializer):
    adjustment_type_display = serializers.CharField(
        source="get_adjustment_type_display",
        read_only=True,
    )
    journal_entry_number = serializers.CharField(
        source="journal_entry.entry_number",
        read_only=True,
        allow_null=True,
    )
    journal_line_description = serializers.CharField(
        source="journal_line.description",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ReconciliationAdjustment
        fields = [
            "id",
            "reconciliation",
            "adjustment_type",
            "adjustment_type_display",
            "description",
            "amount",
            "journal_line",
            "journal_line_description",
            "journal_entry",
            "journal_entry_number",
            "counter_account",
            "created_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "reconciliation",
            "journal_line",
            "journal_entry",
            "created_by",
            "created_at",
        ]


class ReconciliationAdjustmentCreateSerializer(serializers.Serializer):
    adjustment_type = serializers.ChoiceField(
        choices=ReconciliationAdjustment.AdjustmentType.choices,
    )
    description = serializers.CharField(max_length=255)
    amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    journal_line_id = serializers.UUIDField(required=False)
    counter_account_id = serializers.UUIDField(required=False)


class BankTransactionMatchSerializer(serializers.ModelSerializer):
    statement_line_description = serializers.CharField(
        source="statement_line.description",
        read_only=True,
    )
    journal_entry_number = serializers.CharField(
        source="journal_line.entry.entry_number",
        read_only=True,
    )

    class Meta:
        model = BankTransactionMatch
        fields = [
            "id",
            "statement_line",
            "statement_line_description",
            "journal_line",
            "journal_entry_number",
            "matched_by",
            "matched_at",
            "notes",
        ]
        read_only_fields = [
            "id",
            "matched_by",
            "matched_at",
        ]

    def validate(self, attrs):
        statement_line = attrs.get("statement_line")
        journal_line = attrs.get("journal_line")

        if statement_line and journal_line:
            temporary_match = BankTransactionMatch(
                statement_line=statement_line,
                journal_line=journal_line,
                matched_by=self.context["request"].user,
            )

            try:
                temporary_match.full_clean()
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    getattr(exc, "message_dict", exc.messages)
                )

        return attrs


from rest_framework import serializers
from finance.models import JournalLine


class BankMatchingCandidateSerializer(serializers.ModelSerializer):
    entry_number = serializers.CharField(
        source="entry.entry_number",
        read_only=True,
    )
    entry_date = serializers.DateField(
        source="entry.entry_date",
        read_only=True,
    )
    reference = serializers.CharField(
        source="entry.reference",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = JournalLine
        fields = [
            "id",
            "entry_number",
            "entry_date",
            "reference",
            "description",
            "debit",
            "credit",
        ]
