from __future__ import annotations

# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import TYPE_CHECKING, Any

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns
from tenancy.tables import ContactsColumnMixin, TenancyColumnsMixin

from .models import (
    CatalogConfigParam,
    CatalogCredential,
    CatalogExtension,
    CatalogMcpServer,
    CatalogMcpServerParam,
    CatalogSecondaryPort,
    CatalogTestIntegration,
    CatalogTestState,
    CatalogToken,
    HAMirror,
    HAMirrorPolicy,
    HostRole,
    HostRoleAssignment,
    HostRoleAssignmentVar,
    HostRoleParam,
    InstanceOpenBaoPath,
    Integration,
    IntegrationCatalog,
    IntegrationCatalogParam,
    IntegrationParam,
    McpServer,
    McpServerParam,
    RotationPolicy,
    ServiceCatalog,
    ServiceInstance,
    ServiceInstanceConfigValue,
    ServiceInstanceExtension,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.db.models import Model

# What a list column treats as empty: an empty list shows the "—" placeholder, not a blank cell.
NO_ITEMS = (None, "", list[str]())


class ServiceCatalogTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    ha_strategy: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    requires_gpu: columns.BooleanColumn = columns.BooleanColumn()
    external: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:servicecatalog_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = ServiceCatalog
        fields: Sequence[str] = (
            "pk",
            "id",
            "name",
            "display_name",
            "tier",
            "default_port",
            "requires_gpu",
            "external",
            "database_type",
            "ha_strategy",
            "ingress_haproxy_backup",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("name", "display_name", "tier", "default_port", "ha_strategy")


class CatalogCredentialTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    cred_id: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogcredential_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogCredential
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "cred_id",
            "length",
            "deploy_var",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "cred_id", "deploy_var")


class CatalogTokenTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogtoken_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogToken
        fields: Sequence[str] = ("pk", "id", "catalog", "name", "output_var", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("catalog", "name", "output_var")


class CatalogSecondaryPortTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    protocol: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogsecondaryport_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogSecondaryPort
        fields: Sequence[str] = ("pk", "id", "catalog", "port", "protocol", "name", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("id", "catalog", "port", "protocol", "name")


class IntegrationCatalogTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    type: tables.Column = tables.Column(linkify=True)
    provider_scope: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:integrationcatalog_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = IntegrationCatalog
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "type",
            "requires_service",
            "provider_scope",
            "consumer_max",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "type", "requires_service", "provider_scope", "consumer_max")


class IntegrationCatalogParamTable(NetBoxTable):
    integration_catalog: tables.Column = tables.Column(linkify=True)
    key: tables.Column = tables.Column(linkify=True)
    value_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    required: columns.BooleanColumn = columns.BooleanColumn()
    secret: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:integrationcatalogparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = IntegrationCatalogParam
        fields: Sequence[str] = (
            "pk",
            "id",
            "integration_catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("integration_catalog", "key", "value_type", "required", "secret")


class IntegrationParamTable(NetBoxTable):
    integration: tables.Column = tables.Column(linkify=True)
    key: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:integrationparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = IntegrationParam
        fields: Sequence[str] = ("pk", "id", "integration", "key", "value", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("integration", "key", "value")


class CatalogConfigParamTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    key: tables.Column = tables.Column(linkify=True)
    value_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    required: columns.BooleanColumn = columns.BooleanColumn()
    secret: columns.BooleanColumn = columns.BooleanColumn()
    mirror_mode: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogconfigparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogConfigParam
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "provider_attr",
            "description",
            "mirror_mode",
            "mirror_value",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "key", "value_type", "required", "secret", "provider_attr")


class CatalogExtensionTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    kind: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    required: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogextension_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogExtension
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "kind",
            "name",
            "default_version",
            "required",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "kind", "name", "default_version", "required")


class CatalogTestStateTable(NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    distro: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    install: columns.BooleanColumn = columns.BooleanColumn()
    init: columns.BooleanColumn = columns.BooleanColumn()
    customize: columns.BooleanColumn = columns.BooleanColumn()
    unlock: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogteststate_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogTestState
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "distro",
            "install",
            "init",
            "customize",
            "unlock",
            "peak_memory_mb",
            "install_duration_s",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "catalog", "distro", "install", "init", "customize", "unlock")


class CatalogTestIntegrationTable(NetBoxTable):
    test_state: tables.Column = tables.Column(linkify=True)
    passed: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogtestintegration_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogTestIntegration
        fields: Sequence[str] = (
            "pk",
            "id",
            "test_state",
            "provider_service",
            "passed",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "test_state", "provider_service", "passed")


class ServiceInstanceTable(TenancyColumnsMixin, ContactsColumnMixin, NetBoxTable):
    catalog: tables.Column = tables.Column(linkify=True)
    owner: tables.Column = tables.Column(linkify=True)
    hostname: tables.Column = tables.Column(linkify=True)
    parent: tables.Column = tables.Column(linkify=False, verbose_name="Parent")
    status: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    maintenance_window: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:serviceinstance_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = ServiceInstance
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "hostname",
            "parent",
            "status",
            "actual_memory",
            "actual_cores",
            "actual_disk",
            "maintenance_window",
            "tenant",
            "tenant_group",
            "owner",
            "contacts",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "hostname", "parent", "status", "tenant", "owner")


class InstanceOpenBaoPathTable(NetBoxTable):
    instance: tables.Column = tables.Column(linkify=True)
    key: tables.Column = tables.Column(linkify=True)
    vault: tables.Column = tables.Column(linkify=True)
    effective_vault: tables.Column = tables.Column(linkify=True, orderable=False, accessor="effective_vault")
    generator: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:instanceopenbaopath_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = InstanceOpenBaoPath
        fields: Sequence[str] = (
            "pk",
            "id",
            "instance",
            "key",
            "path",
            "field",
            "generator",
            "vault",
            "effective_vault",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("instance", "key", "path", "field", "generator", "effective_vault")


class ServiceInstanceConfigValueTable(NetBoxTable):
    instance: tables.Column = tables.Column(linkify=True)
    param: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:serviceinstanceconfigvalue_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = ServiceInstanceConfigValue
        fields: Sequence[str] = ("pk", "id", "instance", "param", "value", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("id", "instance", "param", "value")


class ServiceInstanceExtensionTable(NetBoxTable):
    instance: tables.Column = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    kind: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    install_tier: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    moves_together: columns.BooleanColumn = columns.BooleanColumn()
    required_asset_keys: columns.ArrayColumn = columns.ArrayColumn(empty_values=NO_ITEMS)
    enabled: columns.BooleanColumn = columns.BooleanColumn()
    managed: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:serviceinstanceextension_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = ServiceInstanceExtension
        fields: Sequence[str] = (
            "pk",
            "id",
            "instance",
            "kind",
            "name",
            "version",
            "source_url",
            "branch",
            "module",
            "position",
            "install_tier",
            "moves_together",
            "required_asset_keys",
            "enabled",
            "managed",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("instance", "kind", "name", "version", "enabled", "managed")


class IntegrationTable(NetBoxTable):
    consumer: tables.Column = tables.Column(linkify=True)
    provider: tables.Column = tables.Column(linkify=True)
    type: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:integration_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = Integration
        fields: Sequence[str] = (
            "pk",
            "id",
            "consumer",
            "type",
            "provider",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("consumer", "type", "provider")


class HAMirrorTable(NetBoxTable):
    mirror: tables.Column = tables.Column(linkify=True)
    primary: tables.Column = tables.Column(linkify=True)
    active_node: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    cloudflare_lb: columns.BooleanColumn = columns.BooleanColumn()
    seeded: columns.BooleanColumn = columns.BooleanColumn()
    mirror_serves_web: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hamirror_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HAMirror
        fields: Sequence[str] = (
            "pk",
            "id",
            "mirror",
            "primary",
            "active_node",
            "cloudflare_lb",
            "seeded",
            "mirror_serves_web",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "id",
            "mirror",
            "primary",
            "active_node",
            "cloudflare_lb",
            "seeded",
            "mirror_serves_web",
        )


class HAMirrorPolicyTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    enabled: columns.BooleanColumn = columns.BooleanColumn()
    source_cluster: tables.Column = tables.Column(linkify=True)
    target_cluster: tables.Column = tables.Column(linkify=True)
    vlan: tables.Column = tables.Column(linkify=True)
    prefix: Any = tables.Column(linkify=True)
    catalogs: columns.ManyToManyColumn = columns.ManyToManyColumn(linkify_item=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hamirrorpolicy_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HAMirrorPolicy
        fields: Sequence[str] = (
            "pk",
            "id",
            "name",
            "enabled",
            "source_cluster",
            "source_name_prefix",
            "mirror_name_prefix",
            "vmid_offset",
            "target_cluster",
            "target_device",
            "interface_name",
            "vlan",
            "prefix",
            "gateway",
            "catalogs",
            "replication_name_prefix",
            "replication_semi_sync",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "name",
            "enabled",
            "source_cluster",
            "source_name_prefix",
            "target_cluster",
            "prefix",
        )


class HostRoleTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    idempotent: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hostrole_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HostRole
        fields: Sequence[str] = (
            "pk",
            "id",
            "name",
            "display_name",
            "playbook",
            "idempotent",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("name", "display_name", "playbook", "idempotent")


class RotationPolicyTable(NetBoxTable):
    instance: tables.Column = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    secret_kind: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    host_role: tables.Column = tables.Column(linkify=True)
    enabled: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:rotationpolicy_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = RotationPolicy
        fields: Sequence[str] = (
            "pk",
            "id",
            "instance",
            "name",
            "secret_kind",
            "cadence_days",
            "next_due_at",
            "trigger_version",
            "host_role",
            "enabled",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("instance", "name", "secret_kind", "next_due_at", "host_role", "enabled")


class HostRoleParamTable(NetBoxTable):
    role: tables.Column = tables.Column(linkify=True)
    key: tables.Column = tables.Column(linkify=True)
    value_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    required: columns.BooleanColumn = columns.BooleanColumn()
    secret: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hostroleparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HostRoleParam
        fields: Sequence[str] = (
            "pk",
            "id",
            "role",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("role", "key", "value_type", "required", "secret")


class HostRoleAssignmentTable(NetBoxTable):
    role: tables.Column = tables.Column(linkify=True)
    target: tables.Column = tables.Column(linkify=False, verbose_name="Target")
    enabled: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hostroleassignment_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HostRoleAssignment
        fields: Sequence[str] = ("pk", "id", "role", "target", "order", "enabled", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("id", "role", "target", "order", "enabled")


class HostRoleAssignmentVarTable(NetBoxTable):
    assignment: tables.Column = tables.Column(linkify=True)
    param: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:hostroleassignmentvar_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = HostRoleAssignmentVar
        fields: Sequence[str] = ("pk", "id", "assignment", "param", "value", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("id", "assignment", "param", "value")


class CatalogMcpServerTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    catalog: tables.Column = tables.Column(linkify=True)
    transport: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    capability: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    source_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogmcpserver_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogMcpServer
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog",
            "name",
            "source_type",
            "source",
            "default_version",
            "transport",
            "default_port",
            "capability",
            "upstream_url",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog", "name", "transport", "capability", "default_version")


class CatalogMcpServerParamTable(NetBoxTable):
    key: tables.Column = tables.Column(linkify=True)
    catalog_mcp: tables.Column = tables.Column(linkify=True)
    value_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:catalogmcpserverparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = CatalogMcpServerParam
        fields: Sequence[str] = (
            "pk",
            "id",
            "catalog_mcp",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("catalog_mcp", "key", "value_type", "required", "default")


class McpServerTable(NetBoxTable):
    catalog_mcp: tables.Column = tables.Column(linkify=True)
    service_instance: tables.Column = tables.Column(linkify=True)
    status: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    capability: tables.Column = tables.Column(accessor="catalog_mcp__capability", verbose_name="Capability")
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:mcpserver_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = McpServer
        fields: Sequence[str] = (
            "pk",
            "id",
            "service_instance",
            "catalog_mcp",
            "version",
            "transport",
            "capability",
            "status",
            "bind_address",
            "token_key",
            "auth_token_key",
            "autostart",
            "managed",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "service_instance", "catalog_mcp", "capability", "status", "autostart")


class McpServerParamTable(NetBoxTable):
    key: tables.Column = tables.Column(linkify=True)
    mcp_server: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:mcpserverparam_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = McpServerParam
        fields: Sequence[str] = ("pk", "id", "mcp_server", "key", "value", "tags", "created", "last_updated")
        default_columns: Sequence[str] = ("mcp_server", "key", "value")


from .models import SecretReference


class SecretReferenceTable(NetBoxTable):
    assigned_object: tables.Column = tables.Column(linkify=True, orderable=False, verbose_name="Object")
    key: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_services:secretreference_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = SecretReference
        fields: Sequence[str] = (
            "pk",
            "id",
            "assigned_object",
            "key",
            "path",
            "field",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("assigned_object", "key", "path", "field")
