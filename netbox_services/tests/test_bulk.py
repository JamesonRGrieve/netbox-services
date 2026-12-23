# SPDX-License-Identifier: AGPL-3.0-or-later
"""Import and Edit Selected (``bulk.py``): every list has both pages, and records survive a round trip.

A record exported as an import file with its ``id`` and imported again must come back unchanged
(``bulk_check.check_bulk_pages``), for a plain record, one with a link, one with a generic parent and
one whose link has no name, so it is given by number.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import URLPattern, reverse

from .. import urls
from ..bulk import bulk_edit_form, import_form, link_lookup
from ..models import CatalogCredential, InstanceOpenBaoPath, ServiceCatalog, ServiceInstance
from .bulk_check import check_bulk_pages
from .utils import make_catalog, make_instance

APP = "netbox_services"


def _list_names() -> list[str]:
    return [
        p.name[: -len("_list")]
        for p in urls.urlpatterns
        if isinstance(p, URLPattern) and p.name and p.name.endswith("_list")
    ]


class BulkPagesTest(TestCase):
    catalog: ServiceCatalog
    instance: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.catalog = make_catalog("wordpress")
        cls.instance = make_instance(cls.catalog, hostname="blog.example")

    def setUp(self) -> None:
        user = get_user_model().objects.create_user(username="admin", is_superuser=True, is_staff=True)
        self.client.force_login(user)

    def test_every_list_has_an_import_page(self) -> None:
        names = _list_names()
        self.assertTrue(names)
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(f"plugins:{APP}:{name}_bulk_import")).status_code, 200)

    def test_a_plain_record_round_trips(self) -> None:
        check_bulk_pages(self, APP, "servicecatalog", self.catalog)

    def test_a_linked_record_round_trips(self) -> None:
        cred = CatalogCredential.objects.create(catalog=self.catalog, cred_id="admin_pass", deploy_var="wp_admin")
        check_bulk_pages(self, APP, "catalogcredential", cred)

    def test_a_record_with_a_generic_parent_round_trips(self) -> None:
        check_bulk_pages(self, APP, "serviceinstance", self.instance)

    def test_a_link_without_a_name_is_given_by_number(self) -> None:
        self.assertEqual(link_lookup(ServiceInstance), "pk")
        self.assertEqual(link_lookup(ServiceCatalog), "name")
        pointer = InstanceOpenBaoPath.objects.create(instance=self.instance, key="db_password", path="svc/wp/db")
        check_bulk_pages(self, APP, "instanceopenbaopath", pointer)


class BulkFormTest(TestCase):
    def test_edit_selected_leaves_out_what_many_records_cannot_share(self) -> None:
        fields = bulk_edit_form(ServiceCatalog).base_fields
        self.assertNotIn("name", fields)
        self.assertIn("description", fields)

    def test_import_takes_every_field_a_person_sets(self) -> None:
        fields = import_form(CatalogCredential).base_fields
        self.assertTrue({"catalog", "cred_id", "length", "deploy_var"} <= set(fields))
