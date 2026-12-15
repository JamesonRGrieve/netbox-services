# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared validators other plugins import (N8, card 593): one owner for the OpenBao-reference rule."""

from django.core.exceptions import ValidationError


def validate_openbao_ref(value: str) -> None:
    """Reject anything that is not an OpenBao KV path: it must contain ``/`` and must not look like a URL
    (``://``) or an inline literal or user@host (``@``). Blank passes (unset); a required field says so itself."""
    if value and ("/" not in value or "://" in value or "@" in value):
        raise ValidationError("Must be an OpenBao KV path (e.g. svc/app/admin), never a URL or an inline secret.")
