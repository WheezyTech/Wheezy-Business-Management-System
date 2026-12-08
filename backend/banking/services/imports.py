
import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction

from banking.models import BankStatement, BankStatementLine


ZERO = Decimal("0.00")


def parse_statement_date(value, field_name):
    value = (value or "").strip()

    if not value:
        raise ValidationError(f"{field_name} is required.")

    for date_format in (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue

    raise ValidationError(
        f"Invalid {field_name}: {value}. "
        "Use YYYY-MM-DD or DD/MM/YYYY."
    )


def parse_statement_amount(value, field_name, required=False):
    value = (value or "").strip()

    if not value:
        if required:
            raise ValidationError(f"{field_name} is required.")
        return ZERO

    # Support CSV values such as 1,250.50.
    normalized = value.replace(",", "").replace(" ", "")

    try:
        amount = Decimal(normalized)
    except InvalidOperation:
        raise ValidationError(f"Invalid {field_name}: {value}.")

    if not amount.is_finite():
        raise ValidationError(f"Invalid {field_name}: {value}.")

    if amount < ZERO:
        raise ValidationError(f"{field_name} cannot be negative.")

    return amount.quantize(Decimal("0.01"))


def normalize_headers(headers):
    if not headers:
        raise ValidationError("The CSV file has no header row.")

    return {
        str(header).strip().lower(): header
        for header in headers
        if header is not None and str(header).strip()
    }


@transaction.atomic
def import_bank_statement_csv(statement_id, uploaded_file, user):
    statement = (
        BankStatement.objects.select_for_update()
        .select_related("bank_account")
        .get(pk=statement_id)
    )

    if statement.status != BankStatement.Status.DRAFT:
        raise ValidationError("Only draft statements can receive imports.")

    if not statement.bank_account.is_active:
        raise ValidationError("This bank account is inactive.")

    if statement.lines.exists():
        raise ValidationError(
            "This statement already has transactions. "
            "Create a new statement to import another file."
        )

    try:
        raw_content = uploaded_file.read()
        if isinstance(raw_content, bytes):
            content = raw_content.decode("utf-8-sig")
        else:
            content = raw_content
    except UnicodeDecodeError:
        raise ValidationError(
            "Could not read the CSV file. Save it as UTF-8 CSV and try again."
        )

    if not content.strip():
        raise ValidationError("The uploaded CSV file is empty.")

    reader = csv.DictReader(io.StringIO(content))
    headers = normalize_headers(reader.fieldnames)

    required_headers = {
        "transaction_date",
        "description",
        "reference",
        "debit",
        "credit",
        "running_balance",
    }

    missing_headers = required_headers - set(headers)

    if missing_headers:
        raise ValidationError(
            "Missing CSV columns: " + ", ".join(sorted(missing_headers))
        )

    if not reader.fieldnames:
        raise ValidationError("The CSV file has no header row.")

    imported_lines = []
    total_credits = ZERO
    total_debits = ZERO
    row_number = 1

    for csv_row_number, row in enumerate(reader, start=2):
        if not any(str(value or "").strip() for value in row.values()):
            continue

        try:
            transaction_date = parse_statement_date(
                row.get(headers["transaction_date"]),
                "transaction_date",
            )

            description = (
                row.get(headers["description"]) or ""
            ).strip()

            if not description:
                raise ValidationError("Description is required.")

            reference = (
                row.get(headers["reference"]) or ""
            ).strip()

            debit = parse_statement_amount(
                row.get(headers["debit"]),
                "debit",
            )
            credit = parse_statement_amount(
                row.get(headers["credit"]),
                "credit",
            )

            if debit == ZERO and credit == ZERO:
                raise ValidationError(
                    "Each transaction must have a debit or credit amount."
                )

            if debit > ZERO and credit > ZERO:
                raise ValidationError(
                    "A transaction cannot contain both debit and credit amounts."
                )

            running_balance = parse_statement_amount(
                row.get(headers["running_balance"]),
                "running_balance",
            )

            value_date = None
            if "value_date" in headers:
                raw_value_date = row.get(headers["value_date"])
                if raw_value_date and raw_value_date.strip():
                    value_date = parse_statement_date(
                        raw_value_date,
                        "value_date",
                    )

            if not statement.start_date <= transaction_date <= statement.end_date:
                raise ValidationError(
                    "Transaction date is outside the statement period."
                )

            if value_date and not statement.start_date <= value_date <= statement.end_date:
                raise ValidationError(
                    "Value date is outside the statement period."
                )

            if debit > ZERO:
                transaction_type = BankStatementLine.TransactionType.DEBIT
                amount = debit
                total_debits += debit
            else:
                transaction_type = BankStatementLine.TransactionType.CREDIT
                amount = credit
                total_credits += credit

            imported_lines.append(
                BankStatementLine(
                    statement=statement,
                    line_number=row_number,
                    transaction_date=transaction_date,
                    value_date=value_date,
                    description=description[:500],
                    reference=reference[:150],
                    transaction_type=transaction_type,
                    amount=amount,
                    running_balance=running_balance,
                )
            )

            row_number += 1

        except ValidationError as exc:
            messages = getattr(exc, "messages", [str(exc)])
            raise ValidationError(
                f"CSV row {csv_row_number}: {' '.join(messages)}"
            )

    if not imported_lines:
        raise ValidationError("No valid transactions were found in the CSV file.")

    calculated_closing = (
        statement.opening_balance + total_credits - total_debits
    )

    if calculated_closing != statement.closing_balance:
        raise ValidationError(
            f"Imported transactions produce a closing balance of "
            f"{calculated_closing}, but the statement closing balance is "
            f"{statement.closing_balance}. No transactions were imported."
        )

    # Validate every row before writing any rows.
    for line in imported_lines:
        line.full_clean()

    BankStatementLine.objects.bulk_create(imported_lines)

    statement.import_source = "CSV"
    statement.source_file_name = getattr(
        uploaded_file,
        "name",
        "",
    )[:255]
    statement.imported_by = user
    statement.save(
        update_fields=[
            "import_source",
            "source_file_name",
            "imported_by",
            "updated_at",
        ]
    )

    return {
        "statement_id": str(statement.id),
        "imported_count": len(imported_lines),
        "total_credits": str(total_credits),
        "total_debits": str(total_debits),
        "calculated_closing_balance": str(calculated_closing),
    }
