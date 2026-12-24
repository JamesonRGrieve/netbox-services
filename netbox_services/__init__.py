# SPDX-License-Identifier: AGPL-3.0-or-later
"""netbox-services: NetBox as the source of truth for application **install-data + service
integrations**. The catalog layer (``ServiceCatalog`` + children) is the upstream that
``about.json`` is generated *from*; the instance layer (``ServiceInstance`` + ``Integration``
+ ``HAMirror``) models deployed apps, their instance-to-instance integration edges with
cardinality, and HA mirror pairings — the data the ``tofu-services`` provider reads and the
Semaphore reconciler acts on. ``RotationPolicy`` records secret-rotation intent, OpenBao
references, atomic host roles, and consumer fan-out without ever storing secret values.

**Secret policy:** credential and provides-token *references* only (``InstanceOpenBaoPath`` keys
an OpenBao path); secret values never live here. **No config_context, no CustomField data-blob** —
every attribute is a real typed column or a child row, mirroring the sibling
``netbox-system-services`` / ``netbox-guests`` discipline.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

from django.utils.translation import gettext_lazy as _
from netbox.plugins import PluginConfig

__version__ = "0.0.2"


class NetBoxServicesConfig(PluginConfig):
    name = "netbox_services"
    verbose_name = "NetBox Services"
    description = "Native SoT for application install-data + service integrations (catalog, instances, edges, HA)"
    version = __version__
    author = "Jameson"
    base_url = "services"
    min_version = "4.6.0"
    max_version = "4.7.99"
    default_settings: Mapping[str, str] = MappingProxyType({"notice_group": "Operations"})
    # What the "Waiting for me" tile (dashboard.py) counts for this plugin.
    waiting: tuple[tuple[object, str, dict[str, str]], ...] = (
        (_("Secret rotations overdue"), "netbox_services.rotationpolicy", {"overdue": "true"}),
    )

    def ready(self) -> None:
        super().ready()
        from . import dashboard, jobs, signals  # the tile; the daily rotation notice; the cardinality and HA hooks

        dashboard.register()
        jobs.register_event_types()
        signals.connect_guest_profile()


config = NetBoxServicesConfig
