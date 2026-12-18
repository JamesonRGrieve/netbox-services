# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared test helpers (real objects, no mocks). ``make_vm`` builds a core virtualization VM via an
idempotent ClusterType/Cluster (the same pattern as netbox-guests); ``make_catalog`` /
``make_instance`` build the plugin's own rows. A ``dcim.Device`` parent uses the framework's
``create_test_device``. ``make_role`` / ``make_assignment`` build the host-role layer."""

from virtualization.models import Cluster, ClusterType, VirtualMachine

from ..models import (
    CatalogMcpServer,
    HostRole,
    HostRoleAssignment,
    McpServer,
    ServiceCatalog,
    ServiceInstance,
)


def make_vm(name, cluster_name="core"):
    ctype, _ = ClusterType.objects.get_or_create(name="PVE", slug="pve")
    cluster, _ = Cluster.objects.get_or_create(name=cluster_name, type=ctype)
    return VirtualMachine.objects.create(name=name, cluster=cluster)


def make_catalog(name, **kwargs):
    defaults = {
        "display_name": name.title(),
        "default_port": 3000,
        "playbook": f"baremetal/install_{name}.yml",
    }
    defaults.update(kwargs)
    return ServiceCatalog.objects.create(name=name, **defaults)


def make_instance(catalog, parent=None, hostname="host", **kwargs):
    parent = parent or make_vm(f"vm-{hostname}")
    return ServiceInstance.objects.create(catalog=catalog, parent=parent, hostname=hostname, **kwargs)


def make_role(name, **kwargs):
    defaults = {"display_name": name.replace("_", " ").title()}
    defaults.update(kwargs)
    return HostRole.objects.create(name=name, **defaults)


def make_assignment(role, target=None, **kwargs):
    target = target or make_vm(f"vm-{role.name}")
    return HostRoleAssignment.objects.create(role=role, target=target, **kwargs)


def make_catalog_mcp(catalog, name="netbox-mcp-server", **kwargs):
    defaults = {
        "source_type": "git",
        "source": "https://github.com/netboxlabs/netbox-mcp-server.git",
        "transport": "http",
        "capability": "read_only",
    }
    defaults.update(kwargs)
    return CatalogMcpServer.objects.create(catalog=catalog, name=name, **defaults)


def make_mcp_server(instance, catalog_mcp=None, **kwargs):
    catalog_mcp = catalog_mcp or make_catalog_mcp(instance.catalog)
    return McpServer.objects.create(service_instance=instance, catalog_mcp=catalog_mcp, **kwargs)
