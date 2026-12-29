from django.db import models


class StoreSettings(models.Model):
    bank_name = models.CharField(max_length=120, default="Commercial Bank of Ethiopia (CBE)")
    account_name = models.CharField(max_length=150, default="Roba Girmaye")
    account_number = models.CharField(max_length=60, default="1000406284623")
    secondary_bank_name = models.CharField(max_length=120, blank=True, default="Awash Bank")
    secondary_account_number = models.CharField(max_length=60, blank=True, default="013351419348900")
    telebirr_number = models.CharField(max_length=30, default="0984518604")
    store_phone = models.CharField(max_length=30, default="+25966710493")
    telegram_chat_id = models.CharField(max_length=64, blank=True)
    reservation_duration_minutes = models.PositiveIntegerField(default=30)
    pickup_instructions = models.TextField(
        blank=True,
        default="Meet at AASTU Main Gate or Student Lounge after order confirmation.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Store Settings"
        verbose_name_plural = "Store Settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "StoreSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return "AASTU Thrifts Store Settings"
