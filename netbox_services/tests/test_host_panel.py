# SPDX-License-Identifier: AGPL-3.0-or-later
"""The "What runs here" panel on device and VM pages, and the host filters its links use, against a real
DB (no mocks). Service instances, host roles and secret references name their host through a generic
link, so without the panel no device or VM page shows them (gap G2 of the person-first audit)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from utilities.testing import TestCase, create_test_device

from ..filtersets import HostRoleAssignmentFilterSet, ServiceInstanceFilterSet
from ..models import HostRoleAssignment, SecretReference, ServiceInstance
from .utils import make_assignment, make_catalog, make_instance, make_role, make_vm

if TYPE_CHECKING:
    from virtualization.models import VirtualMachine

HOST_VIEW = ("dcim.view_device", "virtualization.view_virtualmachine")
PANEL_VIEW = (
    "netbox_services.view_serviceinstance",
    "netbox_services.view_hostroleassignment",
    "netbox_services.view_secretreference",
)


class _World(TestCase):
    vm: VirtualMachine
    device: Any

    @classmethod
    def setUpTestData(cls) -> None:
        catalog = make_catalog("panelapp", display_name="Panel App")
        cls.vm = make_vm("vm-panel")
        cls.device = create_test_device("dev-panel")
        make_instance(catalog, cls.vm, hostname="on-vm")
        make_instance(catalog, cls.device, hostname="on-device")
        make_assignment(make_role("web_tier", display_name="Web tier"), cls.vm)
        make_assignment(make_role("edge_tier", display_name="Edge tier"), cls.device)
        SecretReference.objects.create(assigned_object=cls.vm, key="admin", path="vm/panel/admin")


class HostFilterTest(_World):
    def test_instances_by_host_never_mix_a_device_and_a_vm(self) -> None:
        """The list's own parent filter ignored the parent's type; these filters match both."""
        instances = ServiceInstance.objects.all()
        by_vm = ServiceInstanceFilterSet({"virtual_machine_id": [self.vm.pk]}, instances).qs
        by_device = ServiceInstanceFilterSet({"device_id": [self.device.pk]}, instances).qs
        self.assertEqual(list(by_vm.values_list("hostname", flat=True)), ["on-vm"])
        self.assertEqual(list(by_device.values_list("hostname", flat=True)), ["on-device"])

    def test_host_roles_by_host(self) -> None:
        roles = HostRoleAssignment.objects.all()
        by_vm = HostRoleAssignmentFilterSet({"virtual_machine_id": [self.vm.pk]}, roles).qs
        by_device = HostRoleAssignmentFilterSet({"device_id": [self.device.pk]}, roles).qs
        self.assertEqual(list(by_vm.values_list("role__name", flat=True)), ["web_tier"])
        self.assertEqual(list(by_device.values_list("role__name", flat=True)), ["edge_tier"])


class HostPanelTest(_World):
    def _page(self, host: Any) -> str:
        return self.client.get(host.get_absolute_url()).content.decode()

    def test_vm_page_shows_what_runs_there_with_links(self) -> None:
        self.add_permissions(*HOST_VIEW, *PANEL_VIEW, "netbox_services.add_serviceinstance")
        body = self._page(self.vm)
        self.assertIn("What runs here", body)
        self.assertIn("Panel App (on-vm)", body)
        self.assertNotIn("on-device", body)
        self.assertIn("Web tier", body)
        self.assertIn(">admin<", body)
        self.assertIn(f"?virtual_machine_id={self.vm.pk}", body)
        self.assertIn(f"?virtual_machine={self.vm.pk}&", body)

    def test_device_page_says_what_is_missing(self) -> None:
        self.add_permissions(*HOST_VIEW, *PANEL_VIEW)
        body = self._page(self.device)
        self.assertIn("Panel App (on-device)", body)
        self.assertIn("Edge tier", body)
        self.assertIn("No secret reference.", body)
        self.assertIn(f"?device_id={self.device.pk}", body)
        self.assertNotIn("Add a service on this host", body, "no add button without the permission")

    def test_rows_follow_the_viewers_permissions(self) -> None:
        self.add_permissions(*HOST_VIEW)
        body = self._page(self.vm)
        self.assertIn("No service is declared on this host.", body)
        self.assertIn("No host role is assigned.", body)
        self.assertNotIn("Panel App", body)
