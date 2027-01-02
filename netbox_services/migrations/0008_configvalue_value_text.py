from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# ServiceInstanceConfigValue.value: CharField(255) -> TextField, so a whole config file (an adopted
# site's live Apache vhost, 284-1305 chars on a production fleet) can be recorded as intent. Widening only;
# every existing row fits unchanged.
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_services", "0007_mcp_servers"),
    ]

    operations: list[Operation] = [
        migrations.AlterField(
            model_name="serviceinstanceconfigvalue",
            name="value",
            field=models.TextField(
                help_text="Rendered per value_type (list = newline-delimited; secret = OpenBao path). Unbounded, so a "
                "whole config file (e.g. an adopted site's live vhost) fits exactly."
            ),
        ),
    ]
