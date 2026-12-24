from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# ServiceInstance gets a tenant (G4, operator 2026-12-24 qq #761 "Via tenancy") and NetBox's own owner
# (G3, qq #760 "Add owner and contacts"); contacts come from ContactsMixin, a generic relation with no column.
# Both are nullable: every existing row keeps its values (card 593).
import django.db.models.deletion
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_services", "0021_instanceopenbaopath_ntfy_generators"),
        ("tenancy", "0022_add_comments_to_organizationalmodel"),
        ("users", "0015_owner"),
    ]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="serviceinstance",
            name="tenant",
            field=models.ForeignKey(
                blank=True,
                help_text="The client this service belongs to.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="service_instances",
                to="tenancy.tenant",
            ),
        ),
        migrations.AddField(
            model_name="serviceinstance",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="users.owner",
            ),
        ),
    ]
