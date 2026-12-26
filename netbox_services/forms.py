# SPDX-License-Identifier: AGPL-3.0-or-later
"""Forms. ``ServiceInstance`` exposes its ``parent`` GFK as two optional install-target fields
(device | virtual_machine); ``clean`` enforces exactly one and assigns it to the GFK."""

from __future__ import annotations

from typing import Any

from dcim.models import Device
from django import forms
from django.core.exceptions import NON_FIELD_ERRORS
from django.utils.translation import gettext_lazy as _
from ipam.models import VLAN, Prefix, Service
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from netbox.forms.mixins import OwnerFilterMixin, OwnerMixin
from tenancy.forms import ContactModelFilterForm, TenancyFilterForm, TenancyForm
from utilities.forms import BOOLEAN_WITH_BLANK_CHOICES
from utilities.forms.fields import (
    DynamicModelChoiceField,
    DynamicModelMultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet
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
    OPENBAO_CATALOG,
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


class ServiceCatalogForm(NetBoxModelForm):
    fieldsets: Any = (
        FieldSet("name", "display_name", "description", "tier", "requires_gpu", "external", name="Identity"),
        FieldSet("repo", "docs", "license", name="Provenance"),
        FieldSet(
            "default_port",
            "install_memory",
            "install_cores",
            "runtime_memory",
            "runtime_cores",
            "disk",
            name="Resources",
        ),
        FieldSet("playbook", "init_playbook", "customize_playbook", "unlock_playbook", name="Playbooks"),
        FieldSet(
            "health_endpoint",
            "health_status_codes",
            "requires_database",
            "database_type",
            "requires_cache",
            name="Verification",
        ),
        FieldSet("ha_strategy", "ingress_haproxy_backup", name="HA"),
    )

    class Meta:
        model = ServiceCatalog
        fields: tuple[str, ...] = (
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
            "tags",
        )


class CatalogCredentialForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (FieldSet("catalog", "cred_id", "length", "deploy_var", name="Credential"),)

    class Meta:
        model = CatalogCredential
        fields: tuple[str, ...] = ("catalog", "cred_id", "length", "deploy_var", "tags")


class CatalogTokenForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (FieldSet("catalog", "name", "output_var", name="Token"),)

    class Meta:
        model = CatalogToken
        fields: tuple[str, ...] = ("catalog", "name", "output_var", "tags")


class CatalogSecondaryPortForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (FieldSet("catalog", "port", "protocol", "name", name="Secondary port"),)

    class Meta:
        model = CatalogSecondaryPort
        fields: tuple[str, ...] = ("catalog", "port", "protocol", "name", "tags")


class IntegrationCatalogForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet(
            "catalog", "type", "requires_service", "requires_tokens", "playbook", "description", name="Integration"
        ),
        FieldSet("provider_scope", "consumer_max", name="Cardinality"),
    )

    class Meta:
        model = IntegrationCatalog
        fields: tuple[str, ...] = (
            "catalog",
            "type",
            "requires_service",
            "requires_tokens",
            "playbook",
            "description",
            "provider_scope",
            "consumer_max",
            "tags",
        )


class IntegrationCatalogParamForm(NetBoxModelForm):
    integration_catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=IntegrationCatalog.objects.all())
    fieldsets: Any = (
        FieldSet(
            "integration_catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            name="Catalog param",
        ),
    )

    class Meta:
        model = IntegrationCatalogParam
        fields: tuple[str, ...] = (
            "integration_catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            "tags",
        )


class IntegrationParamForm(NetBoxModelForm):
    integration: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Integration.objects.all())
    fieldsets: Any = (FieldSet("integration", "key", "value", name="Param value"),)

    class Meta:
        model = IntegrationParam
        fields: tuple[str, ...] = ("integration", "key", "value", "tags")


class CatalogConfigParamForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet(
            "catalog",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "provider_attr",
            "description",
            name="Config param",
        ),
        FieldSet("mirror_mode", "mirror_value", name="HA mirror"),
    )

    class Meta:
        model = CatalogConfigParam
        fields: tuple[str, ...] = (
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
        )


class ServiceInstanceConfigValueForm(NetBoxModelForm):
    instance: Any = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    param: DynamicModelChoiceField = DynamicModelChoiceField(queryset=CatalogConfigParam.objects.all())
    # Unstripped so a whole config file saved from the UI keeps its exact bytes.
    value: forms.CharField = forms.CharField(widget=forms.Textarea, strip=False)
    fieldsets: Any = (FieldSet("instance", "param", "value", name="Config value"),)

    class Meta:
        model = ServiceInstanceConfigValue
        fields: tuple[str, ...] = ("instance", "param", "value", "tags")


class CatalogExtensionForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet("catalog", "kind", "name", "default_version", "required", "description", name="Extension"),
    )

    class Meta:
        model = CatalogExtension
        fields: tuple[str, ...] = ("catalog", "kind", "name", "default_version", "required", "description", "tags")


class ServiceInstanceExtensionForm(NetBoxModelForm):
    instance: Any = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    fieldsets: Any = (
        FieldSet("instance", "kind", "name", "version", "enabled", "managed", name="Installed extension"),
        FieldSet("source_url", "branch", name="Source"),
        FieldSet("module", "position", "install_tier", name="Loading"),
        FieldSet("moves_together", "required_asset_keys", name="Build"),
    )

    class Meta:
        model = ServiceInstanceExtension
        fields: tuple[str, ...] = (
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
        )


class CatalogTestStateForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet("catalog", "distro", name="Test"),
        FieldSet("install", "init", "customize", "unlock", name="Stages"),
        FieldSet("peak_memory_mb", "peak_cpu_load", "install_duration_s", name="Telemetry"),
    )

    class Meta:
        model = CatalogTestState
        fields: tuple[str, ...] = (
            "catalog",
            "distro",
            "install",
            "init",
            "customize",
            "unlock",
            "peak_memory_mb",
            "peak_cpu_load",
            "install_duration_s",
            "tags",
        )


class CatalogTestIntegrationForm(NetBoxModelForm):
    test_state: DynamicModelChoiceField = DynamicModelChoiceField(queryset=CatalogTestState.objects.all())
    fieldsets: Any = (FieldSet("test_state", "provider_service", "passed", name="Integration result"),)

    class Meta:
        model = CatalogTestIntegration
        fields: tuple[str, ...] = ("test_state", "provider_service", "passed", "tags")


class ServiceInstanceForm(TenancyForm, OwnerMixin, NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    device: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=Device.objects.all(), required=False, label="Device"
    )
    virtual_machine: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=VirtualMachine.objects.all(), required=False, label="Virtual machine"
    )
    listeners: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Service.objects.all(), required=False
    )

    fieldsets: Any = (
        FieldSet("catalog", "hostname", "status", "maintenance_window", name="Instance"),
        FieldSet("device", "virtual_machine", name="Install target (exactly one; none for an external catalog)"),
        FieldSet("actual_memory", "actual_cores", "actual_disk", name="Resources"),
        FieldSet("listeners", name="Listeners"),
        FieldSet("tenant_group", "tenant", name=_("Tenancy")),
        FieldSet("owner_group", "owner", name=_("Ownership")),
    )

    class Meta:
        model = ServiceInstance
        fields: tuple[str, ...] = (
            "catalog",
            "hostname",
            "status",
            "actual_memory",
            "actual_cores",
            "actual_disk",
            "listeners",
            "maintenance_window",
            "tenant",
            "owner",
            "tags",
        )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        parent = getattr(self.instance, "parent", None)
        if isinstance(parent, Device):
            self.fields["device"].initial = parent.pk
        elif isinstance(parent, VirtualMachine):
            self.fields["virtual_machine"].initial = parent.pk

    def clean(self) -> dict[str, Any]:
        super().clean()
        device = self.cleaned_data.get("device")
        vm = self.cleaned_data.get("virtual_machine")
        catalog = self.cleaned_data.get("catalog")
        if catalog is not None and catalog.external:
            if device or vm:
                raise forms.ValidationError(f"{catalog.name} is external: its instances have no install target.")
            self.instance.parent_object_type = None
            self.instance.parent_object_id = None
            return self.cleaned_data
        if bool(device) == bool(vm):
            raise forms.ValidationError("Set exactly one install target: a device or a virtual machine.")
        self.instance.parent = device or vm
        return self.cleaned_data

    def add_error(self, field: str | None, error: Any) -> None:
        """The model reports a missing or unwanted target on ``parent_object_type``, which this form shows as device
        and virtual machine. Django raises ValueError for an error on a field the form lacks, so it goes form-level."""
        errors: dict[str, Any] = dict(getattr(error, "error_dict", {}))
        if field is None and "parent_object_type" in errors:
            target_errors = errors.pop("parent_object_type")
            error = forms.ValidationError(
                {**errors, NON_FIELD_ERRORS: [*errors.get(NON_FIELD_ERRORS, []), *target_errors]}
            )
        super().add_error(field, error)


class InstanceOpenBaoPathForm(NetBoxModelForm):
    instance: Any = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    vault: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=ServiceInstance.objects.filter(catalog__name=OPENBAO_CATALOG),
        required=False,
        query_params={"catalog": OPENBAO_CATALOG},
    )
    fieldsets: Any = (FieldSet("instance", "key", "path", "field", "generator", "vault", name="OpenBao reference"),)

    class Meta:
        model = InstanceOpenBaoPath
        fields: tuple[str, ...] = ("instance", "key", "path", "field", "generator", "vault", "tags")


class IntegrationForm(NetBoxModelForm):
    consumer: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    provider: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    fieldsets: Any = (
        FieldSet("consumer", "type", "provider", "requires_tokens", "description", name="Integration edge"),
    )

    class Meta:
        model = Integration
        fields: tuple[str, ...] = ("consumer", "provider", "type", "requires_tokens", "description", "tags")


class HAMirrorForm(NetBoxModelForm):
    mirror: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    primary: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    fieldsets: Any = (
        FieldSet("mirror", "primary", "active_node", "cloudflare_lb", "seeded", "mirror_serves_web", name="HA pairing"),
    )

    class Meta:
        model = HAMirror
        fields: tuple[str, ...] = (
            "mirror",
            "primary",
            "active_node",
            "cloudflare_lb",
            "seeded",
            "mirror_serves_web",
            "tags",
        )


class HAMirrorPolicyForm(NetBoxModelForm):
    source_cluster: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Cluster.objects.all())
    target_cluster: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Cluster.objects.all())
    target_device: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Device.objects.all(), required=False)
    vlan: DynamicModelChoiceField = DynamicModelChoiceField(queryset=VLAN.objects.all())
    prefix: Any = DynamicModelChoiceField(queryset=Prefix.objects.all())
    catalogs: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet("name", "enabled", "description", name="Policy"),
        FieldSet("source_cluster", "source_name_prefix", name="Primaries"),
        FieldSet("mirror_name_prefix", "vmid_offset", "target_cluster", "target_device", name="Mirror guest"),
        FieldSet("interface_name", "vlan", "prefix", "gateway", name="Mirror network"),
        FieldSet("catalogs", "replication_name_prefix", "replication_semi_sync", name="Mirror services"),
    )

    class Meta:
        model = HAMirrorPolicy
        fields: tuple[str, ...] = (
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
        )


class HostRoleForm(NetBoxModelForm):
    fieldsets: Any = (
        FieldSet("name", "display_name", "description", name="Identity"),
        FieldSet("playbook", "ansible_tags", "idempotent", name="Ansible"),
    )

    class Meta:
        model = HostRole
        fields: tuple[str, ...] = (
            "name",
            "display_name",
            "description",
            "playbook",
            "ansible_tags",
            "idempotent",
            "tags",
        )


class RotationPolicyForm(NetBoxModelForm):
    instance: Any = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    host_role: DynamicModelChoiceField = DynamicModelChoiceField(queryset=HostRole.objects.all(), required=False)
    consumers: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False
    )
    fieldsets: Any = (
        FieldSet("instance", "name", "secret_kind", "openbao_path", "enabled", name="Secret"),
        FieldSet("cadence_days", "last_rotated_at", "next_due_at", "trigger_version", name="Intent"),
        FieldSet("host_role", "consumers", "semaphore_schedule_ref", name="Orchestration"),
    )

    class Meta:
        model = RotationPolicy
        fields: tuple[str, ...] = (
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
            "tags",
        )


class HostRoleParamForm(NetBoxModelForm):
    role: DynamicModelChoiceField = DynamicModelChoiceField(queryset=HostRole.objects.all())
    fieldsets: Any = (
        FieldSet("role", "key", "value_type", "required", "default", "secret", "description", name="Role param"),
    )

    class Meta:
        model = HostRoleParam
        fields: tuple[str, ...] = ("role", "key", "value_type", "required", "default", "secret", "description", "tags")


class HostRoleAssignmentForm(NetBoxModelForm):
    role: DynamicModelChoiceField = DynamicModelChoiceField(queryset=HostRole.objects.all())
    device: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=Device.objects.all(), required=False, label="Device"
    )
    virtual_machine: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=VirtualMachine.objects.all(), required=False, label="Virtual machine"
    )

    fieldsets: Any = (
        FieldSet("role", "order", "enabled", name="Assignment"),
        FieldSet("device", "virtual_machine", name="Target (set exactly one)"),
    )

    class Meta:
        model = HostRoleAssignment
        fields: tuple[str, ...] = ("role", "order", "enabled", "tags")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        target = getattr(self.instance, "target", None)
        if isinstance(target, Device):
            self.fields["device"].initial = target.pk
        elif isinstance(target, VirtualMachine):
            self.fields["virtual_machine"].initial = target.pk

    def clean(self) -> dict[str, Any]:
        super().clean()
        device = self.cleaned_data.get("device")
        vm = self.cleaned_data.get("virtual_machine")
        if bool(device) == bool(vm):
            raise forms.ValidationError("Set exactly one target: a device or a virtual machine.")
        self.instance.target = device or vm
        return self.cleaned_data


class HostRoleAssignmentVarForm(NetBoxModelForm):
    assignment: DynamicModelChoiceField = DynamicModelChoiceField(queryset=HostRoleAssignment.objects.all())
    param: DynamicModelChoiceField = DynamicModelChoiceField(queryset=HostRoleParam.objects.all())
    fieldsets: Any = (FieldSet("assignment", "param", "value", name="Override value"),)

    class Meta:
        model = HostRoleAssignmentVar
        fields: tuple[str, ...] = ("assignment", "param", "value", "tags")


class CatalogMcpServerForm(NetBoxModelForm):
    catalog: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceCatalog.objects.all())
    fieldsets: Any = (
        FieldSet("catalog", "name", "description", "upstream_url", name="Companion"),
        FieldSet("source_type", "source", "default_version", name="Source"),
        FieldSet("transport", "default_port", "capability", name="Transport & trust"),
    )

    class Meta:
        model = CatalogMcpServer
        fields: tuple[str, ...] = (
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
        )


class CatalogMcpServerParamForm(NetBoxModelForm):
    catalog_mcp: DynamicModelChoiceField = DynamicModelChoiceField(queryset=CatalogMcpServer.objects.all())
    fieldsets: Any = (
        FieldSet("catalog_mcp", "key", "value_type", name="Param"),
        FieldSet("required", "default", "secret", "description", name="Contract"),
    )

    class Meta:
        model = CatalogMcpServerParam
        fields: tuple[str, ...] = (
            "catalog_mcp",
            "key",
            "value_type",
            "required",
            "default",
            "secret",
            "description",
            "tags",
        )


class McpServerForm(NetBoxModelForm):
    service_instance: DynamicModelChoiceField = DynamicModelChoiceField(queryset=ServiceInstance.objects.all())
    catalog_mcp: DynamicModelChoiceField = DynamicModelChoiceField(queryset=CatalogMcpServer.objects.all())
    listeners: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Service.objects.all(), required=False
    )
    fieldsets: Any = (
        FieldSet("service_instance", "catalog_mcp", "version", "status", name="Companion"),
        FieldSet("transport", "bind_address", "listeners", name="Listener"),
        FieldSet("token_key", "auth_token_key", name="Credential references (OpenBao keys)"),
        FieldSet("autostart", "managed", name="Lifecycle"),
    )

    class Meta:
        model = McpServer
        fields: tuple[str, ...] = (
            "service_instance",
            "catalog_mcp",
            "version",
            "transport",
            "status",
            "bind_address",
            "listeners",
            "token_key",
            "auth_token_key",
            "autostart",
            "managed",
            "tags",
        )


class McpServerParamForm(NetBoxModelForm):
    mcp_server: DynamicModelChoiceField = DynamicModelChoiceField(queryset=McpServer.objects.all())
    fieldsets: Any = (FieldSet("mcp_server", "key", "value", name="Override value"),)

    class Meta:
        model = McpServerParam
        fields: tuple[str, ...] = ("mcp_server", "key", "value", "tags")


# --------------------------------------------------------------------------- filter forms


class ServiceCatalogFilterForm(NetBoxModelFilterSetForm):
    model = ServiceCatalog
    database_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=DatabaseTypeChoices, required=False)
    ha_strategy: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=HAStrategyChoices, required=False)
    requires_gpu: forms.NullBooleanField = forms.NullBooleanField(required=False)
    external: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(ServiceCatalog)


class CatalogCredentialFilterForm(NetBoxModelFilterSetForm):
    model = CatalogCredential
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    tag: TagFilterField = TagFilterField(CatalogCredential)


class CatalogTokenFilterForm(NetBoxModelFilterSetForm):
    model = CatalogToken
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    tag: TagFilterField = TagFilterField(CatalogToken)


class CatalogSecondaryPortFilterForm(NetBoxModelFilterSetForm):
    model = CatalogSecondaryPort
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    tag: TagFilterField = TagFilterField(CatalogSecondaryPort)


class IntegrationCatalogFilterForm(NetBoxModelFilterSetForm):
    model = IntegrationCatalog
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    provider_scope: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=ProviderScopeChoices, required=False)
    tag: TagFilterField = TagFilterField(IntegrationCatalog)


class IntegrationCatalogParamFilterForm(NetBoxModelFilterSetForm):
    model = IntegrationCatalogParam
    integration_catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=IntegrationCatalog.objects.all(), required=False, label="Integration Catalog"
    )
    value_type: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=IntegrationParamValueTypeChoices, required=False
    )
    required: forms.NullBooleanField = forms.NullBooleanField(required=False)
    secret: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(IntegrationCatalogParam)


class IntegrationParamFilterForm(NetBoxModelFilterSetForm):
    model = IntegrationParam
    integration_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Integration.objects.all(), required=False, label="Integration"
    )
    tag: TagFilterField = TagFilterField(IntegrationParam)


class CatalogConfigParamFilterForm(NetBoxModelFilterSetForm):
    model = CatalogConfigParam
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    value_type: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=IntegrationParamValueTypeChoices, required=False
    )
    required: forms.NullBooleanField = forms.NullBooleanField(required=False)
    secret: forms.NullBooleanField = forms.NullBooleanField(required=False)
    mirror_mode: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MirrorModeChoices, required=False)
    tag: TagFilterField = TagFilterField(CatalogConfigParam)


class ServiceInstanceConfigValueFilterForm(NetBoxModelFilterSetForm):
    model = ServiceInstanceConfigValue
    instance_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Instance"
    )
    param_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=CatalogConfigParam.objects.all(), required=False, label="Config Param"
    )
    tag: TagFilterField = TagFilterField(ServiceInstanceConfigValue)


class CatalogExtensionFilterForm(NetBoxModelFilterSetForm):
    model = CatalogExtension
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    kind: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=ExtensionKindChoices, required=False)
    required: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(CatalogExtension)


class ServiceInstanceExtensionFilterForm(NetBoxModelFilterSetForm):
    model = ServiceInstanceExtension
    instance_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Instance"
    )
    kind: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=ExtensionKindChoices, required=False)
    install_tier: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=ExtensionInstallTierChoices, required=False
    )
    enabled: forms.NullBooleanField = forms.NullBooleanField(required=False)
    managed: forms.NullBooleanField = forms.NullBooleanField(required=False)
    moves_together: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(ServiceInstanceExtension)


class CatalogTestStateFilterForm(NetBoxModelFilterSetForm):
    model = CatalogTestState
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    distro: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=DistroChoices, required=False)
    tag: TagFilterField = TagFilterField(CatalogTestState)


class CatalogTestIntegrationFilterForm(NetBoxModelFilterSetForm):
    model = CatalogTestIntegration
    test_state_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=CatalogTestState.objects.all(), required=False, label="Test State"
    )
    passed: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(CatalogTestIntegration)


class ServiceInstanceFilterForm(TenancyFilterForm, ContactModelFilterForm, OwnerFilterMixin, NetBoxModelFilterSetForm):
    model = ServiceInstance
    fieldsets: Any = (
        FieldSet("q", "filter_id", "tag"),
        FieldSet("catalog_id", "status", "maintenance_window", name=_("Instance")),
        FieldSet("tenant_group_id", "tenant_id", name=_("Tenancy")),
        FieldSet("owner_group_id", "owner_id", name=_("Ownership")),
        FieldSet("contact", "contact_role", "contact_group", name=_("Contacts")),
    )
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    status: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=ServiceInstanceStatusChoices, required=False)
    maintenance_window: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(ServiceInstance)


class InstanceOpenBaoPathFilterForm(NetBoxModelFilterSetForm):
    model = InstanceOpenBaoPath
    instance_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Instance"
    )
    vault_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.filter(catalog__name=OPENBAO_CATALOG),
        required=False,
        label="Vault",
        query_params={"catalog": OPENBAO_CATALOG},
    )
    generator: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=InstanceOpenBaoPathGeneratorChoices, required=False
    )
    tag: TagFilterField = TagFilterField(InstanceOpenBaoPath)


class IntegrationFilterForm(NetBoxModelFilterSetForm):
    model = Integration
    consumer_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Consumer"
    )
    provider_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Provider"
    )
    tag: TagFilterField = TagFilterField(Integration)


class HAMirrorFilterForm(NetBoxModelFilterSetForm):
    model = HAMirror
    mirror_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Mirror"
    )
    primary_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Primary"
    )
    active_node: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=HAActiveNodeChoices, required=False)
    cloudflare_lb: forms.NullBooleanField = forms.NullBooleanField(
        required=False, widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES)
    )
    seeded: forms.NullBooleanField = forms.NullBooleanField(
        required=False, widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES)
    )
    mirror_serves_web: forms.NullBooleanField = forms.NullBooleanField(
        required=False, widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES)
    )
    tag: TagFilterField = TagFilterField(HAMirror)


class HAMirrorPolicyFilterForm(NetBoxModelFilterSetForm):
    model = HAMirrorPolicy
    source_cluster_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Cluster.objects.all(), required=False, label="Source cluster"
    )
    target_cluster_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Cluster.objects.all(), required=False, label="Target cluster"
    )
    enabled: forms.NullBooleanField = forms.NullBooleanField(
        required=False, widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES)
    )
    tag: TagFilterField = TagFilterField(HAMirrorPolicy)


class HostRoleFilterForm(NetBoxModelFilterSetForm):
    model = HostRole
    idempotent: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(HostRole)


class RotationPolicyFilterForm(NetBoxModelFilterSetForm):
    model = RotationPolicy
    instance_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Instance"
    )
    host_role_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=HostRole.objects.all(), required=False, label="Host Role"
    )
    consumer_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Consumer"
    )
    enabled: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(RotationPolicy)


class HostRoleParamFilterForm(NetBoxModelFilterSetForm):
    model = HostRoleParam
    role_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=HostRole.objects.all(), required=False, label="Host Role"
    )
    value_type: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=IntegrationParamValueTypeChoices, required=False
    )
    required: forms.NullBooleanField = forms.NullBooleanField(required=False)
    secret: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(HostRoleParam)


class HostRoleAssignmentFilterForm(NetBoxModelFilterSetForm):
    model = HostRoleAssignment
    role_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=HostRole.objects.all(), required=False, label="Host Role"
    )
    enabled: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(HostRoleAssignment)


class HostRoleAssignmentVarFilterForm(NetBoxModelFilterSetForm):
    model = HostRoleAssignmentVar
    assignment_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=HostRoleAssignment.objects.all(), required=False, label="Assignment"
    )
    param_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=HostRoleParam.objects.all(), required=False, label="Param"
    )
    tag: TagFilterField = TagFilterField(HostRoleAssignmentVar)


class CatalogMcpServerFilterForm(NetBoxModelFilterSetForm):
    model = CatalogMcpServer
    catalog_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceCatalog.objects.all(), required=False, label="Catalog"
    )
    transport: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=McpTransportChoices, required=False)
    capability: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=McpCapabilityChoices, required=False)
    source_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=McpSourceTypeChoices, required=False)
    tag: TagFilterField = TagFilterField(CatalogMcpServer)


class CatalogMcpServerParamFilterForm(NetBoxModelFilterSetForm):
    model = CatalogMcpServerParam
    catalog_mcp_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=CatalogMcpServer.objects.all(), required=False, label="Catalog MCP Server"
    )
    value_type: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=IntegrationParamValueTypeChoices, required=False
    )
    required: forms.NullBooleanField = forms.NullBooleanField(required=False)
    secret: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(CatalogMcpServerParam)


class McpServerFilterForm(NetBoxModelFilterSetForm):
    model = McpServer
    service_instance_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Service Instance"
    )
    catalog_mcp_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=CatalogMcpServer.objects.all(), required=False, label="Catalog MCP Server"
    )
    status: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=ServiceInstanceStatusChoices, required=False)
    transport: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=McpTransportChoices, required=False)
    capability: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=McpCapabilityChoices, required=False)
    autostart: forms.NullBooleanField = forms.NullBooleanField(required=False)
    managed: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(McpServer)


class McpServerParamFilterForm(NetBoxModelFilterSetForm):
    model = McpServerParam
    mcp_server_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=McpServer.objects.all(), required=False, label="MCP Server"
    )
    tag: TagFilterField = TagFilterField(McpServerParam)


from tenancy.models import Tenant

from .models import SecretReference

_SECRET_TARGETS = ("device", "virtual_machine", "tenant", "service_instance")


class SecretReferenceForm(NetBoxModelForm):
    device: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=Device.objects.all(), required=False, label="Device"
    )
    virtual_machine: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=VirtualMachine.objects.all(), required=False, label="Virtual machine"
    )
    tenant: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=Tenant.objects.all(), required=False, label="Tenant"
    )
    service_instance: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=ServiceInstance.objects.all(), required=False, label="Service instance"
    )

    fieldsets: Any = (
        FieldSet(*_SECRET_TARGETS, name="Object (set exactly one)"),
        FieldSet("key", "path", "field", "description", name="Secret reference"),
    )

    class Meta:
        model = SecretReference
        fields: tuple[str, ...] = ("key", "path", "field", "description", "tags")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        target = getattr(self.instance, "assigned_object", None)
        for name in _SECRET_TARGETS:
            field = self.fields[name]
            queryset = getattr(field, "queryset", None)
            if target is not None and queryset is not None and isinstance(target, queryset.model):
                field.initial = target.pk

    def clean(self) -> dict[str, Any]:
        super().clean()
        chosen = [self.cleaned_data.get(n) for n in _SECRET_TARGETS if self.cleaned_data.get(n)]
        if len(chosen) != 1:
            raise forms.ValidationError(
                "Set exactly one object: a device, virtual machine, tenant or service instance."
            )
        self.instance.assigned_object = chosen[0]
        return self.cleaned_data


class SecretReferenceFilterForm(NetBoxModelFilterSetForm):
    model = SecretReference
    device_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Device.objects.all(), required=False, label="Device"
    )
    virtual_machine_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=VirtualMachine.objects.all(), required=False, label="Virtual machine"
    )
    tenant_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(), required=False, label="Tenant"
    )
    key: forms.CharField = forms.CharField(required=False)
    tag: TagFilterField = TagFilterField(SecretReference)
