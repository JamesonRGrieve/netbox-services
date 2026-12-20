# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSets — drive both the REST API query params and the UI list filtering. FK filters are
declared explicitly (django-filter does not derive ``<fk>_id`` from a bare FK): ``<fk>_id`` by PK,
``<fk>`` by natural key."""

from __future__ import annotations

from typing import Any

import django_filters
from django.db.models import Q, QuerySet
from netbox.filtersets import NetBoxModelFilterSet
from virtualization.models import Cluster

from .choices import (
    DatabaseTypeChoices,
    DistroChoices,
    ExtensionInstallTierChoices,
    ExtensionKindChoices,
    HAActiveNodeChoices,
    HAStrategyChoices,
    InstanceOpenBaoPathGeneratorChoices,
    IntegrationParamValueTypeChoices,
    McpCapabilityChoices,
    McpSourceTypeChoices,
    McpTransportChoices,
    MirrorModeChoices,
    ProviderScopeChoices,
    ServiceInstanceStatusChoices,
)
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
from .orm import all_of


class _CatalogChildFilterMixin(NetBoxModelFilterSet):
    catalog_id = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog", queryset=all_of(ServiceCatalog), label="Catalog (ID)"
    )
    catalog = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog__name",
        to_field_name="name",
        queryset=all_of(ServiceCatalog),
        label="Catalog (name)",
    )

    class Meta:
        abstract = True


class _InstanceChildFilterMixin(NetBoxModelFilterSet):
    instance_id = django_filters.ModelMultipleChoiceFilter(
        field_name="instance", queryset=all_of(ServiceInstance), label="Instance (ID)"
    )

    class Meta:
        abstract = True


class _RoleChildFilterMixin(NetBoxModelFilterSet):
    role_id = django_filters.ModelMultipleChoiceFilter(
        field_name="role", queryset=all_of(HostRole), label="Host Role (ID)"
    )
    role = django_filters.ModelMultipleChoiceFilter(
        field_name="role__name",
        to_field_name="name",
        queryset=all_of(HostRole),
        label="Host Role (name)",
    )

    class Meta:
        abstract = True


class _AssignmentChildFilterMixin(NetBoxModelFilterSet):
    assignment_id = django_filters.ModelMultipleChoiceFilter(
        field_name="assignment", queryset=all_of(HostRoleAssignment), label="Assignment (ID)"
    )

    class Meta:
        abstract = True


class ServiceCatalogFilterSet(NetBoxModelFilterSet):
    database_type = django_filters.MultipleChoiceFilter(choices=DatabaseTypeChoices)
    ha_strategy = django_filters.MultipleChoiceFilter(choices=HAStrategyChoices)

    class Meta:
        model = ServiceCatalog
        fields = (
            "id",
            "name",
            "display_name",
            "tier",
            "requires_gpu",
            "external",
            "requires_database",
            "requires_cache",
        )

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(name__icontains=value) | Q(display_name__icontains=value) | Q(description__icontains=value)
        )


class CatalogCredentialFilterSet(_CatalogChildFilterMixin):
    class Meta:
        model = CatalogCredential
        fields = ("id", "cred_id", "deploy_var")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(cred_id__icontains=value) | Q(deploy_var__icontains=value))


class CatalogTokenFilterSet(_CatalogChildFilterMixin):
    class Meta:
        model = CatalogToken
        fields = ("id", "name", "output_var")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(output_var__icontains=value))


class CatalogSecondaryPortFilterSet(_CatalogChildFilterMixin):
    class Meta:
        model = CatalogSecondaryPort
        fields = ("id", "port", "protocol", "name")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value))


class IntegrationCatalogFilterSet(_CatalogChildFilterMixin):
    provider_scope = django_filters.MultipleChoiceFilter(choices=ProviderScopeChoices)

    class Meta:
        model = IntegrationCatalog
        fields = ("id", "type", "requires_service", "consumer_max")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(type__icontains=value) | Q(requires_service__icontains=value))


class IntegrationCatalogParamFilterSet(NetBoxModelFilterSet):
    integration_catalog_id = django_filters.ModelMultipleChoiceFilter(
        field_name="integration_catalog",
        queryset=all_of(IntegrationCatalog),
        label="Integration Catalog (ID)",
    )
    value_type = django_filters.MultipleChoiceFilter(choices=IntegrationParamValueTypeChoices)

    class Meta:
        model = IntegrationCatalogParam
        fields = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class CatalogConfigParamFilterSet(_CatalogChildFilterMixin):
    value_type = django_filters.MultipleChoiceFilter(choices=IntegrationParamValueTypeChoices)
    mirror_mode = django_filters.MultipleChoiceFilter(choices=MirrorModeChoices)

    class Meta:
        model = CatalogConfigParam
        fields = ("id", "key", "value_type", "required", "secret", "provider_attr", "mirror_mode")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(key__icontains=value) | Q(description__icontains=value) | Q(provider_attr__icontains=value)
        )


class CatalogExtensionFilterSet(_CatalogChildFilterMixin):
    kind = django_filters.MultipleChoiceFilter(choices=ExtensionKindChoices)

    class Meta:
        model = CatalogExtension
        fields = ("id", "kind", "name", "default_version", "required")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class CatalogTestStateFilterSet(_CatalogChildFilterMixin):
    distro = django_filters.MultipleChoiceFilter(choices=DistroChoices)

    class Meta:
        model = CatalogTestState
        fields = ("id", "install", "init", "customize", "unlock")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(catalog__name__icontains=value))


class CatalogTestIntegrationFilterSet(NetBoxModelFilterSet):
    test_state_id = django_filters.ModelMultipleChoiceFilter(
        field_name="test_state", queryset=all_of(CatalogTestState), label="Test State (ID)"
    )

    class Meta:
        model = CatalogTestIntegration
        fields = ("id", "provider_service", "passed")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(provider_service__icontains=value))


class ServiceInstanceFilterSet(NetBoxModelFilterSet):
    catalog_id = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog", queryset=all_of(ServiceCatalog), label="Catalog (ID)"
    )
    catalog = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog__name",
        to_field_name="name",
        queryset=all_of(ServiceCatalog),
        label="Catalog (name)",
    )
    status = django_filters.MultipleChoiceFilter(choices=ServiceInstanceStatusChoices)

    class Meta:
        model = ServiceInstance
        fields = ("id", "hostname", "parent_object_id")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(hostname__icontains=value) | Q(catalog__name__icontains=value))


class InstanceOpenBaoPathFilterSet(_InstanceChildFilterMixin):
    vault_id = django_filters.ModelMultipleChoiceFilter(
        field_name="vault", queryset=all_of(ServiceInstance), label="Vault (ID)"
    )
    generator = django_filters.MultipleChoiceFilter(choices=InstanceOpenBaoPathGeneratorChoices)

    class Meta:
        model = InstanceOpenBaoPath
        fields = ("id", "key", "path", "field", "generator")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(path__icontains=value))


class IntegrationFilterSet(NetBoxModelFilterSet):
    consumer_id = django_filters.ModelMultipleChoiceFilter(
        field_name="consumer", queryset=all_of(ServiceInstance), label="Consumer (ID)"
    )
    provider_id = django_filters.ModelMultipleChoiceFilter(
        field_name="provider", queryset=all_of(ServiceInstance), label="Provider (ID)"
    )

    class Meta:
        model = Integration
        fields = ("id", "type")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(type__icontains=value))


class IntegrationParamFilterSet(NetBoxModelFilterSet):
    integration_id = django_filters.ModelMultipleChoiceFilter(
        field_name="integration", queryset=all_of(Integration), label="Integration (ID)"
    )

    class Meta:
        model = IntegrationParam
        fields = ("id", "key", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(value__icontains=value))


class ServiceInstanceConfigValueFilterSet(_InstanceChildFilterMixin):
    param_id = django_filters.ModelMultipleChoiceFilter(
        field_name="param", queryset=all_of(CatalogConfigParam), label="Config Param (ID)"
    )

    class Meta:
        model = ServiceInstanceConfigValue
        fields = ("id", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(value__icontains=value) | Q(param__key__icontains=value))


class ServiceInstanceExtensionFilterSet(_InstanceChildFilterMixin):
    kind = django_filters.MultipleChoiceFilter(choices=ExtensionKindChoices)
    install_tier = django_filters.MultipleChoiceFilter(choices=ExtensionInstallTierChoices)

    class Meta:
        model = ServiceInstanceExtension
        fields = (
            "id",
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
        )

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(version__icontains=value) | Q(source_url__icontains=value))


class HAMirrorFilterSet(NetBoxModelFilterSet):
    mirror_id = django_filters.ModelMultipleChoiceFilter(
        field_name="mirror", queryset=all_of(ServiceInstance), label="Mirror (ID)"
    )
    primary_id = django_filters.ModelMultipleChoiceFilter(
        field_name="primary", queryset=all_of(ServiceInstance), label="Primary (ID)"
    )
    active_node = django_filters.MultipleChoiceFilter(choices=HAActiveNodeChoices)

    class Meta:
        model = HAMirror
        fields = ("id", "active_node", "cloudflare_lb", "seeded", "mirror_serves_web")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(mirror__hostname__icontains=value) | Q(primary__hostname__icontains=value))


class HAMirrorPolicyFilterSet(NetBoxModelFilterSet):
    source_cluster_id = django_filters.ModelMultipleChoiceFilter(
        field_name="source_cluster", queryset=all_of(Cluster), label="Source cluster (ID)"
    )
    target_cluster_id = django_filters.ModelMultipleChoiceFilter(
        field_name="target_cluster", queryset=all_of(Cluster), label="Target cluster (ID)"
    )

    class Meta:
        model = HAMirrorPolicy
        fields = ("id", "name", "enabled", "source_name_prefix", "mirror_name_prefix")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class HostRoleFilterSet(NetBoxModelFilterSet):
    class Meta:
        model = HostRole
        fields = ("id", "name", "display_name", "idempotent")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(name__icontains=value) | Q(display_name__icontains=value) | Q(description__icontains=value)
        )


class RotationPolicyFilterSet(_InstanceChildFilterMixin):
    host_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name="host_role", queryset=all_of(HostRole), label="Host Role (ID)"
    )
    consumer_id = django_filters.ModelMultipleChoiceFilter(
        field_name="consumers", queryset=all_of(ServiceInstance), label="Consumer (ID)"
    )

    class Meta:
        model = RotationPolicy
        fields = ("id", "name", "secret_kind", "enabled")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(name__icontains=value) | Q(secret_kind__icontains=value) | Q(openbao_path__icontains=value)
        ).distinct()


class HostRoleParamFilterSet(_RoleChildFilterMixin):
    value_type = django_filters.MultipleChoiceFilter(choices=IntegrationParamValueTypeChoices)

    class Meta:
        model = HostRoleParam
        fields = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class HostRoleAssignmentFilterSet(_RoleChildFilterMixin):
    class Meta:
        model = HostRoleAssignment
        fields = ("id", "target_object_id", "order", "enabled")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(role__name__icontains=value))


class HostRoleAssignmentVarFilterSet(_AssignmentChildFilterMixin):
    param_id = django_filters.ModelMultipleChoiceFilter(
        field_name="param", queryset=all_of(HostRoleParam), label="Param (ID)"
    )

    class Meta:
        model = HostRoleAssignmentVar
        fields = ("id", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(value__icontains=value) | Q(param__key__icontains=value))


class CatalogMcpServerFilterSet(_CatalogChildFilterMixin):
    transport = django_filters.MultipleChoiceFilter(choices=McpTransportChoices)
    capability = django_filters.MultipleChoiceFilter(choices=McpCapabilityChoices)
    source_type = django_filters.MultipleChoiceFilter(choices=McpSourceTypeChoices)

    class Meta:
        model = CatalogMcpServer
        fields = ("id", "name", "transport", "capability", "source_type", "default_version")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(source__icontains=value) | Q(description__icontains=value))


class _CatalogMcpChildFilterMixin(NetBoxModelFilterSet):
    catalog_mcp_id = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog_mcp", queryset=all_of(CatalogMcpServer), label="Catalog MCP Server (ID)"
    )

    class Meta:
        abstract = True


class CatalogMcpServerParamFilterSet(_CatalogMcpChildFilterMixin):
    value_type = django_filters.MultipleChoiceFilter(choices=IntegrationParamValueTypeChoices)

    class Meta:
        model = CatalogMcpServerParam
        fields = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class McpServerFilterSet(_CatalogMcpChildFilterMixin):
    service_instance_id = django_filters.ModelMultipleChoiceFilter(
        field_name="service_instance", queryset=all_of(ServiceInstance), label="Service Instance (ID)"
    )
    status = django_filters.MultipleChoiceFilter(choices=ServiceInstanceStatusChoices)
    transport = django_filters.MultipleChoiceFilter(choices=McpTransportChoices)
    # Trust level lives on the catalog row; expose it here so "show me every read_write companion"
    # is one query rather than a join the caller has to know to make.
    capability = django_filters.MultipleChoiceFilter(
        field_name="catalog_mcp__capability", choices=McpCapabilityChoices, label="Capability"
    )

    class Meta:
        model = McpServer
        fields = ("id", "version", "status", "transport", "bind_address", "autostart", "managed")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(catalog_mcp__name__icontains=value) | Q(bind_address__icontains=value) | Q(version__icontains=value)
        ).distinct()


class McpServerParamFilterSet(NetBoxModelFilterSet):
    mcp_server_id = django_filters.ModelMultipleChoiceFilter(
        field_name="mcp_server", queryset=all_of(McpServer), label="MCP Server (ID)"
    )

    class Meta:
        model = McpServerParam
        fields = ("id", "key", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(value__icontains=value))


from dcim.models import Device
from tenancy.models import Tenant
from utilities.filters import ContentTypeFilter
from virtualization.models import VirtualMachine

from .models import SecretReference


class SecretReferenceFilterSet(NetBoxModelFilterSet):
    assigned_object_type = ContentTypeFilter()
    device_id = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(Device), label="Device (ID)"
    )
    virtual_machine_id = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(VirtualMachine), label="Virtual machine (ID)"
    )
    tenant_id = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(Tenant), label="Tenant (ID)"
    )

    class Meta:
        model = SecretReference
        fields = ("id", "assigned_object_id", "key", "path", "field")

    def _filter_object(self, queryset: QuerySet[Any], name: str, value: list[Any]) -> QuerySet[Any]:
        if not value:
            return queryset
        from django.contrib.contenttypes.models import ContentType

        ct = ContentType.objects.get_for_model(value[0])
        return queryset.filter(assigned_object_type=ct, assigned_object_id__in=[o.pk for o in value])

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(path__icontains=value) | Q(description__icontains=value))
