# SPDX-License-Identifier: AGPL-3.0-or-later
"""ORM hooks, connected in :meth:`NetBoxServicesConfig.ready`.

* ``pre_save`` backstop for Integration cardinality: ``Integration.clean()`` covers the form/serializer
  write paths; this catches direct ORM / seeder / migration writes that bypass ``clean()``.
* HA mirror derivation: a committed change to a guest, its guest profile, one of its service instances
  or one of their config values or OpenBao pointers re-derives that guest's mirror
  (``ha_derive.derive_for_vm``) once the transaction commits. A change to a mirror re-runs nothing,
  because no policy matches it.
"""

from __future__ import annotations

from typing import Any

from django.apps import apps
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from virtualization.models import VirtualMachine

from .ha_derive import derive_for_vm
from .models import (
    InstanceOpenBaoPath,
    Integration,
    ServiceInstance,
    ServiceInstanceConfigValue,
    validate_integration_cardinality,
)
from .orm import get_model


@receiver(pre_save, sender=Integration)
def _enforce_integration_cardinality(sender: object, instance: Any, **kwargs: object) -> None:
    del sender
    validate_integration_cardinality(instance)


def _derive_after_commit(vm_id: int | None) -> None:
    if vm_id is not None:
        transaction.on_commit(lambda: derive_for_vm(vm_id))


def _instance_vm_id(instance: ServiceInstance) -> int | None:
    parent_type = instance.parent_object_type
    if parent_type is not None and parent_type.model_class() is VirtualMachine:
        return instance.parent_object_id
    return None


@receiver(post_save, sender=VirtualMachine)
def _vm_saved(sender: object, instance: Any, **kwargs: object) -> None:
    del sender
    _derive_after_commit(instance.pk)


@receiver(post_save, sender=ServiceInstance)
def _instance_saved(sender: object, instance: Any, **kwargs: object) -> None:
    del sender
    _derive_after_commit(_instance_vm_id(instance))


@receiver(post_save, sender=ServiceInstanceConfigValue)
@receiver(post_delete, sender=ServiceInstanceConfigValue)
@receiver(post_save, sender=InstanceOpenBaoPath)
@receiver(post_delete, sender=InstanceOpenBaoPath)
def _instance_row_changed(sender: object, instance: Any, **kwargs: object) -> None:
    del sender
    parent = ServiceInstance.objects.filter(pk=instance.instance_id).first()
    _derive_after_commit(_instance_vm_id(parent) if parent else None)


def connect_guest_profile() -> None:
    """GuestProfile belongs to netbox-guests, so its hook connects only when that plugin is installed."""
    if apps.is_installed("netbox_guests"):
        post_save.connect(
            _profile_saved,
            sender=get_model("netbox_guests", "GuestProfile"),
            dispatch_uid="netbox_services_ha_profile",
        )


def _profile_saved(sender: object, instance: Any, **kwargs: object) -> None:
    del sender
    _derive_after_commit(instance.virtual_machine_id)
