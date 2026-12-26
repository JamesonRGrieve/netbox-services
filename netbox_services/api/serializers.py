# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST serializers — the contract the ``tofu-services`` provider and the about.json seeder read.

The ``ServiceInstance.parent`` GFK follows the core ``ipam.Service`` pattern: ``parent_object_type``
(a ``ContentTypeField``) + ``parent_object_id`` are the writable pair, ``parent`` is a read-only
nested representation. ``listeners`` is a writable nested M2M to ``ipam.Service``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from dcim.api.serializers import DeviceSerializer
from django.contrib.contenttypes.models import ContentType
from drf_spectacular.utils import extend_schema_field
from ipam.api.serializers import PrefixSerializer, ServiceSerializer, VLANSerializer
from ipam.models import Service
from netbox.api.fields import ContentTypeField, SerializedPKRelatedField
from netbox.api.serializers import NetBoxModelSerializer
from rest_framework import serializers
from tenancy.api.serializers import TenantSerializer
from users.api.serializers_.mixins import OwnerMixin
from virtualization.api.serializers import ClusterSerializer

from ..models import (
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

_META = ["tags", "custom_fields", "created", "last_updated"]


class ServiceCatalogSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:servicecatalog-detail")

    class Meta:
        model = ServiceCatalog
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "display_name",
            "description",
            "repo",
            "docs",
            "license",
            "tier",
            "requires_gpu",
            "external",
            "default_port",
            "install_memory",
            "install_cores",
            "runtime_memory",
            "runtime_cores",
            "disk",
            "playbook",
            "init_playbook",
            "customize_playbook",
            "unlock_playbook",
            "health_endpoint",
            "health_status_codes",
            "requires_database",
            "database_type",
            "requires_cache",
            "ha_strategy",
            "ingress_haproxy_backup",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "display_name")


class CatalogCredentialSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:catalogcredential-detail"
    )
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogCredential
        fields: tuple[str, ...] = ("id", "url", "display", "catalog", "cred_id", "length", "deploy_var", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "cred_id")


class CatalogTokenSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:catalogtoken-detail")
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogToken
        fields: tuple[str, ...] = ("id", "url", "display", "catalog", "name", "output_var", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name")


class CatalogSecondaryPortSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:catalogsecondaryport-detail"
    )
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogSecondaryPort
        fields: tuple[str, ...] = ("id", "url", "display", "catalog", "port", "protocol", "name", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "port", "protocol")


class IntegrationCatalogSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:integrationcatalog-detail"
    )
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = IntegrationCatalog
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "catalog",
            "type",
            "requires_service",
            "requires_tokens",
            "playbook",
            "description",
            "provider_scope",
            "consumer_max",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "type", "requires_service")


class IntegrationCatalogParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:integrationcatalogparam-detail"
    )
    integration_catalog: IntegrationCatalogSerializer = IntegrationCatalogSerializer(nested=True)

    class Meta:
        model = IntegrationCatalogParam
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "integration_catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "value_type")


class CatalogConfigParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:catalogconfigparam-detail"
    )
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogConfigParam
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "value_type")


class CatalogExtensionSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:catalogextension-detail")
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogExtension
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "catalog",
            "kind",
            "name",
            "default_version",
            "required",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "kind", "name")


class CatalogTestStateSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:catalogteststate-detail")
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogTestState
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "catalog",
            "distro",
            "install",
            "init",
            "customize",
            "unlock",
            "peak_memory_mb",
            "peak_cpu_load",
            "install_duration_s",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "distro")


class CatalogTestIntegrationSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:catalogtestintegration-detail"
    )
    test_state: CatalogTestStateSerializer = CatalogTestStateSerializer(nested=True)

    class Meta:
        model = CatalogTestIntegration
        fields: tuple[str, ...] = ("id", "url", "display", "test_state", "provider_service", "passed", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "provider_service", "passed")


class ServiceInstanceSerializer(OwnerMixin, NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:serviceinstance-detail")
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)
    # Catalog FK fields denormalized for the provider contract (the tofu-services
    # provider + hv/pve reader): resolved server-side via the FK so a single
    # instance fetch carries the type's install metadata — no separate catalog
    # fetch + client-side id-join. Read-only mirrors; the writable FK is `catalog`.
    catalog_playbook: Field[Any, Any, Any, Any] = serializers.CharField(source="catalog.playbook", read_only=True)
    catalog_default_port: Field[Any, Any, Any, Any] = serializers.IntegerField(
        source="catalog.default_port", read_only=True, allow_null=True
    )
    catalog_requires_database: Field[Any, Any, Any, Any] = serializers.BooleanField(
        source="catalog.requires_database", read_only=True
    )
    # The type's build-time size: hv/pve sizes a guest at these while its instance
    # is staged, and at the guest's own (runtime) size once it is active.
    catalog_install_memory: Field[Any, Any, Any, Any] = serializers.IntegerField(
        source="catalog.install_memory", read_only=True, allow_null=True
    )
    catalog_install_cores: Field[Any, Any, Any, Any] = serializers.IntegerField(
        source="catalog.install_cores", read_only=True, allow_null=True
    )
    parent_object_type: ContentTypeField = ContentTypeField(
        queryset=ContentType.objects.all(), required=False, allow_null=True
    )
    catalog_external: Field[Any, Any, Any, Any] = serializers.BooleanField(source="catalog.external", read_only=True)
    parent: Any = serializers.SerializerMethodField(read_only=True)
    listeners: ManyRelatedField = SerializedPKRelatedField(
        queryset=Service.objects.all(), serializer=ServiceSerializer, nested=True, required=False, many=True
    )
    tenant: TenantSerializer = TenantSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = ServiceInstance
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "catalog",
            "catalog_playbook",
            "catalog_default_port",
            "catalog_requires_database",
            "catalog_install_memory",
            "catalog_install_cores",
            "catalog_external",
            "parent_object_type",
            "parent_object_id",
            "parent",
            "hostname",
            "status",
            "actual_memory",
            "actual_cores",
            "actual_disk",
            "listeners",
            "maintenance_window",
            "tenant",
            "owner",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "catalog", "hostname", "status")

    @extend_schema_field(serializers.JSONField(allow_null=True))
    def get_parent(self, obj: Any) -> dict[str, Any] | None:
        if obj.parent is None:
            return None
        request = self.context.get("request")
        url = obj.parent.get_absolute_url()
        return {
            "id": obj.parent.pk,
            "display": str(obj.parent),
            "url": request.build_absolute_uri(url) if request else url,
        }


class InstanceOpenBaoPathSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:instanceopenbaopath-detail"
    )
    instance: Any = ServiceInstanceSerializer(nested=True)
    vault: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True, required=False, allow_null=True)
    effective_vault: Field[Any, Any, Any, Any] = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = InstanceOpenBaoPath
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "instance",
            "key",
            "path",
            "field",
            "generator",
            "vault",
            "effective_vault",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key")

    @extend_schema_field(ServiceInstanceSerializer(nested=True, allow_null=True))
    def get_effective_vault(self, obj: Any) -> dict[str, Any] | None:
        vault = obj.effective_vault
        return ServiceInstanceSerializer(vault, nested=True, context=self.context).data if vault else None


class IntegrationSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:integration-detail")
    consumer: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True)
    provider: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True)

    class Meta:
        model = Integration
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "consumer",
            "provider",
            "type",
            "requires_tokens",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "type")


class IntegrationParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:integrationparam-detail")
    integration: IntegrationSerializer = IntegrationSerializer(nested=True)

    class Meta:
        model = IntegrationParam
        fields: tuple[str, ...] = ("id", "url", "display", "integration", "key", "value", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key")


class ServiceInstanceConfigValueSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:serviceinstanceconfigvalue-detail"
    )
    instance: Any = ServiceInstanceSerializer(nested=True)
    param: CatalogConfigParamSerializer = CatalogConfigParamSerializer(nested=True)

    class Meta:
        model = ServiceInstanceConfigValue
        fields: tuple[str, ...] = ("id", "url", "display", "instance", "param", "value", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "param", "value")
        # A value can be a whole config file, stored byte-for-byte (trailing newline included).
        extra_kwargs: ClassVar[Any] = {"value": {"trim_whitespace": False}}


class ServiceInstanceExtensionSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:serviceinstanceextension-detail"
    )
    instance: Any = ServiceInstanceSerializer(nested=True)

    class Meta:
        model = ServiceInstanceExtension
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "kind", "name")


class HAMirrorSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:hamirror-detail")
    mirror: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True)
    primary: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True)

    class Meta:
        model = HAMirror
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "mirror",
            "primary",
            "active_node",
            "cloudflare_lb",
            "seeded",
            "mirror_serves_web",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "mirror", "primary")


class HAMirrorPolicySerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:hamirrorpolicy-detail")
    source_cluster: ClusterSerializer = ClusterSerializer(nested=True)
    target_cluster: ClusterSerializer = ClusterSerializer(nested=True)
    target_device: DeviceSerializer = DeviceSerializer(nested=True, required=False, allow_null=True)
    vlan: VLANSerializer = VLANSerializer(nested=True)
    prefix: PrefixSerializer = PrefixSerializer(nested=True)
    catalogs: ManyRelatedField = SerializedPKRelatedField(
        queryset=ServiceCatalog.objects.all(),
        serializer=ServiceCatalogSerializer,
        nested=True,
        many=True,
    )

    class Meta:
        model = HAMirrorPolicy
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name")


class HostRoleSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:hostrole-detail")

    class Meta:
        model = HostRole
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "display_name",
            "description",
            "playbook",
            "ansible_tags",
            "idempotent",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "display_name")


class RotationPolicySerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:rotationpolicy-detail")
    instance: Any = ServiceInstanceSerializer(nested=True)
    host_role: HostRoleSerializer = HostRoleSerializer(nested=True, required=False, allow_null=True)
    consumers: ManyRelatedField = SerializedPKRelatedField(
        queryset=ServiceInstance.objects.all(),
        serializer=ServiceInstanceSerializer,
        nested=True,
        required=False,
        many=True,
    )

    class Meta:
        model = RotationPolicy
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "instance",
            "name",
            "secret_kind",
            "openbao_path",
            "cadence_days",
            "last_rotated_at",
            "next_due_at",
            "trigger_version",
            "host_role",
            "consumers",
            "semaphore_schedule_ref",
            "enabled",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "instance", "name", "secret_kind", "enabled")


class HostRoleParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:hostroleparam-detail")
    role: HostRoleSerializer = HostRoleSerializer(nested=True)

    class Meta:
        model = HostRoleParam
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "role",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "value_type")


class HostRoleAssignmentSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:hostroleassignment-detail"
    )
    role: HostRoleSerializer = HostRoleSerializer(nested=True)
    target_object_type: ContentTypeField = ContentTypeField(queryset=ContentType.objects.all())
    target: Field[Any, Any, Any, Any] = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = HostRoleAssignment
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "role",
            "target_object_type",
            "target_object_id",
            "target",
            "order",
            "enabled",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "role", "order", "enabled")

    @extend_schema_field(serializers.JSONField(allow_null=True))
    def get_target(self, obj: Any) -> dict[str, Any] | None:
        if obj.target is None:
            return None
        request = self.context.get("request")
        url = obj.target.get_absolute_url()
        return {
            "id": obj.target.pk,
            "display": str(obj.target),
            "url": request.build_absolute_uri(url) if request else url,
        }


class HostRoleAssignmentVarSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:hostroleassignmentvar-detail"
    )
    assignment: HostRoleAssignmentSerializer = HostRoleAssignmentSerializer(nested=True)
    param: HostRoleParamSerializer = HostRoleParamSerializer(nested=True)

    class Meta:
        model = HostRoleAssignmentVar
        fields: tuple[str, ...] = ("id", "url", "display", "assignment", "param", "value", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "param", "value")


class CatalogMcpServerSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:catalogmcpserver-detail")
    catalog: ServiceCatalogSerializer = ServiceCatalogSerializer(nested=True)

    class Meta:
        model = CatalogMcpServer
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "transport", "capability")


class CatalogMcpServerParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_services-api:catalogmcpserverparam-detail"
    )
    catalog_mcp: CatalogMcpServerSerializer = CatalogMcpServerSerializer(nested=True)

    class Meta:
        model = CatalogMcpServerParam
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "catalog_mcp",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "value_type", "required")


class McpServerSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:mcpserver-detail")
    service_instance: ServiceInstanceSerializer = ServiceInstanceSerializer(nested=True)
    catalog_mcp: CatalogMcpServerSerializer = CatalogMcpServerSerializer(nested=True)
    listeners: ManyRelatedField = SerializedPKRelatedField(
        queryset=Service.objects.all(),
        serializer=ServiceSerializer,
        nested=True,
        required=False,
        many=True,
    )
    # Effective values so the tofu-services provider does not have to re-implement the
    # instance-overrides-catalog fallback, and capability so it is visible without a second fetch.
    effective_transport: Field[Any, Any, Any, Any] = serializers.CharField(read_only=True)
    effective_version: Field[Any, Any, Any, Any] = serializers.CharField(read_only=True)
    capability: Field[Any, Any, Any, Any] = serializers.CharField(read_only=True)

    class Meta:
        model = McpServer
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "service_instance",
            "catalog_mcp",
            "version",
            "transport",
            "effective_version",
            "effective_transport",
            "capability",
            "status",
            "bind_address",
            "listeners",
            "token_key",
            "auth_token_key",
            "autostart",
            "managed",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "catalog_mcp", "status", "capability")


class McpServerParamSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:mcpserverparam-detail")
    mcp_server: McpServerSerializer = McpServerSerializer(nested=True)

    class Meta:
        model = McpServerParam
        fields: tuple[str, ...] = ("id", "url", "display", "mcp_server", "key", "value", *_META)
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "value")


from ..models import SecretReference

if TYPE_CHECKING:
    from rest_framework.fields import Field
    from rest_framework.relations import ManyRelatedField


class SecretReferenceSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_services-api:secretreference-detail")
    assigned_object_type: ContentTypeField = ContentTypeField(queryset=ContentType.objects.all())
    assigned_object: Field[Any, Any, Any, Any] = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = SecretReference
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "assigned_object_type",
            "assigned_object_id",
            "assigned_object",
            "key",
            "path",
            "field",
            "description",
            *_META,
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "key", "path")

    @extend_schema_field(serializers.JSONField(allow_null=True))
    def get_assigned_object(self, obj: Any) -> dict[str, Any] | None:
        target = obj.assigned_object
        if target is None:
            return None
        request = self.context.get("request")
        url = target.get_absolute_url()
        return {"id": target.pk, "display": str(target), "url": request.build_absolute_uri(url) if request else url}
