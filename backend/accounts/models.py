import re
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


def normalize_phone_number(value: str) -> str:
    """Normalize Ethiopian and standard phone numbers by removing spaces/dashes."""
    cleaned = re.sub(r"[\s\-\(\)]", "", (value or "").strip())
    if cleaned.startswith("00251"):
        cleaned = "+251" + cleaned[5:]
    elif re.match(r"^0[79]\d{8}$", cleaned):
        cleaned = "+251" + cleaned[1:]
    elif re.match(r"^251[79]\d{8}$", cleaned):
        cleaned = "+" + cleaned
    return cleaned


def validate_phone_number(value: str) -> None:
    cleaned = normalize_phone_number(value)
    if not re.match(r"^\+?\d{9,15}$", cleaned):
        raise ValidationError("Enter a valid phone number (e.g. 0911223344 or +251911223344).")


class CustomUser(AbstractUser):
    ROLE_CUSTOMER = "customer"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = (
        (ROLE_CUSTOMER, "Customer"),
        (ROLE_ADMIN, "Admin"),
    )

    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        validators=[validate_phone_number],
    )
    email = models.EmailField(blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_CUSTOMER)
    default_campus_location = models.CharField(max_length=200, blank=True)

    REQUIRED_FIELDS = ["full_name", "phone_number"]

    class Meta:
        ordering = ["-date_joined"]
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["phone_number"]),
        ]

    def clean(self):
        super().clean()
        if self.phone_number:
            self.phone_number = normalize_phone_number(self.phone_number)
        if self.email == "":
            self.email = None

    def save(self, *args, **kwargs):
        if self.phone_number:
            self.phone_number = normalize_phone_number(self.phone_number)
        if self.email == "":
            self.email = None
        if self.is_superuser and self.role != self.ROLE_ADMIN:
            self.role = self.ROLE_ADMIN
        super().save(*args, **kwargs)

    @property
    def is_store_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN or self.is_staff or self.is_superuser

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone_number})"
