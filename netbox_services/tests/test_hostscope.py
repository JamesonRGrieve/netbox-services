# SPDX-License-Identifier: AGPL-3.0-or-later
"""The shared host-scope base (N3): its constraints and its abstract model. Concrete subclasses (netbox-host,
netbox-meshcore, netbox-reticulum) test the behaviour against their own tables."""

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db.models import CheckConstraint, UniqueConstraint
from django.test import SimpleTestCase, TestCase
from virtualization.models import VirtualMachine

from netbox_services.hostscope import HostScopedModel, check_service_host, host_constraints
from netbox_services.models import ServiceInstance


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


class CheckServiceHostTest(TestCase):
    """Design rule 7: a service-backed row's host is its instance's parent."""

    def test_matching_parent_passes_and_others_raise(self) -> None:
        vm_type = ContentType.objects.get_for_model(VirtualMachine)
        instance = ServiceInstance(parent_object_type=vm_type, parent_object_id=7)
        check_service_host(instance, None, 7)
        check_service_host(instance, None, None)
        check_service_host(None, 3, None)
        with self.assertRaises(ValidationError):
            check_service_host(instance, None, 8)
        with self.assertRaises(ValidationError):
            check_service_host(instance, 7, None)

    def test_an_external_instance_has_no_host(self) -> None:
        with self.assertRaises(ValidationError):
            check_service_host(ServiceInstance(), None, 7)
