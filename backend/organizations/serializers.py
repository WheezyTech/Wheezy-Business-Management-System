
from rest_framework import serializers

from .models import Company, Branch, Department, Team, Position


def get_value(attrs, instance, field):
    """Get a submitted value or retain the existing value on update."""
    if field in attrs:
        return attrs[field]

    if instance is not None:
        return getattr(instance, field, None)

    return None


def validate_employee_membership(user, company, field_name):
    """
    Ensure a selected manager or team leader is an employee
    belonging to the same company.
    """
    if user is None:
        return

    if company is None:
        raise serializers.ValidationError({
            field_name: "A company must be selected first."
        })

    from hr.models import Employee

    if not Employee.objects.filter(
        user=user,
        company=company,
        is_active=True,
    ).exists():
        raise serializers.ValidationError({
            field_name: "This user is not an active employee of the selected company."
        })


# =========================================================
# COMPANY
# =========================================================

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )


# =========================================================
# BRANCH
# =========================================================

class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = "__all__"
        read_only_fields = ("id",)

    def validate(self, attrs):
        company = get_value(
            attrs,
            self.instance,
            "company",
        )

        if company is None:
            raise serializers.ValidationError({
                "company": "A company must be selected."
            })

        return attrs


# =========================================================
# DEPARTMENT
# =========================================================

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = "__all__"
        read_only_fields = ("id",)

    def validate(self, attrs):
        company = get_value(
            attrs,
            self.instance,
            "company",
        )

        manager = get_value(
            attrs,
            self.instance,
            "manager",
        )

        if company is None:
            raise serializers.ValidationError({
                "company": "A company must be selected."
            })

        validate_employee_membership(
            manager,
            company,
            "manager",
        )

        return attrs


# =========================================================
# TEAM
# =========================================================

class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = "__all__"
        read_only_fields = ("id",)

    def validate(self, attrs):
        department = get_value(
            attrs,
            self.instance,
            "department",
        )

        team_leader = get_value(
            attrs,
            self.instance,
            "team_leader",
        )

        if department is None:
            raise serializers.ValidationError({
                "department": "A department must be selected."
            })

        validate_employee_membership(
            team_leader,
            department.company,
            "team_leader",
        )

        return attrs


# =========================================================
# POSITION
# =========================================================

class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = "__all__"
        read_only_fields = ("id",)

    def validate(self, attrs):
        company = get_value(
            attrs,
            self.instance,
            "company",
        )

        department = get_value(
            attrs,
            self.instance,
            "department",
        )

        if company is None:
            raise serializers.ValidationError({
                "company": "A company must be selected."
            })

        if department is not None and department.company_id != company.id:
            raise serializers.ValidationError({
                "department": "The selected department does not belong to this company."
            })

        return attrs
