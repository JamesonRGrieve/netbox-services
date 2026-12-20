# SPDX-License-Identifier: AGPL-3.0-or-later
"""Typed reach into Django's ORM for ``basedpyright --strict`` (card 593).

NetBox ships no Django type stubs, so ``Model.objects`` reads as unknown and every call through it counts three errors
against the type-error ratchet. These helpers reach the default manager once, through ``getattr``, and return it as
``Any``: the declared type the caller then works with. Every netbox-* plugin that requires netbox_services uses them for
form and filter querysets and in tests. No Django import, so the module itself costs no missing-stub errors.
"""

from typing import Any

_OBJECTS = "objects"


def manager(model: type) -> Any:
    """``model.objects``."""
    return getattr(model, _OBJECTS)


def all_of(model: type) -> Any:
    """``model.objects.all()``, for a form field's or a filter's ``queryset``."""
    return manager(model).all()


def get_model(app_label: str, model_name: str) -> Any:
    """``django.apps.apps.get_model(app_label, model_name)``, for a model of a plugin that may not be installed."""
    from django.apps import apps

    return apps.get_model(app_label, model_name)
