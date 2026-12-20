from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
from django.db import migrations

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [("netbox_services", "0019_secretreference")]

    operations: list[Operation] = [
        migrations.AlterModelOptions(
            name="rotationpolicy",
            options={"ordering": ["instance", "name"], "verbose_name": "Rotation Policy", "verbose_name_plural": "Rotation Policies"},
        ),
    ]
