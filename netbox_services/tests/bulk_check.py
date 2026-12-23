# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks for the Import and Edit Selected pages that ``bulk.py`` builds, against real rows (no mocks).

Byte-identical in every plugin with models; netbox-services holds the reference copy. A plugin's view test calls
``check_bulk_pages`` once per record it already makes in ``setUpTestData``.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, cast

from django.contrib.postgres.forms import SimpleArrayField
from django.forms.models import model_to_dict
from django.test import TestCase
from django.urls import reverse
from utilities.forms.fields import CSVContentTypeField, CSVModelChoiceField, CSVModelMultipleChoiceField


def _text(field: Any, value: Any) -> str:
    """One value as a person would write it in an import file."""
    if value is None:
        return ""
    if isinstance(field, CSVContentTypeField):
        return f"{value.app_label}.{value.model}"
    if isinstance(field, CSVModelMultipleChoiceField):
        return ",".join(str(getattr(v, field.to_field_name or "pk")) for v in value.all())
    if isinstance(field, CSVModelChoiceField):
        return str(getattr(value, field.to_field_name or "pk"))
    if isinstance(field, SimpleArrayField):
        return ",".join(str(v) for v in value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return str(value)


def export_file(form_class: Any, obj: Any) -> str:
    """The record as an import file with an ``id`` column, so importing it updates the record."""
    on_model = {f.name for f in obj._meta.get_fields()}  # forms add _init_time and changelog_message
    names = [n for n in form_class.base_fields if n not in ("id", "tags") and n in on_model]  # id is written first
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", *names])
    writer.writerow([obj.pk, *(_text(form_class.base_fields[n], getattr(obj, n)) for n in names)])
    return out.getvalue()


def _errors(response: Any) -> str:
    context = getattr(response, "context", None)
    form = context.get("form") if context else None
    return str(getattr(form, "errors", "")) or response.content.decode()[:2000]


def check_bulk_pages(case: TestCase, app: str, name: str, obj: Any) -> None:
    """Import and Edit Selected render, and a record exported and imported again comes back unchanged."""
    importer = reverse(f"plugins:{app}:{name}_bulk_import")
    editor = reverse(f"plugins:{app}:{name}_bulk_edit")
    case.assertEqual(case.client.get(importer).status_code, 200)
    case.assertEqual(case.client.post(editor, {"pk": [obj.pk]}).status_code, 200)

    view: Any = cast("Any", case.client.get(importer).resolver_match.func).view_class
    before = model_to_dict(obj)
    data = {"data": export_file(view.model_form, obj), "format": "csv", "csv_delimiter": ","}
    response = case.client.post(importer, data)
    case.assertEqual(response.status_code, 302, _errors(response))
    obj.refresh_from_db()
    case.assertEqual(model_to_dict(obj), before)
