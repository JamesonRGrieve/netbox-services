from __future__ import annotations

# SPDX-License-Identifier: AGPL-3.0-or-later
from django.db import migrations


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = (("netbox_services", "0019_secretreference"),)

    operations = (
        migrations.AlterModelOptions(
            name="rotationpolicy",
            options={"ordering": ["instance", "name"], "verbose_name": "Rotation Policy", "verbose_name_plural": "Rotation Policies"},
        ),
    )
