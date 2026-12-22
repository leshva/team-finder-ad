from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin
)
from django.db.models.functions import Lower

from core.constants import (
    USER_ABOUT_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
    USER_SURNAME_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
)

from .managers import UserManager, SkillManager
from .validators import transform_phone, validate_github_url, validate_phone
from .generate_avatar import generate_avatar


class Skill(models.Model):
    name = models.CharField(
        max_length=SKILL_NAME_MAX_LENGTH,
        unique=True,
        verbose_name="Название"
    )

    objects = SkillManager()

    class Meta:
        ordering = [Lower("name"), "name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_skill_name_ci")
        ]
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"

    def __str__(self):
        return f"{self.name}"


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(
        unique=True,
        verbose_name="Email",
    )
    name = models.CharField(
        max_length=USER_NAME_MAX_LENGTH,
        verbose_name="Имя",
    )
    surname = models.CharField(
        max_length=USER_SURNAME_MAX_LENGTH,
        verbose_name="Фамилия",
    )
    avatar = models.ImageField(
        upload_to="avatars/",
        blank=True,
        verbose_name="Аватар",
    )
    phone = models.CharField(
        max_length=USER_PHONE_MAX_LENGTH,
        blank=True,
        default="",
        validators=[validate_phone],
        verbose_name="Телефон",
    )
    github_url = models.URLField(
        blank=True,
        validators=[validate_github_url],
        verbose_name="GitHub"
    )
    about = models.TextField(
        max_length=USER_ABOUT_MAX_LENGTH,
        blank=True,
        verbose_name="О себе",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Активен",
    )
    is_staff = models.BooleanField(
        default=False,
        verbose_name="Администратор"
    )
    skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name="users",
        verbose_name="Навыки",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ("-id", )
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_user_email_ci"),
            models.UniqueConstraint(fields=["phone"],
                                    condition=~models.Q(phone=""), name="unique_user_phone"),
        ]

    def __str__(self):
        return f"{self.name} {self.surname}"

    def clean(self):
        super().clean()
        self.email = self.email.strip().lower()
        self.phone = transform_phone(self.phone)

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = transform_phone(self.phone)

        if not self.avatar:
            self.avatar = generate_avatar(self.name)
        super().save(*args, **kwargs)
