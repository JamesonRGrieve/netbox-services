from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# SecretReference (N8, card 593): where a credential for any NetBox object lives in OpenBao. Additive.
import django.db.models.deletion
import netbox.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

import netbox_services.validators

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("extras", "0138_customfieldchoiceset_choice_colors"),
        ("netbox_services", "0018_hamirror_mirror_serves_web"),
    ]

    operations: list[Operation] = [
        migrations.CreateModel(
            name="SecretReference",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("created", models.DateTimeField(auto_now_add=True, null=True)),
                ("last_updated", models.DateTimeField(auto_now=True, null=True)),
                ("custom_field_data", models.JSONField(blank=True, default=dict, encoder=utilities.json.CustomFieldJSONEncoder)),
                ("assigned_object_id", models.PositiveBigIntegerField()),
                ("key", models.CharField(help_text="Logical credential name.", max_length=100)),
                ("path", models.CharField(help_text="OpenBao KV path (a reference, never the secret).", max_length=255, validators=[netbox_services.validators.validate_openbao_ref])),
                ("field", models.CharField(blank=True, help_text="Key inside the secret at path (blank = key).", max_length=100)),
                ("description", models.CharField(blank=True, max_length=200)),
                ("assigned_object_type", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="+", to="contenttypes.contenttype")),
                ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag")),
            ],
            options={
                "verbose_name": "Secret Reference",
                "ordering": ["assigned_object_type", "assigned_object_id", "key"],
                "indexes": [models.Index(fields=["assigned_object_type", "assigned_object_id"], name="netbox_serv_secref_obj_idx")],
                "constraints": [models.UniqueConstraint(fields=("assigned_object_type", "assigned_object_id", "key"), name="netbox_services_secretreference_unique_object_key")],
            },
            bases=(netbox.models.deletion.DeleteMixin, models.Model),
        ),
    ]
