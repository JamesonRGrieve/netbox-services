from __future__ import annotations
from typing import TYPE_CHECKING


# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_services --check --dry-run   (on a dev/ephemeral NetBox)
# InstanceOpenBaoPath.generator gains bcrypt32, bcrypt32_password and tk_lower29 for ntfy (Zephyrex
# Notifications, 2026-12-22, its card 126; card 593). Choices only: every existing row keeps its value.
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_services", "0020_rotationpolicy_plural"),
    ]

    operations: list[Operation] = [
        migrations.AlterField(
            model_name="instanceopenbaopath",
            name="generator",
            field=models.CharField(
                blank=True,
                default="",
                max_length=30,
                choices=[
                    ("", "Supplied"),
                    ("alnum32", "32 letters and digits"),
                    ("policy32", "32 chars, lower/upper/digit/special (-_.)"),
                    ("fernet32", "32 random bytes, URL-safe base64 (Fernet)"),
                    ("ed25519", "ed25519 private key (OpenSSH)"),
                    ("ed25519_public", "the same key's public half"),
                    ("bcrypt32", "bcrypt hash (cost 10) of a 32-alnum password"),
                    ("bcrypt32_password", "that hash's password"),
                    ("tk_lower29", "tk_ + 29 lowercase letters and digits (ntfy access token)"),
                    ("config", "a copy of the instance's config value"),
                ],
                help_text="How the pipeline generates the value at path + effective field (alnum32, policy32, fernet32, "
                          "ed25519, ed25519_public, bcrypt32, bcrypt32_password, tk_lower29), or config (a copy of the "
                          "instance's <catalog>_<key> config value). "
                          "Blank = supplied, never generated or overwritten. Pointers at one path + effective field "
                          "may not name two different generators; blank beside a generator is allowed (the consumer "
                          "checks whole-leaf marking). ed25519_public needs an ed25519 pointer at the same path, and "
                          "bcrypt32_password a bcrypt32 pointer.",
            ),
        ),
    ]
