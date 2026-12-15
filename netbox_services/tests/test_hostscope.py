# SPDX-License-Identifier: AGPL-3.0-or-later
"""The shared host-scope base (N3): its constraints and its abstract model. Concrete subclasses (netbox-host,
netbox-meshcore, netbox-reticulum) test the behaviour against their own tables."""

from django.db.models import CheckConstraint, UniqueConstraint
from django.test import SimpleTestCase

from netbox_services.hostscope import HostScopedModel, host_constraints


class HostConstraintsTest(SimpleTestCase):
    def test_names_and_fields_follow_the_prefix_and_label(self) -> None:
        check, by_device, by_vm = host_constraints("netbox_example", "thing", "name")
        self.assertIsInstance(check, CheckConstraint)
        self.assertEqual(check.name, "netbox_example_thing_one_host")
        self.assertIsInstance(by_device, UniqueConstraint)
        self.assertEqual(by_device.name, "netbox_example_thing_unique_device")
        self.assertEqual(tuple(by_device.fields), ("device", "name"))
        self.assertEqual(by_vm.name, "netbox_example_thing_unique_vm")
        self.assertEqual(tuple(by_vm.fields), ("virtual_machine", "name"))

    def test_base_is_abstract_with_both_host_links(self) -> None:
        self.assertTrue(HostScopedModel._meta.abstract)
        self.assertLessEqual({"device", "virtual_machine"}, {f.name for f in HostScopedModel._meta.fields})
