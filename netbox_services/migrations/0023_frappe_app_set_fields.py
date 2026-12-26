from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# The Frappe app set (card 393, asked by Tofu): an app extension's moves_together and required_asset_keys, and an
# instance's maintenance_window. Purely additive; every existing row gets the default (no, empty, no).
import django.contrib.postgres.fields
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [("netbox_services", "0022_serviceinstance_tenant_owner")]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="serviceinstance",
            name="maintenance_window",
            field=models.BooleanField(
                default=False,
                help_text="The instance's maintenance window is open (ERPNext only: the stack sets the site's "
                "maintenance mode and allows reads during it).",
            ),
        ),
        migrations.AddField(
            model_name="serviceinstanceextension",
            name="moves_together",
            field=models.BooleanField(
                default=False,
                help_text="The app's commit moves with the instance's other such apps, as one set, not on its own.",
            ),
        ),
        migrations.AddField(
            model_name="serviceinstanceextension",
            name="required_asset_keys",
            field=django.contrib.postgres.fields.ArrayField(
                base_field=models.CharField(max_length=100),
                blank=True,
                default=list,
                help_text="Asset keys the build must produce for this app.",
                size=None,
            ),
        ),
    ]
