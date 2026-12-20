# SPDX-License-Identifier: AGPL-3.0-or-later
"""The shared host-scope base (N3): its constraints and its abstract model. Concrete subclasses (netbox-host,
netbox-meshcore, netbox-reticulum) test the behaviour against their own tables; netbox-database, netbox-webserver and
netbox-wordpress test check_service_host against theirs."""

import unittest
from typing import Any

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from utilities.testing import create_test_device, create_test_virtualmachine
from virtualization.models import VirtualMachine

from netbox_services.hostscope import HostScopedModel, check_host_ids, host_constraints
from netbox_services.models import ServiceInstance
from netbox_services.orm import get_model

_META = "_meta"


class HostConstraintsTest(SimpleTestCase):
    def test_names_and_fields_follow_the_prefix_and_label(self) -> None:
        check, by_device, by_vm = host_constraints("netbox_example", "thing", "name")
        unique: list[Any] = [by_device, by_vm]
        self.assertEqual(check.name, "netbox_example_thing_one_host")
        self.assertEqual(
            [c.name for c in unique], ["netbox_example_thing_unique_device", "netbox_example_thing_unique_vm"]
        )
        self.assertEqual([tuple(c.fields) for c in unique], [("device", "name"), ("virtual_machine", "name")])

    def test_base_is_abstract_with_both_host_links(self) -> None:
        meta: Any = getattr(HostScopedModel, _META)
        self.assertTrue(meta.abstract)
        self.assertLessEqual({"device", "virtual_machine"}, {f.name for f in meta.fields})


class CheckServiceHostTest(TestCase):
    """Design rule 7: a service-backed row's host is its instance's parent."""

    def test_matching_parent_passes_and_others_raise(self) -> None:
        vm_type = ContentType.objects.get_for_model(VirtualMachine)
        instance = ServiceInstance(parent_object_type=vm_type, parent_object_id=7)
        check_host_ids(instance, None, 7)
        check_host_ids(instance, None, None)
        check_host_ids(None, 3, None)
        with self.assertRaises(ValidationError):
            check_host_ids(instance, None, 8)
        with self.assertRaises(ValidationError):
            check_host_ids(instance, 7, None)

    def test_an_external_instance_has_no_host(self) -> None:
        with self.assertRaises(ValidationError):
            check_host_ids(ServiceInstance(), None, 7)


@unittest.skipUnless(apps.is_installed("netbox_host"), "needs netbox-host installed")
class HostScopedModelTest(TestCase):
    """The base's own behaviour, through netbox-host's HostGroup."""

    def test_host_is_whichever_link_is_set_and_exactly_one_is_required(self) -> None:
        group = get_model("netbox_host", "HostGroup")
        device, vm = create_test_device("hsm-device"), create_test_virtualmachine("hsm-vm")
        on_device, on_vm = group(device=device, name="www"), group(virtual_machine=vm, name="www")
        for row, host in ((on_device, device), (on_vm, vm)):
            row.full_clean()
            self.assertEqual(row.host, host)
        for row in (group(name="www"), group(device=device, virtual_machine=vm, name="www")):
            with self.assertRaises(ValidationError):
                row.clean()

    def test_url_follows_the_concrete_model(self) -> None:
        row = get_model("netbox_host", "HostGroup").objects.create(device=create_test_device("hsm-url"), name="www")
        self.assertTrue(row.get_absolute_url().endswith(f"/{row.pk}/"))
