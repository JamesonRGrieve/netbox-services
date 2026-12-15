# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one host-scope base (N3, card 593): a row declared on exactly one host, a ``dcim.Device`` or a
``virtualization.VirtualMachine``. A plugin model that is scoped to a host and is not backed by a service instance
subclasses :class:`HostScopedModel` and takes its constraints from :func:`host_constraints`; a service-backed model
takes its host from ``ServiceInstance.parent`` instead (design rule 7), and :func:`check_service_host` rejects a row
whose own host fields disagree with that parent while those fields still exist.

This module imports no concrete model, so importing it never needs netbox_services' own tables.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.urls import reverse
from netbox.models import NetBoxModel


_HOST_FIELDS = {("dcim", "device"): "device", ("virtualization", "virtualmachine"): "virtual_machine"}


def check_service_host(service_instance: models.Model | None, device_id: int | None, vm_id: int | None) -> None:
    """A service-backed row's host is its service instance's parent (design rule 7). Raise when the row names another
    host; a row with no instance, or one naming no host, passes."""
    if service_instance is None or (device_id is None and vm_id is None):
        return
    ctype = getattr(service_instance, "parent_object_type", None)
    field = _HOST_FIELDS.get((ctype.app_label, ctype.model)) if ctype is not None else None
    parent_id: int | None = getattr(service_instance, "parent_object_id", None)
    if (field, parent_id) != (("device", device_id) if device_id is not None else ("virtual_machine", vm_id)):
        raise ValidationError({field or "service_instance": "The host must be the service instance's parent."})


def host_constraints(prefix: str, label: str, *fields: str) -> list[models.BaseConstraint]:
    """The exactly-one-host check plus a per-host unique constraint on ``fields``, named ``<prefix>_<label>_…``."""
    return [
        models.CheckConstraint(
            condition=(
                Q(device__isnull=False, virtual_machine__isnull=True)
                | Q(device__isnull=True, virtual_machine__isnull=False)
            ),
            name=f"{prefix}_{label}_one_host",
        ),
        models.UniqueConstraint(
            fields=["device", *fields],
            condition=Q(device__isnull=False),
            name=f"{prefix}_{label}_unique_device",
        ),
        models.UniqueConstraint(
            fields=["virtual_machine", *fields],
            condition=Q(virtual_machine__isnull=False),
            name=f"{prefix}_{label}_unique_vm",
        ),
    ]


class HostScopedModel(NetBoxModel):
    """Exactly one of ``device`` / ``virtual_machine`` names the host the row is declared on."""

    device = models.ForeignKey(
        "dcim.Device",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    virtual_machine = models.ForeignKey(
        "virtualization.VirtualMachine",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        abstract = True

    @property
    def host(self) -> models.Model | None:
        return self.device or self.virtual_machine

    def clean(self) -> None:
        super().clean()
        if bool(self.device_id) == bool(self.virtual_machine_id):
            raise ValidationError("Set exactly one of device or virtual machine.")

    def get_absolute_url(self) -> str:
        return reverse(f"plugins:{self._meta.app_label}:{self._meta.model_name}", args=[self.pk])
