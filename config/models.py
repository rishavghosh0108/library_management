from django.db import models
from django.utils.translation import gettext_lazy as _

class BaseModel(models.Model):
    """Abstract base model with common fields for all models."""
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True, verbose_name=_("Updated At"))

    class Meta:
        abstract = True