from django.contrib.auth.models import BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class SkillManager(models.Manager):
    def get_or_create_by_name(self, name):
        return self.alias(name_key=Lower("name")).get_or_create(
            name_key__exact=Lower(models.Value(name)),
            defaults={"name": name},
        )


class UserManager(BaseUserManager):
    """
    manager for custom model User with email instead of username
    """

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("superuser must be is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("superuser must be is_superuser=True")
        return self._create_user(email, password, **extra_fields)