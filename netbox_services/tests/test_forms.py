# SPDX-License-Identifier: AGPL-3.0-or-later
"""The install-target forms: the host picked on the form becomes the row's parent / target, and a form that names
none (or both) of the choices is rejected with a form-level error. Real rows, no mocks."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from dcim.models import Device
from django.test import TestCase
from tenancy.models import Tenant
from utilities.testing import create_test_device
from virtualization.models import VirtualMachine

from ..forms import HostRoleAssignmentForm, SecretReferenceForm, ServiceInstanceForm
from ..models import SecretReference, ServiceCatalog
from .utils import make_assignment, make_catalog, make_instance, make_role, make_vm

if TYPE_CHECKING:
    from netbox_services.models import HostRole


class ServiceInstanceFormTest(TestCase):
    catalog: ServiceCatalog
    external: ServiceCatalog
    device: Device
    vm: VirtualMachine

    @classmethod
    def setUpTestData(cls) -> None:
        cls.catalog = make_catalog("form-app")
        cls.external = make_catalog("form-saas", external=True, default_port=None, playbook="")
        cls.device = create_test_device("form-dev")
        cls.vm = make_vm("form-vm")

    def form(self, **data: Any) -> ServiceInstanceForm:
        form = ServiceInstanceForm({"hostname": "form-host", "status": "active", **data})
        form.full_clean()
        return form

    def test_the_parent_of_an_existing_instance_is_preselected(self) -> None:
        on_device = ServiceInstanceForm(instance=make_instance(self.catalog, self.device, hostname="on-device"))
        self.assertEqual(on_device.fields["device"].initial, self.device.pk)
        self.assertIsNone(on_device.fields["virtual_machine"].initial)
        on_vm = ServiceInstanceForm(instance=make_instance(self.catalog, self.vm, hostname="on-vm"))
        self.assertEqual(on_vm.fields["virtual_machine"].initial, self.vm.pk)
        self.assertIsNone(on_vm.fields["device"].initial)

    def test_a_hosted_instance_takes_the_chosen_virtual_machine_as_parent(self) -> None:
        form = self.form(catalog=self.catalog.pk, virtual_machine=self.vm.pk)
        self.assertEqual(form.non_field_errors(), [])
        self.assertEqual(form.instance.parent, self.vm)

    def test_a_hosted_instance_takes_the_chosen_device_as_parent(self) -> None:
        form = self.form(catalog=self.catalog.pk, device=self.device.pk)
        self.assertEqual(form.non_field_errors(), [])
        self.assertEqual(form.instance.parent, self.device)

    def test_a_hosted_instance_needs_exactly_one_target(self) -> None:
        message = "Set exactly one install target: a device or a virtual machine."
        self.assertIn(message, self.form(catalog=self.catalog.pk).non_field_errors())
        both = self.form(catalog=self.catalog.pk, device=self.device.pk, virtual_machine=self.vm.pk)
        self.assertIn(message, both.non_field_errors())

    def test_an_error_on_a_shown_field_stays_on_it(self) -> None:
        form = self.form(catalog=self.external.pk, hostname="")
        self.assertEqual(form.non_field_errors(), [])
        self.assertIn("hostname", form.errors)

    def test_an_existing_instance_cannot_turn_external_and_keep_a_target(self) -> None:
        instance = make_instance(self.catalog, self.vm, hostname="turns-external")
        data = {"hostname": "x", "status": "active", "catalog": self.external.pk, "virtual_machine": self.vm.pk}
        form = ServiceInstanceForm(data, instance=instance)
        self.assertFalse(form.is_valid())
        self.assertIn(f"{self.external.name} is external: its instances have no parent.", form.non_field_errors())

    def test_an_external_instance_has_no_target(self) -> None:
        form = self.form(catalog=self.external.pk)
        self.assertEqual(form.non_field_errors(), [])
        self.assertIsNone(form.instance.parent_object_type_id)
        self.assertIsNone(form.instance.parent_object_id)
        rejected = self.form(catalog=self.external.pk, virtual_machine=self.vm.pk)
        self.assertIn(
            f"{self.external.name} is external: its instances have no install target.", rejected.non_field_errors()
        )


class HostRoleAssignmentFormTest(TestCase):
    role: HostRole
    vm: VirtualMachine
    device: Any

    @classmethod
    def setUpTestData(cls) -> None:
        cls.role = make_role("form_role")
        cls.device = create_test_device("form-role-dev")
        cls.vm = make_vm("form-role-vm")

    def form(self, **data: Any) -> HostRoleAssignmentForm:
        form = HostRoleAssignmentForm({"role": self.role.pk, "order": 10, "enabled": True, **data})
        form.full_clean()
        return form

    def test_the_target_of_an_existing_assignment_is_preselected(self) -> None:
        on_vm = HostRoleAssignmentForm(instance=make_assignment(self.role, self.vm))
        self.assertEqual(on_vm.fields["virtual_machine"].initial, self.vm.pk)
        self.assertIsNone(on_vm.fields["device"].initial)
        on_device = HostRoleAssignmentForm(instance=make_assignment(make_role("other_role"), self.device))
        self.assertEqual(on_device.fields["device"].initial, self.device.pk)
        self.assertIsNone(on_device.fields["virtual_machine"].initial)

    def test_the_chosen_host_becomes_the_target(self) -> None:
        on_vm = self.form(virtual_machine=self.vm.pk)
        self.assertEqual(on_vm.non_field_errors(), [])
        self.assertEqual(on_vm.instance.target, self.vm)
        on_device = self.form(device=self.device.pk)
        self.assertEqual(on_device.non_field_errors(), [])
        self.assertEqual(on_device.instance.target, self.device)

    def test_exactly_one_target_is_required(self) -> None:
        message = "Set exactly one target: a device or a virtual machine."
        self.assertIn(message, self.form().non_field_errors())
        self.assertIn(message, self.form(device=self.device.pk, virtual_machine=self.vm.pk).non_field_errors())


class SecretReferenceFormTest(TestCase):
    vm: VirtualMachine
    device: Any
    tenant: Tenant

    @classmethod
    def setUpTestData(cls) -> None:
        cls.tenant = Tenant.objects.create(name="Form Tenant", slug="form-tenant")
        cls.device = create_test_device("form-secret-dev")
        cls.vm = make_vm("form-secret-vm")

    def form(self, **data: Any) -> SecretReferenceForm:
        form = SecretReferenceForm({"key": "api", "path": "tenant/example/api", **data})
        form.full_clean()
        return form

    def test_the_object_of_an_existing_reference_is_preselected(self) -> None:
        ref = SecretReference.objects.create(assigned_object=self.tenant, key="api", path="tenant/example/api")
        form = SecretReferenceForm(instance=ref)
        self.assertEqual(form.fields["tenant"].initial, self.tenant.pk)
        for other in ("device", "virtual_machine", "service_instance"):
            self.assertIsNone(form.fields[other].initial)

    def test_the_chosen_object_becomes_the_assigned_object(self) -> None:
        for name, obj in (("tenant", self.tenant), ("device", self.device), ("virtual_machine", self.vm)):
            with self.subTest(target=name):
                form = self.form(**{name: obj.pk})
                self.assertEqual(form.non_field_errors(), [])
                self.assertEqual(form.instance.assigned_object, obj)

    def test_exactly_one_object_is_required(self) -> None:
        message = "Set exactly one object: a device, virtual machine, tenant or service instance."
        self.assertIn(message, self.form().non_field_errors())
        self.assertIn(message, self.form(tenant=self.tenant.pk, device=self.device.pk).non_field_errors())
