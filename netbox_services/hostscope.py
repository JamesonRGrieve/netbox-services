# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one host-scope base (N3, card 593): a row declared on exactly one host, a ``dcim.Device`` or a
``virtualization.VirtualMachine``. A plugin model that is scoped to a host and is not backed by a service instance
subclasses :class:`HostScopedModel` and takes its constraints from :func:`host_constraints`; a service-backed model
takes its host from ``ServiceInstance.parent`` instead (design rule 7), and :func:`check_service_host` rejects a row
whose own host fields disagree with that parent while those fields still exist.

This module imports no concrete model, so importing it never needs netbox_services' own tables. Django ships no type
stubs here, so the ``*_id`` attributes Django adds at runtime and ``_meta`` are read through ``getattr`` and typed once.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel

_HOST_FIELDS = {("dcim", "device"): "device", ("virtualization", "virtualmachine"): "virtual_machine"}
_DEVICE_ID, _VM_ID, _INSTANCE, _META = "device_id", "virtual_machine_id", "service_instance", "_meta"


def _host_ids(row: models.Model) -> tuple[int | None, int | None]:
    """A row's ``(device_id, virtual_machine_id)``."""
    device_id: int | None = getattr(row, _DEVICE_ID, None)
    vm_id: int | None = getattr(row, _VM_ID, None)
    return device_id, vm_id


def check_service_host(row: models.Model) -> None:
    """A service-backed row's host is its ``service_instance``'s parent (design rule 7): :func:`check_host_ids` on the
    row's own instance and host links."""
    check_host_ids(getattr(row, _INSTANCE, None), *_host_ids(row))


def check_host_ids(service_instance: object, device_id: int | None, vm_id: int | None) -> None:
    """Raise when ``(device_id, vm_id)`` names a host other than ``service_instance``'s parent; no instance, or no
    host named, passes."""
    instance: Any = service_instance
    if instance is None or (device_id is None and vm_id is None):
        return
    ctype: Any = instance.parent_object_type
    field = _HOST_FIELDS.get((str(ctype.app_label), str(ctype.model))) if ctype is not None else None
    parent_id: int | None = instance.parent_object_id
    if (field, parent_id) != (("device", device_id) if device_id is not None else ("virtual_machine", vm_id)):
        raise ValidationError({field or _INSTANCE: "The host must be the service instance's parent."})


def host_constraints(prefix: str, label: str, *fields: str) -> list[models.BaseConstraint]:
    """The exactly-one-host check plus a per-host unique constraint on ``fields``, named ``<prefix>_<label>_…``."""
    return [
        models.CheckConstraint(
            condition=(
                models.Q(device__isnull=False, virtual_machine__isnull=True)
                | models.Q(device__isnull=True, virtual_machine__isnull=False)
            ),
            name=f"{prefix}_{label}_one_host",
        ),
        models.UniqueConstraint(
            fields=["device", *fields],
            condition=models.Q(device__isnull=False),
            name=f"{prefix}_{label}_unique_device",
        ),
        models.UniqueConstraint(
            fields=["virtual_machine", *fields],
            condition=models.Q(virtual_machine__isnull=False),
            name=f"{prefix}_{label}_unique_vm",
        ),
    ]


class HostScopedModel(NetBoxModel):
    """Exactly one of ``device`` / ``virtual_machine`` names the host the row is declared on."""

    device: models.ForeignKey[Any | None] = models.ForeignKey(
        "dcim.Device",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    virtual_machine: models.ForeignKey[Any | None] = models.ForeignKey(
        "virtualization.VirtualMachine",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta(NetBoxModel.Meta):
        abstract = True

    @property
    def host(self) -> models.Model | None:
        device: models.Model | None = getattr(self, "device", None)
        return device or getattr(self, "virtual_machine", None)

    def clean(self) -> None:
        super().clean()
        device_id, vm_id = _host_ids(self)
        if bool(device_id) == bool(vm_id):
            raise ValidationError("Set exactly one of device or virtual machine.")

    def get_absolute_url(self) -> str:
        meta: Any = getattr(type(self), _META)
        return reverse(f"plugins:{meta.app_label}:{meta.model_name}", args=[self.pk])
