# SPDX-License-Identifier: AGPL-3.0-or-later
"""SecretReference (N8) and the shared OpenBao-reference validator: model, REST API and filterset tests
against a real DB (no mocks)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Model
from django.db.utils import IntegrityError
from django.test import TestCase
from tenancy.models import Tenant
from utilities.testing import create_test_device

from ..filtersets import SecretReferenceFilterSet
from ..models import SecretReference
from ..validators import validate_openbao_ref
from .test_api import CRUDTestBase
from .utils import make_vm

if TYPE_CHECKING:
    from virtualization.models import VirtualMachine


class ValidateOpenBaoRefTest(TestCase):
    def test_accepts_paths_and_blank(self) -> None:
        for value in ("", "svc/app/admin", "prod/zephyrex/host/fw1"):
            validate_openbao_ref(value)

    def test_rejects_urls_literals_and_bare_words(self) -> None:
        for value in ("https://bao/v1/x", "root@host/x", "hunter2"):
            with self.assertRaises(ValidationError):
                validate_openbao_ref(value)


class SecretReferenceModelTest(TestCase):
    tenant: Tenant
    device: Any

    @classmethod
    def setUpTestData(cls) -> None:
        cls.device = create_test_device("sr-dev")
        cls.tenant = Tenant.objects.create(name="SR Tenant", slug="sr-tenant")

    def test_any_object_and_str(self) -> None:
        ref = SecretReference.objects.create(assigned_object=self.tenant, key="admin", path="tenant/sr/admin")
        ref.full_clean()
        self.assertEqual(str(ref), "SR Tenant: admin")
        self.assertEqual(ref.assigned_object, self.tenant)

    def test_rejects_inline_secret(self) -> None:
        with self.assertRaises(ValidationError):
            SecretReference(assigned_object=self.device, key="admin", path="hunter2").full_clean()

    def test_rejects_missing_object(self) -> None:
        ref = SecretReference(assigned_object=self.device, key="admin", path="dev/sr/admin")
        ref.assigned_object_id = 999999
        with self.assertRaises(ValidationError):
            ref.full_clean()

    def test_one_key_per_object(self) -> None:
        SecretReference.objects.create(assigned_object=self.device, key="ssh", path="dev/sr/ssh")
        SecretReference.objects.create(assigned_object=self.tenant, key="ssh", path="tenant/sr/ssh")
        with self.assertRaises(IntegrityError), transaction.atomic():
            SecretReference.objects.create(assigned_object=self.device, key="ssh", path="dev/sr/other")


class SecretReferenceAPITest(CRUDTestBase):
    create_data: ClassVar[Any]
    model: type[Model] = SecretReference
    brief_fields: ClassVar[Any] = ["display", "id", "key", "path", "url"]
    bulk_update_data: ClassVar[Any] = {"description": "bulk"}

    @classmethod
    def setUpTestData(cls) -> None:
        device = create_test_device("sr-api")
        for i in range(3):
            SecretReference.objects.create(assigned_object=device, key=f"k{i}", path=f"dev/sr-api/k{i}")
        vm = make_vm("sr-api-vm")
        cls.create_data = [
            {"assigned_object_type": "dcim.device", "assigned_object_id": device.pk, "key": "new", "path": "dev/x/new"},
            {
                "assigned_object_type": "virtualization.virtualmachine",
                "assigned_object_id": vm.pk,
                "key": "admin",
                "path": "vm/x/admin",
                "field": "password",
            },
            {
                "assigned_object_type": "virtualization.virtualmachine",
                "assigned_object_id": vm.pk,
                "key": "db",
                "path": "vm/x/db",
            },
        ]

    def test_rejects_inline_secret(self) -> None:
        self.add_permissions("netbox_services.add_secretreference")
        data = {**self.create_data[0], "key": "bad", "path": "hunter2"}
        response = self.client.post(self._get_list_url(), data, format="json", **self.header)
        self.assertEqual(response.status_code, 400)

    def test_assigned_object_is_rendered(self) -> None:
        self.add_permissions("netbox_services.view_secretreference")
        ref = SecretReference.objects.first()
        response = self.client.get(self._get_detail_url(ref), **self.header)
        self.assertEqual(response.json()["assigned_object"]["display"], "sr-api")


class SecretReferenceFilterSetTest(TestCase):
    vm: VirtualMachine
    tenant: Tenant
    device: Any

    @classmethod
    def setUpTestData(cls) -> None:
        cls.device = create_test_device("srf-dev")
        cls.vm = make_vm("srf-vm")
        cls.tenant = Tenant.objects.create(name="SRF", slug="srf")
        SecretReference.objects.create(assigned_object=cls.device, key="ssh", path="dev/srf/ssh")
        SecretReference.objects.create(assigned_object=cls.vm, key="admin", path="vm/srf/admin")
        SecretReference.objects.create(
            assigned_object=cls.tenant, key="api", path="tenant/srf/api", description="billing"
        )

    def _keys(self, params: dict[str, Any]) -> set[str]:
        return set(SecretReferenceFilterSet(params, SecretReference.objects.all()).qs.values_list("key", flat=True))

    def test_filters(self) -> None:
        self.assertEqual(self._keys({"device_id": [self.device.pk]}), {"ssh"})
        self.assertEqual(self._keys({"virtual_machine_id": [self.vm.pk]}), {"admin"})
        self.assertEqual(self._keys({"tenant_id": [self.tenant.pk]}), {"api"})
        self.assertEqual(self._keys({"assigned_object_type": "tenancy.tenant"}), {"api"})
        self.assertEqual(self._keys({"key": ["ssh"]}), {"ssh"})
        self.assertEqual(self._keys({"q": "billing"}), {"api"})
