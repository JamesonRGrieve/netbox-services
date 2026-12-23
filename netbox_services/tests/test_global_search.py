# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: every index is registered and indexes real text fields; every model is indexed or listed here."""

from __future__ import annotations

from typing import Any

from django.apps import apps
from django.db import models
from django.test import SimpleTestCase, TestCase
from netbox.search import get_indexer
from tenancy.models import Tenant

from netbox_services import search
from netbox_services.models import InstanceOpenBaoPath, SecretReference

from .utils import make_catalog, make_instance

# Field types NetBox indexes as text: an address field is cached as its string, so a search for the address finds it.
SEARCHABLE_FIELDS: tuple[type[models.Field[Any, Any]], ...] = (
    models.CharField,
    models.TextField,
    models.GenericIPAddressField,
)

# Models with no text of their own to find them by (links, settings, readings).
UNINDEXED: frozenset[str] = frozenset(
    {
        "CatalogCredential",
        "CatalogSecondaryPort",
        "CatalogTestIntegration",
        "CatalogTestState",
        "HAMirror",
        "HostRoleAssignment",
        "HostRoleAssignmentVar",
        "IntegrationParam",
        "McpServer",
        "McpServerParam",
        "ServiceInstanceConfigValue",
    }
)


class SearchIndexTest(SimpleTestCase):
    def test_every_index_is_registered(self) -> None:
        for index in search.indexes:
            with self.subTest(index=index.__name__):
                self.assertIs(get_indexer(index.model), index)

    def test_indexed_fields_are_text_fields_of_the_model(self) -> None:
        for index in search.indexes:
            self.assertTrue(index.fields)
            for name, weight in index.fields:
                with self.subTest(index=index.__name__, field=name):
                    self.assertIsInstance(index.model._meta.get_field(name), SEARCHABLE_FIELDS)
                    self.assertGreater(weight, 0)
            for name in index.display_attrs:
                with self.subTest(index=index.__name__, attr=name):
                    self.assertIsNotNone(index.model._meta.get_field(name))

    def test_every_model_is_indexed_or_listed(self) -> None:
        config = apps.get_app_config(search.__name__.rpartition(".")[0])
        names = {model.__name__ for model in config.get_models()}
        indexed = {index.model.__name__ for index in search.indexes}
        self.assertEqual(names - indexed, UNINDEXED)
        self.assertFalse(indexed - names)


class SecretPathSearchTest(TestCase):
    def test_a_path_is_searchable_on_both_kinds_of_pointer(self) -> None:
        tenant = Tenant.objects.create(name="Search Tenant", slug="search-tenant")
        ref = SecretReference.objects.create(assigned_object=tenant, key="api", path="demo/example")
        pointer = InstanceOpenBaoPath.objects.create(
            instance=make_instance(make_catalog("searchapp")), key="admin", path="svc/searchapp/admin"
        )
        self.assertIn("demo/example", str(search.SecretReferenceIndex.to_cache(ref)))
        self.assertIn("svc/searchapp/admin", str(search.InstanceOpenBaoPathIndex.to_cache(pointer)))
