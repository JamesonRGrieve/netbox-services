# SPDX-License-Identifier: AGPL-3.0-or-later
"""Import from a file round trips on services' own records (``bulk_check.check_bulk_pages``).

A record exported as an import file with its ``id`` and imported again must come back unchanged: a plain record, one
with a link, one with a generic parent, and one whose link has no name, so it is given by number.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase

from ..models import CatalogCredential, InstanceOpenBaoPath, ServiceCatalog, ServiceInstance
from .bulk_check import check_bulk_pages
from .utils import make_catalog, make_instance

APP = "netbox_services"


class BulkRoundTripTest(TestCase):
    catalog: ServiceCatalog
    instance: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.catalog = make_catalog("wordpress")
        cls.instance = make_instance(cls.catalog, hostname="blog.example")

    def setUp(self) -> None:
        user = get_user_model().objects.create_user(username="admin", is_superuser=True, is_staff=True)
        self.client.force_login(user)

    def test_a_plain_record(self) -> None:
        check_bulk_pages(self, APP, "servicecatalog", self.catalog)

    def test_a_linked_record(self) -> None:
        cred = CatalogCredential.objects.create(catalog=self.catalog, cred_id="admin_pass", deploy_var="wp_admin")
        check_bulk_pages(self, APP, "catalogcredential", cred)

    def test_a_record_with_a_generic_parent(self) -> None:
        check_bulk_pages(self, APP, "serviceinstance", self.instance)

    def test_a_link_given_by_number(self) -> None:
        pointer = InstanceOpenBaoPath.objects.create(instance=self.instance, key="db_password", path="svc/wp/db")
        check_bulk_pages(self, APP, "instanceopenbaopath", pointer)
