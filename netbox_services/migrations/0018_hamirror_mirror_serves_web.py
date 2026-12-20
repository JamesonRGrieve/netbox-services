from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# HAMirror.mirror_serves_web (operator 2026-12-08): whether a pair's mirror is set up to answer the
# service's web requests, the typed home of the pipeline's serving-standby enrolment list. Additive
# with a default: every pair reads False until set.
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_services", "0017_ha_mirror_policy"),
    ]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="hamirror",
            name="mirror_serves_web",
            field=models.BooleanField(
                default=False,
                help_text="The mirror is set up to answer the service's web requests (its own web and app "
                          "config, pointed at its local copy), so it can take the visitors when the primary "
                          "is down or switched over. Off: the mirror only holds the data.",
            ),
        ),
    ]
