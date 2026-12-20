# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model names as the menu and page titles show them."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from django.test import SimpleTestCase

_models: Any = import_module("netbox_services.models")


class ModelNamesTest(SimpleTestCase):
    def test_plural(self) -> None:
        self.assertEqual(str(_models.RotationPolicy._meta.verbose_name_plural), "Rotation Policies")
