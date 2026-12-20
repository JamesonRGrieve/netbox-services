# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Any

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns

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


class ServiceCatalogTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    ha_strategy = columns.ChoiceFieldColumn()
    requires_gpu = columns.BooleanColumn()
    external = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:servicecatalog_list")

    class Meta(NetBoxTable.Meta):
        model = ServiceCatalog
        fields = (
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
        default_columns = ("name", "display_name", "tier", "default_port", "ha_strategy")


class CatalogCredentialTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    cred_id = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogcredential_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogCredential
        fields = ("pk", "id", "catalog", "cred_id", "length", "deploy_var", "tags", "created", "last_updated")
        default_columns = ("catalog", "cred_id", "deploy_var")


class CatalogTokenTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogtoken_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogToken
        fields = ("pk", "id", "catalog", "name", "output_var", "tags", "created", "last_updated")
        default_columns = ("catalog", "name", "output_var")


class CatalogSecondaryPortTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    protocol = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogsecondaryport_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogSecondaryPort
        fields = ("pk", "id", "catalog", "port", "protocol", "name", "tags", "created", "last_updated")
        default_columns = ("catalog", "port", "protocol", "name")


class IntegrationCatalogTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    type = tables.Column(linkify=True)
    provider_scope = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:integrationcatalog_list")

    class Meta(NetBoxTable.Meta):
        model = IntegrationCatalog
        fields = (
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
        default_columns = ("catalog", "type", "requires_service", "provider_scope", "consumer_max")


class IntegrationCatalogParamTable(NetBoxTable):
    integration_catalog = tables.Column(linkify=True)
    key = tables.Column(linkify=True)
    value_type = columns.ChoiceFieldColumn()
    required = columns.BooleanColumn()
    secret = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:integrationcatalogparam_list")

    class Meta(NetBoxTable.Meta):
        model = IntegrationCatalogParam
        fields = (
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
        default_columns = ("integration_catalog", "key", "value_type", "required", "secret")


class IntegrationParamTable(NetBoxTable):
    integration = tables.Column(linkify=True)
    key = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:integrationparam_list")

    class Meta(NetBoxTable.Meta):
        model = IntegrationParam
        fields = ("pk", "id", "integration", "key", "value", "tags", "created", "last_updated")
        default_columns = ("integration", "key", "value")


class CatalogConfigParamTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    key = tables.Column(linkify=True)
    value_type = columns.ChoiceFieldColumn()
    required = columns.BooleanColumn()
    secret = columns.BooleanColumn()
    mirror_mode = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogconfigparam_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogConfigParam
        fields = (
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
        default_columns = ("catalog", "key", "value_type", "required", "secret", "provider_attr")


class CatalogExtensionTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    kind = columns.ChoiceFieldColumn()
    required = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogextension_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogExtension
        fields = (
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
        default_columns = ("catalog", "kind", "name", "default_version", "required")


class CatalogTestStateTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    distro = columns.ChoiceFieldColumn()
    install = columns.BooleanColumn()
    init = columns.BooleanColumn()
    customize = columns.BooleanColumn()
    unlock = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogteststate_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogTestState
        fields = (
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
        default_columns = ("catalog", "distro", "install", "init", "customize", "unlock")


class CatalogTestIntegrationTable(NetBoxTable):
    test_state = tables.Column(linkify=True)
    passed = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogtestintegration_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogTestIntegration
        fields = ("pk", "id", "test_state", "provider_service", "passed", "tags", "created", "last_updated")
        default_columns = ("test_state", "provider_service", "passed")


class ServiceInstanceTable(NetBoxTable):
    catalog = tables.Column(linkify=True)
    hostname = tables.Column(linkify=True)
    parent = tables.Column(linkify=False, verbose_name="Parent")
    status = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:serviceinstance_list")

    class Meta(NetBoxTable.Meta):
        model = ServiceInstance
        fields = (
            "pk",
            "id",
            "catalog",
            "hostname",
            "parent",
            "status",
            "actual_memory",
            "actual_cores",
            "actual_disk",
            "tags",
            "created",
            "last_updated",
        )
        default_columns = ("catalog", "hostname", "parent", "status")


class InstanceOpenBaoPathTable(NetBoxTable):
    instance = tables.Column(linkify=True)
    key = tables.Column(linkify=True)
    vault = tables.Column(linkify=True)
    effective_vault = tables.Column(linkify=True, orderable=False, accessor="effective_vault")
    generator = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:instanceopenbaopath_list")

    class Meta(NetBoxTable.Meta):
        model = InstanceOpenBaoPath
        fields = (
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
        default_columns = ("instance", "key", "path", "field", "generator", "effective_vault")


class ServiceInstanceConfigValueTable(NetBoxTable):
    instance = tables.Column(linkify=True)
    param = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:serviceinstanceconfigvalue_list")

    class Meta(NetBoxTable.Meta):
        model = ServiceInstanceConfigValue
        fields = ("pk", "id", "instance", "param", "value", "tags", "created", "last_updated")
        default_columns = ("instance", "param", "value")


class ServiceInstanceExtensionTable(NetBoxTable):
    instance = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    kind = columns.ChoiceFieldColumn()
    install_tier = columns.ChoiceFieldColumn()
    enabled = columns.BooleanColumn()
    managed = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:serviceinstanceextension_list")

    class Meta(NetBoxTable.Meta):
        model = ServiceInstanceExtension
        fields = (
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
            "enabled",
            "managed",
            "tags",
            "created",
            "last_updated",
        )
        default_columns = ("instance", "kind", "name", "version", "enabled", "managed")


class IntegrationTable(NetBoxTable):
    consumer = tables.Column(linkify=True)
    provider = tables.Column(linkify=True)
    type = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:integration_list")

    class Meta(NetBoxTable.Meta):
        model = Integration
        fields = ("pk", "id", "consumer", "type", "provider", "description", "tags", "created", "last_updated")
        default_columns = ("consumer", "type", "provider")


class HAMirrorTable(NetBoxTable):
    mirror = tables.Column(linkify=True)
    primary = tables.Column(linkify=True)
    active_node = columns.ChoiceFieldColumn()
    cloudflare_lb = columns.BooleanColumn()
    seeded = columns.BooleanColumn()
    mirror_serves_web = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:hamirror_list")

    class Meta(NetBoxTable.Meta):
        model = HAMirror
        fields = (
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
        default_columns = ("mirror", "primary", "active_node", "cloudflare_lb", "seeded", "mirror_serves_web")


class HAMirrorPolicyTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    enabled = columns.BooleanColumn()
    source_cluster = tables.Column(linkify=True)
    target_cluster = tables.Column(linkify=True)
    vlan = tables.Column(linkify=True)
    prefix: Any = tables.Column(linkify=True)
    catalogs = columns.ManyToManyColumn(linkify_item=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:hamirrorpolicy_list")

    class Meta(NetBoxTable.Meta):
        model = HAMirrorPolicy
        fields = (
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
        default_columns = ("name", "enabled", "source_cluster", "source_name_prefix", "target_cluster", "prefix")


class HostRoleTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    idempotent = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:hostrole_list")

    class Meta(NetBoxTable.Meta):
        model = HostRole
        fields = ("pk", "id", "name", "display_name", "playbook", "idempotent", "tags", "created", "last_updated")
        default_columns = ("name", "display_name", "playbook", "idempotent")


class RotationPolicyTable(NetBoxTable):
    instance = tables.Column(linkify=True)
    name: Any = tables.Column(linkify=True)
    secret_kind = columns.ChoiceFieldColumn()
    host_role = tables.Column(linkify=True)
    enabled = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:rotationpolicy_list")

    class Meta(NetBoxTable.Meta):
        model = RotationPolicy
        fields = (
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
        default_columns = ("instance", "name", "secret_kind", "next_due_at", "host_role", "enabled")


class HostRoleParamTable(NetBoxTable):
    role = tables.Column(linkify=True)
    key = tables.Column(linkify=True)
    value_type = columns.ChoiceFieldColumn()
    required = columns.BooleanColumn()
    secret = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:hostroleparam_list")

    class Meta(NetBoxTable.Meta):
        model = HostRoleParam
        fields = (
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
        default_columns = ("role", "key", "value_type", "required", "secret")


class HostRoleAssignmentTable(NetBoxTable):
    role = tables.Column(linkify=True)
    target = tables.Column(linkify=False, verbose_name="Target")
    enabled = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:hostroleassignment_list")

    class Meta(NetBoxTable.Meta):
        model = HostRoleAssignment
        fields = ("pk", "id", "role", "target", "order", "enabled", "tags", "created", "last_updated")
        default_columns = ("role", "target", "order", "enabled")


class HostRoleAssignmentVarTable(NetBoxTable):
    assignment = tables.Column(linkify=True)
    param = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:hostroleassignmentvar_list")

    class Meta(NetBoxTable.Meta):
        model = HostRoleAssignmentVar
        fields = ("pk", "id", "assignment", "param", "value", "tags", "created", "last_updated")
        default_columns = ("assignment", "param", "value")


class CatalogMcpServerTable(NetBoxTable):
    name: Any = tables.Column(linkify=True)
    catalog = tables.Column(linkify=True)
    transport = columns.ChoiceFieldColumn()
    capability = columns.ChoiceFieldColumn()
    source_type = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogmcpserver_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogMcpServer
        fields = (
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
        default_columns = ("catalog", "name", "transport", "capability", "default_version")


class CatalogMcpServerParamTable(NetBoxTable):
    key = tables.Column(linkify=True)
    catalog_mcp = tables.Column(linkify=True)
    value_type = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_services:catalogmcpserverparam_list")

    class Meta(NetBoxTable.Meta):
        model = CatalogMcpServerParam
        fields = (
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
        default_columns = ("catalog_mcp", "key", "value_type", "required", "default")


class McpServerTable(NetBoxTable):
    catalog_mcp = tables.Column(linkify=True)
    service_instance = tables.Column(linkify=True)
    status = columns.ChoiceFieldColumn()
    capability = tables.Column(accessor="catalog_mcp__capability", verbose_name="Capability")
    tags = columns.TagColumn(url_name="plugins:netbox_services:mcpserver_list")

    class Meta(NetBoxTable.Meta):
        model = McpServer
        fields = (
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
        default_columns = ("service_instance", "catalog_mcp", "capability", "status", "autostart")


class McpServerParamTable(NetBoxTable):
    key = tables.Column(linkify=True)
    mcp_server = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:mcpserverparam_list")

    class Meta(NetBoxTable.Meta):
        model = McpServerParam
        fields = ("pk", "id", "mcp_server", "key", "value", "tags", "created", "last_updated")
        default_columns = ("mcp_server", "key", "value")


from .models import SecretReference


class SecretReferenceTable(NetBoxTable):
    assigned_object = tables.Column(linkify=True, orderable=False, verbose_name="Object")
    key = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_services:secretreference_list")

    class Meta(NetBoxTable.Meta):
        model = SecretReference
        fields = (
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
        default_columns = ("assigned_object", "key", "path", "field")
