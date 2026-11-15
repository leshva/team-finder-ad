from django.conf import settings
from django.db import models
from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    pass


class Skill(models.Model):
    name = models.CharField(
        max_length=124,
        verbose_name="Название"
    )

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"

    def __str__(self):
            return f"{self.name}"


class User(models.Model):
    email = models.EmailField(
        unique=True,
        verbose_name="Email",
    )
    name = models.CharField(
        max_length=124,
        verbose_name="Имя",
    )
    surname = models.CharField(
        max_length=124,
        verbose_name="Фамилия",
    )
    avatar = models.ImageField(
        upload_to="media/avatars/",
        blank=True,
        verbose_name="Аватар",
    )
    phone = models.CharField(
        max_length=12,
        verbose_name="Телефон",
    )
    github_url = models.URLField(
        blank=True,
        verbose_name="GitHub"
    )
    about = models.TextField(
        max_length=256,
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

    class Meta:
        ordering = ("-id", )
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return f"{self.name} {self.surname}"
