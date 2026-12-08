
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from django.contrib.auth.password_validation import validate_password

from accounts.models import User, Role, UserRole


class WBMSLoginSerializer(TokenObtainPairSerializer):
    username_field = "email"

    def validate(self, attrs):
        data = super().validate(attrs)

        data["user"] = {
            "id": str(self.user.id),
            "email": self.user.email,
            "first_name": self.user.first_name,
            "last_name": self.user.last_name,
            "full_name": self.user.full_name,
            "email_verified": self.user.email_verified,
            "phone_verified": self.user.phone_verified,
        }

        return data


class ProfileRoleAssignmentSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    role_code = serializers.CharField(source="role.code", read_only=True)
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = UserRole
        fields = [
            "id",
            "role",
            "role_name",
            "role_code",
            "company",
            "company_name",
            "assigned_at",
        ]
        read_only_fields = fields


class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    roles = serializers.SerializerMethodField()
    role_assignments = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "is_staff",
            "email_verified",
            "phone_verified",
            "date_joined",
            "roles",
            "role_assignments",
        ]
        read_only_fields = fields

    def get_role_assignments(self, obj):
        assignments = (
            UserRole.objects
            .filter(user=obj, role__is_active=True)
            .select_related("role", "company")
            .order_by("role__name")
        )
        return ProfileRoleAssignmentSerializer(
            assignments,
            many=True,
        ).data

    def get_roles(self, obj):
        return list(
            UserRole.objects
            .filter(user=obj, role__is_active=True)
            .values_list("role__code", flat=True)
            .distinct()
            .order_by("role__code")
        )


class AdminUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "password",
            "is_active",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        email = validated_data.pop("email")

        return User.objects.create_user(
            email=email,
            password=password,
            **validated_data,
        )


class AdminUserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "is_active",
            "email_verified",
            "phone_verified",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "email",
            "email_verified",
            "phone_verified",
            "date_joined",
        ]


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "code",
            "description",
            "is_active",
        ]


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(
        source="role.name",
        read_only=True,
    )

    role_code = serializers.CharField(
        source="role.code",
        read_only=True,
    )

    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )

    class Meta:
        model = UserRole
        fields = [
            "id",
            "role",
            "role_name",
            "role_code",
            "company",
            "company_name",
            "assigned_at",
        ]
        read_only_fields = [
            "id",
            "assigned_at",
        ]

    def validate(self, attrs):
        user = self.context["managed_user"]
        role = attrs["role"]
        company = attrs.get("company")

        if not role.is_active:
            raise serializers.ValidationError({
                "role": "You cannot assign an inactive role."
            })

        if UserRole.objects.filter(
            user=user,
            role=role,
            company=company,
        ).exists():
            raise serializers.ValidationError(
                "This user already has this role in the selected scope."
            )

        return attrs

    def create(self, validated_data):
        validated_data["user"] = self.context["managed_user"]
        validated_data["assigned_by"] = self.context["request"].user

        return super().create(validated_data)
