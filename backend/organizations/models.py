
import uuid

from django.db import models


class Company(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=250, blank=True)

    registration_number = models.CharField(
        max_length=100,
        blank=True
    )

    tax_number = models.CharField(max_length=100, blank=True)

    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    website = models.URLField(blank=True)

    address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="Kenya")

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name


class Branch(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="branches"
    )

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)

    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    is_head_office = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_branch_code_per_company"
            )
        ]

    def __str__(self):
        return f"{self.company.name} - {self.name}"


class Department(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="departments"
    )

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)

    description = models.TextField(blank=True)

    manager = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_departments"
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_department_code_per_company"
            )
        ]
        ordering = ["name"]

    def __str__(self):
        return self.name


class Team(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="teams"
    )

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    team_leader = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="led_teams"
    )

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Position(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="positions"
    )

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="positions"
    )

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title
