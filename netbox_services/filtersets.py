# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSets — drive both the REST API query params and the UI list filtering. FK filters are
declared explicitly (django-filter does not derive ``<fk>_id`` from a bare FK): ``<fk>_id`` by PK,
``<fk>`` by natural key."""

from __future__ import annotations

from typing import Any

import django_filters
from dcim.models import Device
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q, QuerySet
from django.utils import timezone
from netbox.filtersets import NetBoxModelFilterSet
from tenancy.filtersets import ContactModelFilterSet, TenancyFilterSet
from users.filterset_mixins import OwnerFilterMixin
from virtualization.models import Cluster, VirtualMachine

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
    catalog_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog", queryset=all_of(ServiceCatalog), label="Catalog (ID)"
    )
    catalog: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog__name",
        to_field_name="name",
        queryset=all_of(ServiceCatalog),
        label="Catalog (name)",
    )


class _InstanceChildFilterMixin(NetBoxModelFilterSet):
    instance_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="instance", queryset=all_of(ServiceInstance), label="Instance (ID)"
    )


class _RoleChildFilterMixin(NetBoxModelFilterSet):
    role_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="role", queryset=all_of(HostRole), label="Host Role (ID)"
    )
    role: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="role__name",
        to_field_name="name",
        queryset=all_of(HostRole),
        label="Host Role (name)",
    )


class _AssignmentChildFilterMixin(NetBoxModelFilterSet):
    assignment_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="assignment", queryset=all_of(HostRoleAssignment), label="Assignment (ID)"
    )


class ServiceCatalogFilterSet(NetBoxModelFilterSet):
    database_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=DatabaseTypeChoices
    )
    ha_strategy: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=HAStrategyChoices)

    class Meta:
        model = ServiceCatalog
        fields: tuple[str, ...] = (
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
        fields: tuple[str, ...] = ("id", "cred_id", "deploy_var")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(cred_id__icontains=value) | Q(deploy_var__icontains=value))


class CatalogTokenFilterSet(_CatalogChildFilterMixin):
    class Meta:
        model = CatalogToken
        fields: tuple[str, ...] = ("id", "name", "output_var")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(output_var__icontains=value))


class CatalogSecondaryPortFilterSet(_CatalogChildFilterMixin):
    class Meta:
        model = CatalogSecondaryPort
        fields: tuple[str, ...] = ("id", "port", "protocol", "name")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value))


class IntegrationCatalogFilterSet(_CatalogChildFilterMixin):
    provider_scope: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=ProviderScopeChoices
    )

    class Meta:
        model = IntegrationCatalog
        fields: tuple[str, ...] = ("id", "type", "requires_service", "consumer_max")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(type__icontains=value) | Q(requires_service__icontains=value))


class IntegrationCatalogParamFilterSet(NetBoxModelFilterSet):
    integration_catalog_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="integration_catalog",
        queryset=all_of(IntegrationCatalog),
        label="Integration Catalog (ID)",
    )
    value_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=IntegrationParamValueTypeChoices
    )

    class Meta:
        model = IntegrationCatalogParam
        fields: tuple[str, ...] = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class CatalogConfigParamFilterSet(_CatalogChildFilterMixin):
    value_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=IntegrationParamValueTypeChoices
    )
    mirror_mode: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=MirrorModeChoices)

    class Meta:
        model = CatalogConfigParam
        fields: tuple[str, ...] = ("id", "key", "value_type", "required", "secret", "provider_attr", "mirror_mode")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(key__icontains=value) | Q(description__icontains=value) | Q(provider_attr__icontains=value)
        )


class CatalogExtensionFilterSet(_CatalogChildFilterMixin):
    kind: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=ExtensionKindChoices)

    class Meta:
        model = CatalogExtension
        fields: tuple[str, ...] = ("id", "kind", "name", "default_version", "required")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class CatalogTestStateFilterSet(_CatalogChildFilterMixin):
    distro: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=DistroChoices)

    class Meta:
        model = CatalogTestState
        fields: tuple[str, ...] = ("id", "install", "init", "customize", "unlock")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(catalog__name__icontains=value))


class CatalogTestIntegrationFilterSet(NetBoxModelFilterSet):
    test_state_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="test_state", queryset=all_of(CatalogTestState), label="Test State (ID)"
    )

    class Meta:
        model = CatalogTestIntegration
        fields: tuple[str, ...] = ("id", "provider_service", "passed")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(provider_service__icontains=value))


class ServiceInstanceFilterSet(TenancyFilterSet, ContactModelFilterSet, OwnerFilterMixin, NetBoxModelFilterSet):
    catalog_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog", queryset=all_of(ServiceCatalog), label="Catalog (ID)"
    )
    catalog: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog__name",
        to_field_name="name",
        queryset=all_of(ServiceCatalog),
        label="Catalog (name)",
    )
    status: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=ServiceInstanceStatusChoices
    )

    device_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_host", queryset=all_of(Device), label="Device (ID)"
    )
    virtual_machine_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_host", queryset=all_of(VirtualMachine), label="Virtual machine (ID)"
    )

    class Meta:
        model = ServiceInstance
        fields: tuple[str, ...] = ("id", "hostname", "parent_object_id", "maintenance_window")

    def _filter_host(self, queryset: QuerySet[Any], name: str, value: list[Any]) -> QuerySet[Any]:
        if not value:
            return queryset
        kind = ContentType.objects.get_for_model(value[0])
        return queryset.filter(parent_object_type=kind, parent_object_id__in=[host.pk for host in value])

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(hostname__icontains=value) | Q(catalog__name__icontains=value))


class InstanceOpenBaoPathFilterSet(_InstanceChildFilterMixin):
    vault_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="vault", queryset=all_of(ServiceInstance), label="Vault (ID)"
    )
    generator: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=InstanceOpenBaoPathGeneratorChoices
    )

    class Meta:
        model = InstanceOpenBaoPath
        fields: tuple[str, ...] = ("id", "key", "path", "field", "generator")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(path__icontains=value))


class IntegrationFilterSet(NetBoxModelFilterSet):
    consumer_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="consumer", queryset=all_of(ServiceInstance), label="Consumer (ID)"
    )
    provider_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="provider", queryset=all_of(ServiceInstance), label="Provider (ID)"
    )

    class Meta:
        model = Integration
        fields: tuple[str, ...] = ("id", "type")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(type__icontains=value))


class IntegrationParamFilterSet(NetBoxModelFilterSet):
    integration_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="integration", queryset=all_of(Integration), label="Integration (ID)"
    )

    class Meta:
        model = IntegrationParam
        fields: tuple[str, ...] = ("id", "key", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(value__icontains=value))


class ServiceInstanceConfigValueFilterSet(_InstanceChildFilterMixin):
    param_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="param", queryset=all_of(CatalogConfigParam), label="Config Param (ID)"
    )

    class Meta:
        model = ServiceInstanceConfigValue
        fields: tuple[str, ...] = ("id", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(value__icontains=value) | Q(param__key__icontains=value))


class ServiceInstanceExtensionFilterSet(_InstanceChildFilterMixin):
    kind: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=ExtensionKindChoices)
    install_tier: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=ExtensionInstallTierChoices
    )

    class Meta:
        model = ServiceInstanceExtension
        fields: tuple[str, ...] = (
            "id",
            "kind",
            "name",
            "version",
            "source_url",
            "branch",
            "module",
            "position",
            "install_tier",
            "moves_together",
            "enabled",
            "managed",
        )

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(version__icontains=value) | Q(source_url__icontains=value))


class HAMirrorFilterSet(NetBoxModelFilterSet):
    mirror_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="mirror", queryset=all_of(ServiceInstance), label="Mirror (ID)"
    )
    primary_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="primary", queryset=all_of(ServiceInstance), label="Primary (ID)"
    )
    active_node: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=HAActiveNodeChoices)

    class Meta:
        model = HAMirror
        fields: tuple[str, ...] = ("id", "active_node", "cloudflare_lb", "seeded", "mirror_serves_web")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(mirror__hostname__icontains=value) | Q(primary__hostname__icontains=value))


class HAMirrorPolicyFilterSet(NetBoxModelFilterSet):
    source_cluster_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="source_cluster", queryset=all_of(Cluster), label="Source cluster (ID)"
    )
    target_cluster_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="target_cluster", queryset=all_of(Cluster), label="Target cluster (ID)"
    )

    class Meta:
        model = HAMirrorPolicy
        fields: tuple[str, ...] = ("id", "name", "enabled", "source_name_prefix", "mirror_name_prefix")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class HostRoleFilterSet(NetBoxModelFilterSet):
    class Meta:
        model = HostRole
        fields: tuple[str, ...] = ("id", "name", "display_name", "idempotent")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(name__icontains=value) | Q(display_name__icontains=value) | Q(description__icontains=value)
        )


class RotationPolicyFilterSet(_InstanceChildFilterMixin):
    host_role_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="host_role", queryset=all_of(HostRole), label="Host Role (ID)"
    )
    consumer_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="consumers", queryset=all_of(ServiceInstance), label="Consumer (ID)"
    )
    overdue: django_filters.BooleanFilter = django_filters.BooleanFilter(method="filter_overdue", label="Overdue")

    class Meta:
        model = RotationPolicy
        fields: tuple[str, ...] = ("id", "name", "secret_kind", "enabled")

    def filter_overdue(self, queryset: QuerySet[Any], name: str, value: bool) -> QuerySet[Any]:
        """Yes: enabled policies whose rotation was due by now (what the daily notice warns about). No: the rest."""
        due = Q(enabled=True, next_due_at__lte=timezone.now())
        return queryset.filter(due) if value else queryset.exclude(due)

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(name__icontains=value) | Q(secret_kind__icontains=value) | Q(openbao_path__icontains=value)
        ).distinct()


class HostRoleParamFilterSet(_RoleChildFilterMixin):
    value_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=IntegrationParamValueTypeChoices
    )

    class Meta:
        model = HostRoleParam
        fields: tuple[str, ...] = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class HostRoleAssignmentFilterSet(_RoleChildFilterMixin):
    device_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_host", queryset=all_of(Device), label="Device (ID)"
    )
    virtual_machine_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_host", queryset=all_of(VirtualMachine), label="Virtual machine (ID)"
    )

    class Meta:
        model = HostRoleAssignment
        fields: tuple[str, ...] = ("id", "target_object_id", "order", "enabled")

    def _filter_host(self, queryset: QuerySet[Any], name: str, value: list[Any]) -> QuerySet[Any]:
        if not value:
            return queryset
        kind = ContentType.objects.get_for_model(value[0])
        return queryset.filter(target_object_type=kind, target_object_id__in=[host.pk for host in value])

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(role__name__icontains=value))


class HostRoleAssignmentVarFilterSet(_AssignmentChildFilterMixin):
    param_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="param", queryset=all_of(HostRoleParam), label="Param (ID)"
    )

    class Meta:
        model = HostRoleAssignmentVar
        fields: tuple[str, ...] = ("id", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(value__icontains=value) | Q(param__key__icontains=value))


class CatalogMcpServerFilterSet(_CatalogChildFilterMixin):
    transport: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=McpTransportChoices)
    capability: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=McpCapabilityChoices)
    source_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=McpSourceTypeChoices)

    class Meta:
        model = CatalogMcpServer
        fields: tuple[str, ...] = ("id", "name", "transport", "capability", "source_type", "default_version")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(source__icontains=value) | Q(description__icontains=value))


class _CatalogMcpChildFilterMixin(NetBoxModelFilterSet):
    catalog_mcp_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="catalog_mcp", queryset=all_of(CatalogMcpServer), label="Catalog MCP Server (ID)"
    )


class CatalogMcpServerParamFilterSet(_CatalogMcpChildFilterMixin):
    value_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=IntegrationParamValueTypeChoices
    )

    class Meta:
        model = CatalogMcpServerParam
        fields: tuple[str, ...] = ("id", "key", "value_type", "required", "secret")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(description__icontains=value))


class McpServerFilterSet(_CatalogMcpChildFilterMixin):
    service_instance_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="service_instance", queryset=all_of(ServiceInstance), label="Service Instance (ID)"
    )
    status: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=ServiceInstanceStatusChoices
    )
    transport: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=McpTransportChoices)
    # Trust level lives on the catalog row; expose it here so "show me every read_write companion"
    # is one query rather than a join the caller has to know to make.
    capability: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        field_name="catalog_mcp__capability", choices=McpCapabilityChoices, label="Capability"
    )

    class Meta:
        model = McpServer
        fields: tuple[str, ...] = ("id", "version", "status", "transport", "bind_address", "autostart", "managed")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(catalog_mcp__name__icontains=value) | Q(bind_address__icontains=value) | Q(version__icontains=value)
        ).distinct()


class McpServerParamFilterSet(NetBoxModelFilterSet):
    mcp_server_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="mcp_server", queryset=all_of(McpServer), label="MCP Server (ID)"
    )

    class Meta:
        model = McpServerParam
        fields: tuple[str, ...] = ("id", "key", "value")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(value__icontains=value))


from tenancy.models import Tenant
from utilities.filters import ContentTypeFilter

from .models import SecretReference


class SecretReferenceFilterSet(NetBoxModelFilterSet):
    assigned_object_type: ContentTypeFilter = ContentTypeFilter()
    device_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(Device), label="Device (ID)"
    )
    virtual_machine_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(VirtualMachine), label="Virtual machine (ID)"
    )
    tenant_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        method="_filter_object", queryset=all_of(Tenant), label="Tenant (ID)"
    )

    class Meta:
        model = SecretReference
        fields: tuple[str, ...] = ("id", "assigned_object_id", "key", "path", "field")

    def _filter_object(self, queryset: QuerySet[Any], name: str, value: list[Any]) -> QuerySet[Any]:
        if not value:
            return queryset
        from django.contrib.contenttypes.models import ContentType

        ct = ContentType.objects.get_for_model(value[0])
        return queryset.filter(assigned_object_type=ct, assigned_object_id__in=[o.pk for o in value])

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(key__icontains=value) | Q(path__icontains=value) | Q(description__icontains=value))
