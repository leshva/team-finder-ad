from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import DjangoValidationError
from rest_framework import serializers

from .models import Skill
from projects.models import Project
from .validators import transform_phone
from core.constants import SKILL_NAME_MAX_LENGTH

User = get_user_model()


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "name")


class ProjectSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Project
        fields = (
            "id", "name", "desription", "owner", "created_at",
            "github_url", "status",
        )


class UserListSerializer(serializers.ModelSerializer):
    """
    nonfull picture about user for list
    """
    skills = serializers.SlugRelatedField(
        many=True, read_only=True, slug_field="name"
    )
    class Meta:
        model = User
        fields = ("id", "name", "surname", "avatar", "skills")


class UserDetailSerializer(serializers.ModelSerializer):
    """
    full picture about user
    """
    skills = SkillSerializer(many=True, read_only=True)
    full_name = serializers.CharField(source="get_full_name",
                                      read_only=True)
    owned_projects = serializers.SerializerMethodField()
    participated_projects = serializers.SerializerMethodField()

    def get_owned_projects(self, obj):
        return ProjectSerializer(obj.owned_projects.all(), many=True).data

    def get_participated_projects(self, obj):
        return ProjectSerializer(obj.participated_projects.all(), many=True).data

    
    class Meta:
        model = User
        fields = (
            "id", "email", "name", "surname", "full_name", "avatar",
            "phone", "github_url", "about", "skills", "is_active",
            "owned_projects", "participated_projects",
        )
        read_only_fields = ("id", "email", "is_active")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("email", "name", "surname", "password", "password_confirm")

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("email is busy")
        return value

    def validate(self, attrs):
        password_confirm = attrs.pop("password_confirm", None)
        if attrs["password"] != password_confirm:
            raise serializers.ValidationError(
                {"password_confirm": "password do not match"}
            )
         # Проверяем пароль с учётом того, что уже ввели в email/name/surname
        candidate = User(
            email=attrs["email"],
            name=attrs["name"],
            surname=attrs["surname"],
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "phone",
                  "github_url", "about")

    def validate_phone(self, value):
        value = transform_phone(value or "")
        if value and User.objects.filter(phone=value).exclude(
            pk=self.instance.pk if self.instance else None
        ).exists():
            raise serializers.ValidationError("phone is busy")
        return value


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        request = self.context.get("request")
        if request is None:
            raise RuntimeError(
                "PasswordChangeSerializer requires 'request' in context"
            )
        if not request.user.check_password(value):
            raise serializers.ValidationError("the current password is incorrect")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "passwords do not match"}
            )
        request = self.context.get("request")
        if request is not None:
            try:
                validate_password(attrs["new_password"], user=request.user)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(
                    {"new_password": list(exc.messages)}
                )
        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class AddSkillSerializer(serializers.Serializer):
    skill_id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(
        required=False, allow_blank=True, max_length=SKILL_NAME_MAX_LENGTH
    )

    def validate_name(self, value):
        return value.strip()

    def validate(self, attrs):
        has_id = attrs.get("skill_id") is not None
        has_name = bool(attrs.get("name", "").strip())
        if not has_id and not has_name:
            raise serializers.ValidationError(
                {"name": "need to specify skill_id or name"}
            )
        return attrs