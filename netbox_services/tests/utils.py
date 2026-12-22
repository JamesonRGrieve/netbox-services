# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared test helpers (real objects, no mocks). ``make_vm`` builds a core virtualization VM via an
idempotent ClusterType/Cluster (the same pattern as netbox-guests); ``make_catalog`` /
``make_instance`` build the plugin's own rows. A ``dcim.Device`` parent uses the framework's
``create_test_device``. ``make_role`` / ``make_assignment`` build the host-role layer."""

from __future__ import annotations

from typing import Any

from django.db.models import Model
from ipam.models import Service
from virtualization.models import Cluster, ClusterType, VirtualMachine

from ..models import (
    CatalogMcpServer,
    HostRole,
    HostRoleAssignment,
    McpServer,
    ServiceCatalog,
    ServiceInstance,
)


def make_vm(name: str, cluster_name: str = "core") -> VirtualMachine:
    ctype, _ = ClusterType.objects.get_or_create(name="PVE", slug="pve")
    cluster, _ = Cluster.objects.get_or_create(name=cluster_name, type=ctype)
    return VirtualMachine.objects.create(name=name, cluster=cluster)


def make_catalog(name: str, **kwargs: Any) -> ServiceCatalog:
    defaults: dict[str, Any] = {
        "display_name": name.title(),
        "default_port": 3000,
        "playbook": f"baremetal/install_{name}.yml",
    }
    defaults.update(kwargs)
    return ServiceCatalog.objects.create(name=name, **defaults)


def make_instance(
    catalog: ServiceCatalog, parent: Model | None = None, hostname: str = "host", **kwargs: Any
) -> ServiceInstance:
    parent = parent or make_vm(f"vm-{hostname}")
    return ServiceInstance.objects.create(catalog=catalog, parent=parent, hostname=hostname, **kwargs)


def make_role(name: str, **kwargs: Any) -> HostRole:
    defaults: dict[str, Any] = {"display_name": name.replace("_", " ").title()}
    defaults.update(kwargs)
    return HostRole.objects.create(name=name, **defaults)


def make_assignment(role: HostRole, target: Model | None = None, **kwargs: Any) -> HostRoleAssignment:
    target = target or make_vm(f"vm-{role.name}")
    return HostRoleAssignment.objects.create(role=role, target=target, **kwargs)


def make_catalog_mcp(catalog: ServiceCatalog, name: str = "netbox-mcp-server", **kwargs: Any) -> CatalogMcpServer:
    defaults: dict[str, Any] = {
        "source_type": "git",
        "source": "https://github.com/netboxlabs/netbox-mcp-server.git",
        "transport": "http",
        "capability": "read_only",
    }
    defaults.update(kwargs)
    return CatalogMcpServer.objects.create(catalog=catalog, name=name, **defaults)


def make_mcp_server(instance: ServiceInstance, catalog_mcp: CatalogMcpServer | None = None, **kwargs: Any) -> McpServer:
    catalog_mcp = catalog_mcp or make_catalog_mcp(instance.catalog)
    return McpServer.objects.create(service_instance=instance, catalog_mcp=catalog_mcp, **kwargs)


def make_ipam_service(name: str, parent: Model | None, protocol: str, port: int) -> Service:
    """A core ``ipam.Service`` with one port. NetBox 4.7 replaced its ``protocol`` and ``ports`` with
    ``port_mappings`` (``"tcp/3000"``) and refuses the old pair, so the shape follows the running NetBox."""
    if any(f.name == "port_mappings" for f in Service._meta.get_fields()):
        return Service.objects.create(name=name, parent=parent, port_mappings=[f"{protocol}/{port}"])
    return Service.objects.create(name=name, parent=parent, protocol=protocol, ports=[port])
