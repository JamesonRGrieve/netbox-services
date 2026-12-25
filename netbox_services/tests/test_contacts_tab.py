# SPDX-License-Identifier: AGPL-3.0-or-later
"""G3 (operator 2026-12-24, qq #760 "Add owner and contacts"): a service instance's page has NetBox's Contacts tab,
and the tab lists the people assigned to it (nbshots25 found the tab missing: the route wasn't in urls.py)."""

from __future__ import annotations

from django.urls import reverse
from tenancy.models import Contact, ContactAssignment, ContactRole
from utilities.testing import TestCase

from .utils import make_catalog, make_instance

VIEW = ("netbox_services.view_serviceinstance", "tenancy.view_contactassignment")


class ContactsTabTest(TestCase):
    def test_the_tab_lists_the_instances_contacts(self) -> None:
        inst = make_instance(make_catalog("contactsapp"), hostname="with-contacts")
        role = ContactRole.objects.create(name="Service owner", slug="service-owner")
        ContactAssignment.objects.create(object=inst, contact=Contact.objects.create(name="Alex Example"), role=role)
        self.add_permissions(*VIEW)
        url = reverse("plugins:netbox_services:serviceinstance_contacts", kwargs={"pk": inst.pk})
        self.assertIn(url, self.client.get(inst.get_absolute_url()).content.decode())
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertIn("Alex Example", page.content.decode())
