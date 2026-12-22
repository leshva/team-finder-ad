import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator


PHONE_8 = re.compile(r"8[0-9]{10}")
PHONE_PLUS7 = re.compile(r"\+7[0-9]{10}")

_github_url_validator = URLValidator(schemes=["http", "https"])


def transform_phone(value: str) -> str:
    value = value.strip()
    if PHONE_8.fullmatch(value):
        return "+7" + value[1:]
    return value


def validate_phone(value: str) -> None:
    if not (PHONE_8.fullmatch(value) or PHONE_PLUS7.fullmatch(value)):
        raise ValidationError("Номер телефона должен быть в формате 8... или +7...")


def validate_github_url(value: str) -> None:
    _github_url_validator(value)
    host = urlparse(value).hostname.lower()
    if host != "github.com" and not host.endswith(".github.com"):
        raise ValidationError("Ссылка должна вести на github.com.")


