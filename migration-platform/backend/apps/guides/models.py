from django.db import models

from apps.common.models import PublishableModel, TimeStampedModel  # noqa: F401

# TODO:
#   Guide (Aggregate Root): title, slug, summary, body,
#       country -> "catalog.Country", category -> "catalog.Category",
#       migration_type -> "catalog.MigrationType",
#       last_verified_at   (ارث‌بری از PublishableModel)
#   GuideStep: guide, order, title, description
#   Source: guide, title, url, publisher, accessed_at
