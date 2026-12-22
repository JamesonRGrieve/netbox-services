# SPDX-License-Identifier: AGPL-3.0-or-later
"""A panel on device and VM pages: what runs there. Service instances, host roles and secret references
name their host through a generic link, so NetBox's own *Related objects* panel can't list them."""

from __future__ import annotations

from typing import Any, ClassVar

from django.contrib.contenttypes.models import ContentType
from netbox.plugins import PluginTemplateExtension

from .models import HostRoleAssignment, SecretReference, ServiceInstance

HOST_PANEL = "netbox_services/inc/host_panel.html"


class HostPanel(PluginTemplateExtension):
    models: ClassVar[Any] = ["dcim.device", "virtualization.virtualmachine"]

    def right_page(self) -> str:
        host: Any = self.context["object"]
        user: Any = self.context["request"].user
        kind = ContentType.objects.get_for_model(host)
        return self.render(
            HOST_PANEL,
            extra_context={
                "host_filter": "device_id" if host._meta.model_name == "device" else "virtual_machine_id",
                "host_field": "device" if host._meta.model_name == "device" else "virtual_machine",
                "can_add_instance": user.has_perm("netbox_services.add_serviceinstance"),
                "instances": ServiceInstance.objects.restrict(user, "view")
                .filter(parent_object_type=kind, parent_object_id=host.pk)
                .select_related("catalog"),
                "roles": HostRoleAssignment.objects.restrict(user, "view")
                .filter(target_object_type=kind, target_object_id=host.pk)
                .select_related("role"),
                "secrets": SecretReference.objects.restrict(user, "view").filter(
                    assigned_object_type=kind, assigned_object_id=host.pk
                ),
            },
        )


template_extensions: list[type[PluginTemplateExtension]] = [HostPanel]
