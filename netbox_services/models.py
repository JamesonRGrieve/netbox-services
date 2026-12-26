# SPDX-License-Identifier: AGPL-3.0-or-later
"""The service catalog + instance source of truth.

**Catalog layer** (the upstream ``about.json`` is generated *from*): :class:`ServiceCatalog` plus
its child rows — :class:`CatalogCredential`, :class:`CatalogToken` (provides_tokens),
:class:`CatalogSecondaryPort` (verification.secondary_ports), :class:`IntegrationCatalog` (the
allowed integration types + cardinality), and :class:`CatalogTestState` /
:class:`CatalogTestIntegration` (the harness test matrix the harness writes back).

**Instance layer** (what the provider reads): :class:`ServiceInstance` (a deployed app on a guest
VM or raw-OS device; ports linked natively to ``ipam.Service``), :class:`InstanceOpenBaoPath`
(credential references), :class:`Integration` (the consumer→provider edge, with cardinality), and
:class:`HAMirror` (a mirror→primary HA pairing).

**Host-role layer** (the host-level analogue of the catalog/instance split above, scoped to
cross-service ansible roles rather than a named application): :class:`HostRole` (a scoped ansible
role/task-file catalog entry) plus :class:`HostRoleParam` (its typed var schema, mirroring
:class:`CatalogConfigParam`), :class:`HostRoleAssignment` (which target — a guest VM or raw-OS
device — runs the role and in what apply order), and :class:`HostRoleAssignmentVar` (per-assignment
var overrides, mirroring :class:`ServiceInstanceConfigValue`). This is the SoT the ``tofu-ansible``
provider's consuming module reads to emit ``ansible_role`` resources.

Every attribute is a real typed column or a child row — **no config_context, no CustomField
data-blob**. Secret *values* never live here; only OpenBao path references.
"""

from __future__ import annotations

from math import isfinite
from typing import TYPE_CHECKING, Any, ClassVar
from urllib.parse import urlparse

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from ipam.choices import ServiceProtocolChoices
from netaddr import IPAddress
from netbox.models import NetBoxModel
from netbox.models.features import ContactsMixin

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
    SecretKindChoices,
    ServiceInstanceStatusChoices,
)
from .validators import validate_openbao_ref

if TYPE_CHECKING:
    from datetime import datetime

    from django.db.models import QuerySet
    from django.db.models.manager import RelatedManager
    from tenancy.models import Tenant
    from users.models import Owner
    from virtualization.models import VirtualMachine

# The catalog name of an OpenBao vault instance (InstanceOpenBaoPath.vault / effective_vault).
OPENBAO_CATALOG = "openbao"

# The catalog name of an ERPNext instance, the only one a maintenance window may be open on (Tofu, card 393).
ERPNEXT_CATALOG = "erpnext"

# Content types a ServiceInstance may be installed onto (a guest VM or a raw-OS device).
PARENT_CT_LIMIT = models.Q(app_label="dcim", model="device") | models.Q(
    app_label="virtualization", model="virtualmachine"
)


# --------------------------------------------------------------------------- catalog layer


class ServiceCatalog(NetBoxModel):
    """A service *type* (the about.json catalog row). NetBox is the SoT; about.json is generated
    from this. ``name`` is the stable catalog key (the playbook directory name)."""

    name: models.SlugField[str] = models.SlugField(
        max_length=100, unique=True, help_text="Catalog key (app directory name)."
    )
    display_name: models.CharField[str] = models.CharField(max_length=200)
    description: models.CharField[str] = models.CharField(max_length=500, blank=True)
    repo: models.URLField[str] = models.URLField(blank=True)
    docs: models.URLField[str] = models.URLField(blank=True)
    license: models.CharField[str] = models.CharField(max_length=100, blank=True)
    tier: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        default=1, help_text="Test tier (distro breadth)."
    )
    requires_gpu: models.BooleanField[bool] = models.BooleanField(default=False)
    external: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="An outside service (SaaS) with no host of ours, e.g. a payment provider: its instances are "
        "accounts with no parent, named by hostname.",
    )

    # Resources (flat columns, not a blob): install vs runtime, in MiB / cores / GiB.
    default_port: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(null=True, blank=True)
    install_memory: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="MiB."
    )
    install_cores: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True, blank=True
    )
    runtime_memory: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="MiB."
    )
    runtime_cores: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True, blank=True
    )
    disk: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(null=True, blank=True, help_text="GiB.")

    # Lifecycle playbooks (paths relative to the ansible repo's application dir).
    playbook: models.CharField[str] = models.CharField(max_length=255, blank=True)
    init_playbook: models.CharField[str] = models.CharField(max_length=255, blank=True)
    customize_playbook: models.CharField[str] = models.CharField(max_length=255, blank=True)
    unlock_playbook: models.CharField[str] = models.CharField(max_length=255, blank=True)

    # Verification (about.json verification{}).
    health_endpoint: models.CharField[str] = models.CharField(max_length=255, blank=True)
    health_status_codes: ArrayField[list[int]] = ArrayField(
        models.PositiveSmallIntegerField(),
        default=list,
        blank=True,
        help_text="HTTP status codes treated as healthy.",
    )
    requires_database: models.BooleanField[bool] = models.BooleanField(default=False)
    database_type: models.CharField[str] = models.CharField(max_length=16, choices=DatabaseTypeChoices, blank=True)
    requires_cache: models.BooleanField[bool] = models.BooleanField(default=False)

    # HA (about.json/§7): the data-sync strategy + whether the type is fronted by an HAProxy
    # backup. Mirrors materialize these per HAMirror edge.
    ha_strategy: models.CharField[str] = models.CharField(
        max_length=32, choices=HAStrategyChoices, default=HAStrategyChoices.NONE
    )
    ingress_haproxy_backup: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="Register the mirror's edge as an HAProxy backup in the primary's pool."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "Service Catalog"
        verbose_name_plural = "Service Catalog"

    def __str__(self) -> str:
        return self.display_name or self.name

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:servicecatalog", args=[self.pk])

    def get_ha_strategy_color(self) -> str | None:
        return HAStrategyChoices.colors.get(self.ha_strategy)


class CatalogCredential(NetBoxModel):
    """A credential the type provisions at install (about.json ``credentials[]``). ``deploy_var`` is
    the ansible var the generated password is passed as; the value lives in OpenBao, never here."""

    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="credentials"
    )
    cred_id: models.CharField[str] = models.CharField(max_length=100, help_text="Credential id (e.g. admin_pass).")
    length: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        default=24, help_text="Generated length."
    )
    deploy_var: models.CharField[str] = models.CharField(
        max_length=200, help_text="Ansible deploy var the value is passed as."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "cred_id"]
        verbose_name = "Catalog Credential"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["catalog", "cred_id"], name="netbox_services_catalogcredential_unique"),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.cred_id}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogcredential", args=[self.pk])


class CatalogToken(NetBoxModel):
    """A token the type publishes after init (about.json ``provides_tokens``): ``name`` → the output
    var/file the init playbook writes. Consumers wire these in via ``Integration.requires_tokens``."""

    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="tokens"
    )
    name: models.CharField[str] = models.CharField(max_length=100, help_text="Token name (e.g. authentik_api_token).")
    output_var: models.CharField[str] = models.CharField(
        max_length=200, help_text="Init output var/file (or _ct_url sentinel)."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "name"]
        verbose_name = "Catalog Token"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["catalog", "name"], name="netbox_services_catalogtoken_unique"),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.name}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogtoken", args=[self.pk])


class CatalogSecondaryPort(NetBoxModel):
    """An additional listener the type opens beyond ``default_port`` (about.json
    ``verification.secondary_ports[]``). Realized per deployment as ``ipam.Service`` rows linked to
    the instance; this is the *type-level default*."""

    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="secondary_ports"
    )
    port: models.PositiveIntegerField[int] = models.PositiveIntegerField()
    protocol: models.CharField[str] = models.CharField(
        max_length=8, choices=ServiceProtocolChoices, default=ServiceProtocolChoices.PROTOCOL_TCP
    )
    name: models.CharField[str] = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "port"]
        verbose_name = "Catalog Secondary Port"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["catalog", "port", "protocol"],
                name="netbox_services_catalogsecondaryport_unique",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.port}/{self.protocol}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogsecondaryport", args=[self.pk])


class IntegrationCatalog(NetBoxModel):
    """An allowed integration of a consumer type (about.json ``integrations[]``) + its cardinality.
    ``type`` is the integration name; ``requires_service`` is the provider type. ``provider_scope`` /
    ``consumer_max`` bound the realized :class:`Integration` edges (validated, not DB-enforced)."""

    params: RelatedManager[IntegrationCatalogParam, QuerySet[IntegrationCatalogParam]]
    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="integration_catalog"
    )
    type: models.CharField[str] = models.CharField(max_length=100, help_text="Integration name (e.g. openbao).")
    requires_service: models.CharField[str] = models.CharField(max_length=100, help_text="Provider catalog name.")
    requires_tokens: ArrayField[list[str]] = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    playbook: models.CharField[str] = models.CharField(max_length=255, blank=True)
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)
    provider_scope: models.CharField[str] = models.CharField(
        max_length=16, choices=ProviderScopeChoices, default=ProviderScopeChoices.SHARED
    )
    consumer_max: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Max provider instances of this type a consumer may bind (null = unbounded)."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "type"]
        verbose_name = "Integration Catalog"
        verbose_name_plural = "Integration Catalog"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["catalog", "type"], name="netbox_services_integrationcatalog_unique"),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name} → {self.type}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:integrationcatalog", args=[self.pk])

    def get_provider_scope_color(self) -> str | None:
        return ProviderScopeChoices.colors.get(self.provider_scope)


class IntegrationCatalogParam(NetBoxModel):
    """A config param an integration *type* accepts (the typed schema for the per-edge params that
    today live inline in each ``integrate_*.yml``: SSO redirect URIs/scopes/claims, cache db-index,
    S3 bucket/prefix, SMTP from-address, …). ``default`` is the catalog default; an edge stores an
    :class:`IntegrationParam` row **only when it overrides** this (or for a required param with no
    default). ``secret`` ⇒ the value is an OpenBao path, never an inline value."""

    integration_catalog: models.ForeignKey[IntegrationCatalog] = models.ForeignKey(
        IntegrationCatalog, on_delete=models.CASCADE, related_name="params"
    )
    key: models.CharField[str] = models.CharField(
        max_length=100, help_text="Param key (e.g. redirect_uris, db_index, bucket)."
    )
    value_type: models.CharField[str] = models.CharField(max_length=16, choices=IntegrationParamValueTypeChoices)
    required: models.BooleanField[bool] = models.BooleanField(default=False)
    default: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Catalog default; an edge stores a row only when it overrides this."
    )
    secret: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="When set, the value is an OpenBao path, never an inline value."
    )
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["integration_catalog", "key"]
        verbose_name = "Integration Catalog Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["integration_catalog", "key"],
                name="netbox_services_integrationcatalogparam_unique_catalog_key",
            ),
        )

    def __str__(self) -> str:
        return f"{self.integration_catalog}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:integrationcatalogparam", args=[self.pk])

    def get_value_type_color(self) -> str | None:
        return IntegrationParamValueTypeChoices.colors.get(self.value_type)


class CatalogConfigParam(NetBoxModel):
    """A declarative config attribute a service *type* accepts (the typed schema for the service's
    OWN source-of-truthable config — listen address, worker count, feature flags, an admin email,
    an OpenBao path for an API key, …). This is the service-config analogue of
    :class:`IntegrationCatalogParam` (which types the per-*edge* integration params); it types the
    per-*instance* values stored in :class:`ServiceInstanceConfigValue`. ``default`` is the catalog
    default — an instance stores a row **only when it overrides** this (or for a required param with
    no default). ``secret`` ⇒ the value is an OpenBao path, never an inline value.
    ``provider_attr`` is the ``resource.attribute`` the in-house ``tofu-services`` provider maps this
    param onto. ``value_type`` reuses :class:`IntegrationParamValueTypeChoices` — the same
    typed-value domain (string / int / bool / url / list / map / float / secret)."""

    catalog_id: int
    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="config_params"
    )
    key: models.CharField[str] = models.CharField(
        max_length=100, help_text="Config attribute key (e.g. listen_addr, workers, admin_email)."
    )
    value_type: models.CharField[str] = models.CharField(max_length=16, choices=IntegrationParamValueTypeChoices)
    required: models.BooleanField[bool] = models.BooleanField(default=False)
    default: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Catalog default; an instance stores a row only when it overrides this.",
    )
    secret: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="When set, the value is an OpenBao path, never an inline value."
    )
    provider_attr: models.CharField[str] = models.CharField(
        max_length=200,
        blank=True,
        help_text="The resource.attribute the tofu-services provider maps this param onto.",
    )
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)
    mirror_mode: models.CharField[str] = models.CharField(
        max_length=8,
        choices=MirrorModeChoices,
        default=MirrorModeChoices.COPY,
        help_text="What an HA mirror instance stores for this param: the primary's value (copy), nothing (omit), "
        "or mirror_value (fixed).",
    )
    mirror_value: models.TextField[str] = models.TextField(
        blank=True, help_text="The mirror's value when mirror_mode is fixed."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "key"]
        verbose_name = "Catalog Config Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["catalog", "key"],
                name="netbox_services_catalogconfigparam_unique_catalog_key",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogconfigparam", args=[self.pk])

    def get_value_type_color(self) -> str | None:
        return IntegrationParamValueTypeChoices.colors.get(self.value_type)

    def get_mirror_mode_color(self) -> str | None:
        return MirrorModeChoices.colors.get(self.mirror_mode)

    def clean(self) -> None:
        super().clean()
        if self.mirror_mode == MirrorModeChoices.FIXED and self.secret:
            raise ValidationError(
                {"mirror_mode": "A secret param holds an OpenBao path; it cannot take a fixed mirror value."}
            )
        if self.mirror_mode != MirrorModeChoices.FIXED and self.mirror_value:
            raise ValidationError({"mirror_value": "mirror_value applies only when mirror_mode is fixed."})


class CatalogExtension(NetBoxModel):
    """A known/default extension (plugin / theme / app / module) of a service *type* — the
    catalog-level inventory used for optional defaults + validation. ``default_version`` is the
    version the type ships/pins by default; ``required`` marks an extension the type mandates. This
    is only the *known* set — an instance may still declare arbitrary extensions beyond it (see
    :class:`ServiceInstanceExtension`)."""

    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="extensions"
    )
    kind: models.CharField[str] = models.CharField(max_length=16, choices=ExtensionKindChoices)
    name: models.CharField[str] = models.CharField(
        max_length=200, help_text="Extension name (e.g. akismet, twentytwentyfour)."
    )
    default_version: models.CharField[str] = models.CharField(
        max_length=100, blank=True, help_text="Version the type ships/pins by default (blank = latest)."
    )
    required: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="The type mandates this extension."
    )
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "kind", "name"]
        verbose_name = "Catalog Extension"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["catalog", "kind", "name"],
                name="netbox_services_catalogextension_unique_catalog_kind_name",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.kind}/{self.name}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogextension", args=[self.pk])

    def get_kind_color(self) -> str | None:
        return ExtensionKindChoices.colors.get(self.kind)


class CatalogTestState(NetBoxModel):
    """Harness test result for a (catalog, distro): which lifecycle stages passed + telemetry. The
    harness (a Semaphore job) writes this back; it is the home of today's about.json ``state{}``."""

    integrations: RelatedManager[CatalogTestIntegration, QuerySet[CatalogTestIntegration]]
    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="test_states"
    )
    distro: models.CharField[str] = models.CharField(max_length=16, choices=DistroChoices)
    install: models.BooleanField[bool] = models.BooleanField(default=False)
    init: models.BooleanField[bool] = models.BooleanField(default=False)
    customize: models.BooleanField[bool] = models.BooleanField(default=False)
    unlock: models.BooleanField[bool] = models.BooleanField(default=False)
    peak_memory_mb: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(null=True, blank=True)
    peak_cpu_load: models.FloatField[float | None] = models.FloatField(null=True, blank=True)
    install_duration_s: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "distro"]
        verbose_name = "Catalog Test State"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["catalog", "distro"], name="netbox_services_catalogteststate_unique"),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name} [{self.distro}]"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogteststate", args=[self.pk])


class CatalogTestIntegration(NetBoxModel):
    """Per-provider integration test result within a :class:`CatalogTestState` (about.json
    ``state.{distro}.integrate.{provider}``)."""

    test_state: models.ForeignKey[CatalogTestState] = models.ForeignKey(
        CatalogTestState, on_delete=models.CASCADE, related_name="integrations"
    )
    provider_service: models.CharField[str] = models.CharField(max_length=100)
    passed: models.BooleanField[bool] = models.BooleanField(default=False)

    class Meta:
        ordering: ClassVar[list[str]] = ["test_state", "provider_service"]
        verbose_name = "Catalog Test Integration"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["test_state", "provider_service"],
                name="netbox_services_catalogtestintegration_unique",
            ),
        )

    def __str__(self) -> str:
        return f"{self.test_state}: {self.provider_service} = {self.passed}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogtestintegration", args=[self.pk])


# --------------------------------------------------------------------------- instance layer


class ServiceInstance(ContactsMixin, NetBoxModel):
    """A deployed app on a guest VM or raw-OS device — the row the ``tofu-services`` provider reads.
    ``parent`` is the install target (GFK → ``virtualization.virtualmachine`` | ``dcim.device``);
    ports are native ``ipam.Service`` rows linked via ``listeners`` (no port column here)."""

    catalog_id: int | None
    config_values: RelatedManager[ServiceInstanceConfigValue, QuerySet[ServiceInstanceConfigValue]]
    openbao_paths: RelatedManager[InstanceOpenBaoPath, QuerySet[InstanceOpenBaoPath]]
    vault_paths: RelatedManager[InstanceOpenBaoPath, QuerySet[InstanceOpenBaoPath]]
    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.PROTECT, related_name="instances"
    )
    parent_object_type_id: int | None
    parent_object_type: models.ForeignKey[Any | None] = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.PROTECT,
        related_name="+",
        limit_choices_to=PARENT_CT_LIMIT,
        null=True,
        blank=True,
    )
    parent_object_id: models.PositiveBigIntegerField[int | None] = models.PositiveBigIntegerField(null=True, blank=True)
    parent: GenericForeignKey = GenericForeignKey("parent_object_type", "parent_object_id")
    hostname: models.CharField[str] = models.CharField(max_length=255, blank=True)
    status: models.CharField[str] = models.CharField(
        max_length=20, choices=ServiceInstanceStatusChoices, default=ServiceInstanceStatusChoices.STAGED
    )
    actual_memory: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="MiB."
    )
    actual_cores: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(null=True, blank=True)
    actual_disk: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="GiB."
    )
    listeners: models.ManyToManyField[Any, Any] = models.ManyToManyField(
        "ipam.Service",
        related_name="service_instances",
        blank=True,
        help_text="The L4 listeners this instance exposes (ports live in IPAM).",
    )
    # Who it belongs to (G4, operator 2026-12-24 "Via tenancy"): an object permission constrained on
    # ``tenant`` (or ``instance__tenant`` for the records hung off an instance) limits a client to theirs.
    tenant_id: int | None
    tenant: models.ForeignKey[Tenant | None] = models.ForeignKey(
        "tenancy.Tenant",
        on_delete=models.PROTECT,
        related_name="service_instances",
        blank=True,
        null=True,
        help_text="The client this service belongs to.",
    )
    # NetBox's own owner (users.Owner), declared as NetBox 4.7's OwnerMixin declares it, with no reverse
    # accessor: 4.6's mixin adds one, which would give 4.6 and 4.7 different migration states (G3).
    owner_id: int | None
    owner: models.ForeignKey[Owner | None] = models.ForeignKey(
        "users.Owner", on_delete=models.PROTECT, related_name="+", blank=True, null=True
    )
    maintenance_window: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="The instance's maintenance window is open (ERPNext only: the stack sets the site's maintenance "
        "mode and allows reads during it).",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "hostname"]
        verbose_name = "Service Instance"
        indexes: tuple[models.Index, ...] = (
            models.Index(fields=["parent_object_type", "parent_object_id"], name="netbox_serv_parent__idx"),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name} @ {self.hostname or self.parent}"

    def clean(self) -> None:
        """A hosted service needs its install target; an external one (``catalog.external``, e.g. a
        payment provider's account) has none and is named by ``hostname``."""
        super().clean()
        has_parent = self.parent_object_type_id is not None or self.parent_object_id is not None
        if self.catalog_id is None:
            return
        if self.maintenance_window and self.catalog.name != ERPNEXT_CATALOG:
            raise ValidationError(
                {"maintenance_window": f"Only an {ERPNEXT_CATALOG} instance has a maintenance window."}
            )
        if self.catalog.external:
            if has_parent:
                raise ValidationError(
                    {"parent_object_type": f"{self.catalog.name} is external: its instances have no parent."}
                )
            if not self.hostname:
                raise ValidationError({"hostname": "An external instance is named by hostname (the account it is)."})
        elif self.parent_object_type_id is None or self.parent_object_id is None:
            raise ValidationError(
                {"parent_object_type": f"{self.catalog.name} instances need a parent (the VM or device they run on)."}
            )

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:serviceinstance", args=[self.pk])

    def get_status_color(self) -> str | None:
        return ServiceInstanceStatusChoices.colors.get(self.status)


class InstanceOpenBaoPath(NetBoxModel):
    """An OpenBao path reference for one of an instance's credentials / published tokens
    (about.json ``credentials``/``provides_tokens`` realized per instance). ``key`` is the logical
    name; ``path`` is the OpenBao location — never the secret value. ``field`` is the key inside
    that secret when it differs from ``key`` (a grammar leaf such as ``…/svc/<service>/admin`` holds
    ``password``, while the consumer reads it as ``admin_password``); blank means ``key``."""

    instance_id: int
    instance: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="openbao_paths"
    )
    key: models.CharField[str] = models.CharField(max_length=100, help_text="Logical credential/token name.")
    path: models.CharField[str] = models.CharField(
        max_length=255, help_text="OpenBao path (reference, never the secret)."
    )
    field: models.CharField[str] = models.CharField(
        max_length=100,
        blank=True,
        help_text="Key inside the secret at path, when it differs from key (blank = key).",
    )
    vault_id: int | None
    vault: models.ForeignKey[ServiceInstance | None] = models.ForeignKey(
        ServiceInstance,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="vault_paths",
        limit_choices_to={"catalog__name": OPENBAO_CATALOG},
        help_text="The OpenBao instance holding path, when it is not the owner's own vault "
        "(a cross-OU read). Blank = effective_vault's tenant rule.",
    )
    generator: models.CharField[str] = models.CharField(
        max_length=30,
        choices=InstanceOpenBaoPathGeneratorChoices,
        blank=True,
        default="",
        help_text="How the pipeline generates the value at path + effective field (alnum32, policy32, fernet32, "
        "ed25519, ed25519_public, bcrypt32, bcrypt32_password, tk_lower29), or config (a copy of the "
        "instance's <catalog>_<key> config value). "
        "Blank = supplied, never generated or overwritten. Pointers at one path + effective field "
        "may not name two different generators; blank beside a generator is allowed (the consumer "
        "checks whole-leaf marking). ed25519_public needs an ed25519 pointer at the same path, and "
        "bcrypt32_password a bcrypt32 pointer.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["instance", "key"]
        verbose_name = "Instance OpenBao Path"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["instance", "key"], name="netbox_services_instanceopenbaopath_unique"),
        )

    def __str__(self) -> str:
        return f"{self.instance}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:instanceopenbaopath", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        vault = self.vault
        if vault is not None and vault.catalog.name != OPENBAO_CATALOG:
            raise ValidationError({"vault": f"{self.vault} is not an {OPENBAO_CATALOG} instance."})
        if self.generator:
            field = self.effective_field
            clash = next(
                (
                    o
                    for o in InstanceOpenBaoPath.objects.filter(path=self.path)
                    .exclude(pk=self.pk)
                    .exclude(generator__in=("", self.generator))
                    if o.effective_field == field
                ),
                None,
            )
            if clash:
                raise ValidationError(
                    {
                        "generator": f"{clash} marks {self.path} [{field}] as {clash.generator}; "
                        f"pointers at one leaf field cannot name two generators."
                    }
                )
        needs = PAIRED_GENERATORS.get(self.generator)
        same_path = InstanceOpenBaoPath.objects.filter(path=self.path).exclude(pk=self.pk)
        if needs and not same_path.filter(generator=needs[0]).exists():
            raise ValidationError({"generator": f"{self.path} has {needs[1]}."})
        if self.generator == InstanceOpenBaoPathGeneratorChoices.CONFIG and self.instance_id:
            name = f"{self.instance.catalog.name}_{self.key}"
            if not ServiceInstanceConfigValue.objects.filter(instance_id=self.instance_id, param__key=name).exists():
                raise ValidationError(
                    {
                        "generator": f"{self.instance} has no {name} config value to copy into "
                        f"{self.path} [{self.effective_field}]."
                    }
                )

    @property
    def effective_field(self) -> str:
        """The key read inside the secret at ``path``: ``field``, else ``key``."""
        return self.field or self.key

    @property
    def effective_vault(self) -> ServiceInstance | None:
        """The vault that holds ``path``: ``vault`` when set, else the active openbao instance whose
        host has the same tenant as this instance's host, else the active one on an untenanted host
        (the operator's own vault). None when the rule finds no single vault. A client vault takes
        over its tenant's pointers when its instance goes active (the cutover switch)."""
        return self.vault or tenant_vault(host_tenant_id(self.instance.parent))


# A generator whose value derives from another's at the same path: (the one it needs, the error's words).
PAIRED_GENERATORS: dict[str, tuple[str, str]] = {
    InstanceOpenBaoPathGeneratorChoices.ED25519_PUBLIC: (
        InstanceOpenBaoPathGeneratorChoices.ED25519,
        "a public half but no ed25519 private key",
    ),
    InstanceOpenBaoPathGeneratorChoices.BCRYPT32_PASSWORD: (
        InstanceOpenBaoPathGeneratorChoices.BCRYPT32,
        "a bcrypt password but no bcrypt32 hash",
    ),
}


def host_tenant_id(host: object) -> int | None:
    return getattr(host, "tenant_id", None)


def tenant_vault(tenant_id: int | None) -> ServiceInstance | None:
    """The single active openbao instance for ``tenant_id`` (falling back to the untenanted one)."""
    vaults = [
        v
        for v in ServiceInstance.objects.filter(
            catalog__name=OPENBAO_CATALOG, status=ServiceInstanceStatusChoices.ACTIVE
        ).prefetch_related("parent")
    ]
    for tid in dict.fromkeys((tenant_id, None)):
        matches = [v for v in vaults if host_tenant_id(v.parent) == tid]
        if matches:
            return matches[0] if len(matches) == 1 else None
    return None


def validate_integration_cardinality(integration: Integration) -> None:
    """Shared cardinality + consistency check for an :class:`Integration`. Called by both
    ``Integration.clean()`` (form/serializer path) and the ``pre_save`` signal (the ORM/seeder/
    migration backstop). ``consumer_max`` is a count check and cannot be a DB constraint, so this
    is validation-only and can race under truly-concurrent writes (documented; acceptable)."""
    if integration.consumer_id and integration.provider_id and integration.consumer_id == integration.provider_id:
        raise ValidationError("A service cannot integrate with itself.")
    if not (integration.consumer_id and integration.provider_id and integration.type):
        return

    catalog_entry = IntegrationCatalog.objects.filter(
        catalog=integration.consumer.catalog, type=integration.type
    ).first()
    if catalog_entry is None:
        raise ValidationError(f"{integration.consumer.catalog.name} has no catalog integration '{integration.type}'.")
    if integration.provider.catalog.name != catalog_entry.requires_service:
        raise ValidationError(
            f"Integration '{integration.type}' requires a {catalog_entry.requires_service} provider, "
            f"got {integration.provider.catalog.name}."
        )

    # consumer_max limits how many *distinct providers* a consumer binds for this type. A re-save
    # of the same provider is a duplicate edge (caught by the unique constraint), not a new
    # binding, so exclude same-provider siblings — otherwise a duplicate trips this check before
    # the DB constraint can raise IntegrityError.
    siblings = Integration.objects.filter(consumer=integration.consumer, type=integration.type).exclude(
        provider_id=integration.provider_id
    )
    if integration.pk:
        siblings = siblings.exclude(pk=integration.pk)
    if catalog_entry.consumer_max is not None and siblings.count() >= catalog_entry.consumer_max:
        raise ValidationError(
            f"{integration.consumer} already binds {catalog_entry.consumer_max} '{integration.type}' "
            f"provider(s) (consumer_max reached)."
        )
    if catalog_entry.provider_scope == ProviderScopeChoices.DEDICATED:
        others = Integration.objects.filter(provider=integration.provider, type=integration.type)
        if integration.pk:
            others = others.exclude(pk=integration.pk)
        if others.exists():
            raise ValidationError(
                f"Provider {integration.provider} is dedicated for '{integration.type}' and already "
                f"serves another consumer."
            )


def _integration_catalog_entry(integration: Integration) -> IntegrationCatalog | None:
    """Resolve the consumer catalog's :class:`IntegrationCatalog` row for an edge's type (or None).
    An :class:`IntegrationParam` is validated against that entry's :class:`IntegrationCatalogParam`
    schema — the params an integration *type* accepts."""
    if not (integration.consumer_id and integration.type):
        return None
    return IntegrationCatalog.objects.filter(catalog=integration.consumer.catalog, type=integration.type).first()


def validate_integration_params(integration: Integration) -> None:
    """Completeness backstop: every required catalog param **without a default** must have an
    instance :class:`IntegrationParam` row on the edge. Guarded on ``pk`` — params can only exist
    once the edge does, so this validates on update (or an explicit re-clean), never blocking the
    edge's first create. Effective config = catalog defaults overlaid with the instance rows."""
    if not integration.pk:
        return
    entry = _integration_catalog_entry(integration)
    if entry is None:
        return
    present = set(integration.params.values_list("key", flat=True))
    missing = sorted(p.key for p in entry.params.filter(required=True) if not p.default and p.key not in present)
    if missing:
        raise ValidationError(f"Integration '{integration.type}' is missing required param(s): {', '.join(missing)}.")


class Integration(NetBoxModel):
    """A realized consumer→provider binding (the instance edge the catalog lacks). ``type`` matches
    the consumer catalog's :class:`IntegrationCatalog` entry, against which cardinality is checked."""

    consumer_id: int
    params: RelatedManager[IntegrationParam, QuerySet[IntegrationParam]]
    consumer: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="integrations_out"
    )
    provider_id: int
    provider: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="integrations_in"
    )
    type: models.CharField[str] = models.CharField(
        max_length=100, help_text="Integration name (matches the consumer's IntegrationCatalog)."
    )
    requires_tokens: ArrayField[list[str]] = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["consumer", "type", "provider"]
        verbose_name = "Integration"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["consumer", "type", "provider"], name="netbox_services_integration_unique"),
        )

    def __str__(self) -> str:
        return f"{self.consumer} → {self.type} → {self.provider}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:integration", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        validate_integration_cardinality(self)
        validate_integration_params(self)


def validate_integration_param_value(catalog_param: Any, value: str) -> None:
    """Parse-check an :class:`IntegrationParam.value` against its :class:`IntegrationCatalogParam`.
    A ``secret`` param (or legacy ``secret_ref`` type) must be an OpenBao **path reference** — it must
    contain ``/`` and must not look like an inline literal (a URL ``://`` or an email ``@``); an
    inline value there is rejected (secret *values* never live in NetBox). Otherwise the value must
    parse for its ``value_type`` (``int`` → ``int()``, finite ``float``, ``bool`` → true/false,
    ``url`` → scheme + host, ``map`` → newline-delimited unique ``key=value`` entries).
    ``string`` / ``list`` carry no structural constraint (``list`` order is preserved by its
    newline-delimited storage)."""
    is_secret = catalog_param.secret or catalog_param.value_type in {
        IntegrationParamValueTypeChoices.SECRET,
        IntegrationParamValueTypeChoices.SECRET_REF,
    }
    if is_secret:
        if "://" in value or "@" in value or "/" not in value:
            raise ValidationError(
                f"Param '{catalog_param.key}' is a secret: store an OpenBao path reference "
                f"(must contain '/', never an inline value), got '{value}'."
            )
        return
    value_type = catalog_param.value_type
    if value_type == IntegrationParamValueTypeChoices.INT:
        try:
            int(value)
        except (TypeError, ValueError):
            raise ValidationError(f"Param '{catalog_param.key}' must be an integer, got '{value}'.")
    elif value_type == IntegrationParamValueTypeChoices.BOOL:
        if value.strip().lower() not in {"true", "false"}:
            raise ValidationError(f"Param '{catalog_param.key}' must be 'true' or 'false', got '{value}'.")
    elif value_type == IntegrationParamValueTypeChoices.URL:
        parsed = urlparse(value)
        if not (parsed.scheme and parsed.netloc):
            raise ValidationError(f"Param '{catalog_param.key}' must be a URL with a scheme, got '{value}'.")
    elif value_type == IntegrationParamValueTypeChoices.FLOAT:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            raise ValidationError(f"Param '{catalog_param.key}' must be a float, got '{value}'.")
        if not isfinite(parsed):
            raise ValidationError(f"Param '{catalog_param.key}' must be a finite float, got '{value}'.")
    elif value_type == IntegrationParamValueTypeChoices.MAP:
        entries = value.splitlines()
        if any("=" not in entry or not entry.split("=", 1)[0].strip() for entry in entries):
            raise ValidationError(
                f"Param '{catalog_param.key}' must be a newline-delimited key=value map, got '{value}'."
            )
        keys = [entry.split("=", 1)[0].strip() for entry in entries]
        if len(keys) != len(set(keys)):
            raise ValidationError(f"Param '{catalog_param.key}' map keys must be unique, got '{value}'.")


def validate_integration_param(param: IntegrationParam) -> None:
    """Every :class:`IntegrationParam` key must be a declared :class:`IntegrationCatalogParam` for
    the edge's integration type (resolved via the consumer catalog's :class:`IntegrationCatalog`),
    and its ``value`` must satisfy :func:`validate_integration_param_value`."""
    if not (param.integration_id and param.key):
        return
    entry = _integration_catalog_entry(param.integration)
    if entry is None:
        raise ValidationError(
            f"Integration '{param.integration.type}' has no catalog entry; cannot validate param '{param.key}'."
        )
    catalog_param = IntegrationCatalogParam.objects.filter(integration_catalog=entry, key=param.key).first()
    if catalog_param is None:
        raise ValidationError(f"'{param.key}' is not a declared param of integration '{param.integration.type}'.")
    validate_integration_param_value(catalog_param, param.value)


class IntegrationParam(NetBoxModel):
    """A per-edge config param value on ONE :class:`Integration` — the instance-level SoT for the
    parameters that today live inline in each ``integrate_*.yml``. Stored **only on override** of
    the catalog default (or for a required param with no default); the consumer merges catalog
    defaults with these rows for the effective config. ``value`` is rendered per the matched
    :class:`IntegrationCatalogParam`'s ``value_type`` (``list`` = newline-delimited, order
    preserved; ``map`` = newline-delimited ``key=value``; ``secret`` = OpenBao path reference,
    never the secret value)."""

    integration_id: int
    integration: models.ForeignKey[Integration] = models.ForeignKey(
        Integration, on_delete=models.CASCADE, related_name="params"
    )
    key: models.CharField[str] = models.CharField(
        max_length=100, help_text="Matches an IntegrationCatalogParam.key for the edge's type."
    )
    value: models.CharField[str] = models.CharField(
        max_length=255,
        help_text="Rendered per value_type (list/map = newline-delimited; secret = OpenBao path).",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["integration", "key"]
        verbose_name = "Integration Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["integration", "key"], name="netbox_services_integrationparam_unique_integration_key"
            ),
        )

    def __str__(self) -> str:
        return f"{self.integration}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:integrationparam", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        validate_integration_param(self)


def validate_service_instance_config_value(config_value: ServiceInstanceConfigValue) -> None:
    """Validate a :class:`ServiceInstanceConfigValue`. The referenced :class:`CatalogConfigParam`
    must belong to the **instance's own service type** (an instance may only override config params
    declared on its catalog), and its ``value`` must satisfy the param's typed contract via
    :func:`validate_integration_param_value` (the shared typed-value validator: ``int`` and finite
    ``float`` parse, ``bool`` is true/false, ``url`` has a scheme + host, ``map`` is flat
    newline-delimited key/value data, and a ``secret`` param must be an OpenBao path reference —
    never an inline value)."""
    if not (config_value.instance_id and config_value.param_id):
        return
    if config_value.param.catalog_id != config_value.instance.catalog_id:
        raise ValidationError(
            f"Config param '{config_value.param.key}' belongs to {config_value.param.catalog.name}, "
            f"not the instance's service type {config_value.instance.catalog.name}."
        )
    validate_integration_param_value(config_value.param, config_value.value)


class ServiceInstanceConfigValue(NetBoxModel):
    """A per-instance override of ONE of a service type's declarative config attributes — the
    instance-level SoT for the parameters typed by :class:`CatalogConfigParam`. Stored **only on
    override** of the catalog default (or for a required param with no default); the provider merges
    catalog defaults with these rows for the effective config. ``value`` is rendered per the linked
    :class:`CatalogConfigParam`'s ``value_type`` (``list`` = newline-delimited, order preserved;
    a ``secret`` param = OpenBao path reference, never the secret value). This is the service-config
    analogue of :class:`IntegrationParam` (the per-edge override)."""

    instance_id: int
    instance: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="config_values"
    )
    param_id: int
    param: models.ForeignKey[CatalogConfigParam] = models.ForeignKey(
        CatalogConfigParam, on_delete=models.CASCADE, related_name="instance_values"
    )
    value: models.TextField[str] = models.TextField(
        help_text="Rendered per value_type (list = newline-delimited; secret = OpenBao path). Unbounded, so a "
        "whole config file (e.g. an adopted site's live vhost) fits exactly."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["instance", "param"]
        verbose_name = "Service Instance Config Value"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["instance", "param"],
                name="netbox_services_serviceinstanceconfigvalue_unique_instance_param",
            ),
        )

    def __str__(self) -> str:
        return f"{self.instance}: {self.param.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:serviceinstanceconfigvalue", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        validate_service_instance_config_value(self)


class ServiceInstanceExtension(NetBoxModel):
    """THE per-instance declared extension inventory — one row per installed plugin / theme / app /
    module on a :class:`ServiceInstance`. Arbitrary: any extension may be installed on any instance,
    so this deliberately does **not** FK a :class:`CatalogExtension` (the catalog set is only the
    known/default subset). ``version`` blank ⇒ track latest; ``enabled`` toggles activation without
    removal; ``managed`` marks whether the ``tofu-services`` provider owns this extension's
    lifecycle (vs. an out-of-band install the SoT merely records)."""

    instance: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="extensions"
    )
    kind: models.CharField[str] = models.CharField(max_length=16, choices=ExtensionKindChoices)
    name: models.CharField[str] = models.CharField(
        max_length=200, help_text="Extension name (e.g. akismet, twentytwentyfour)."
    )
    version: models.CharField[str] = models.CharField(
        max_length=100, blank=True, help_text="Pinned version (blank = track latest)."
    )
    source_url: models.URLField[str] = models.URLField(
        blank=True,
        help_text="Repository the extension is fetched from, when it is not in the service's default source "
        "(e.g. a Frappe app outside github.com/frappe). Blank = the service's default source.",
    )
    branch: models.CharField[str] = models.CharField(
        max_length=100,
        blank=True,
        help_text="Branch fetched from the source (blank = the service's default branch).",
    )
    module: models.CharField[str] = models.CharField(
        max_length=100,
        blank=True,
        help_text="Import/app name when it differs from name (e.g. a NetBox plugin's Django app label). Blank = name.",
    )
    position: models.PositiveSmallIntegerField[int | None] = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        help_text="Load order among this instance's extensions of the same kind (e.g. NetBox PLUGINS order). "
        "Blank = unordered.",
    )
    enabled: models.BooleanField[bool] = models.BooleanField(
        default=True, help_text="Extension is activated on the instance."
    )
    managed: models.BooleanField[bool] = models.BooleanField(
        default=True, help_text="The tofu-services provider owns this extension's lifecycle."
    )
    install_tier: models.CharField[str] = models.CharField(
        max_length=16,
        choices=ExtensionInstallTierChoices,
        blank=True,
        help_text="Where the extension installs in its service's dependency order (framework, site, dependent, "
        "last, after_last). Blank = no install order, or not installed yet.",
    )
    moves_together: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="The app's commit moves with the instance's other such apps, as one set, not on its own.",
    )
    required_asset_keys: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=100),
        default=list,
        blank=True,
        help_text="Asset keys the build must produce for this app.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["instance", "kind", "name"]
        verbose_name = "Service Instance Extension"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["instance", "kind", "name"],
                name="netbox_services_serviceinstanceextension_unique_instance_kind_name",
            ),
        )

    def __str__(self) -> str:
        return f"{self.instance}: {self.kind}/{self.name}"

    def clean(self) -> None:
        """Moving with the set and required asset keys describe an app's build: only an ``app`` has them."""
        super().clean()
        errors = {
            field: f"Only an app {message}."
            for field, set_, message in (
                ("moves_together", self.moves_together, "moves with the set"),
                ("required_asset_keys", bool(self.required_asset_keys), "has required asset keys"),
            )
            if set_ and self.kind != ExtensionKindChoices.APP
        }
        keys = list(self.required_asset_keys)
        if "required_asset_keys" not in errors and (len(set(keys)) != len(keys) or not all(k.strip() for k in keys)):
            errors["required_asset_keys"] = "List each asset key once, none blank."
        if errors:
            raise ValidationError(errors)

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:serviceinstanceextension", args=[self.pk])

    def get_kind_color(self) -> str | None:
        return ExtensionKindChoices.colors.get(self.kind)


class HAMirror(NetBoxModel):
    """A mirror→primary HA pairing for one service (e.g. the mirror WordPress → the primary
    WordPress). The reconciler reads ``mirror.catalog.ha_strategy`` to pick the mechanism; both
    instances must be the same catalog type."""

    mirror_id: int
    mirror: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="ha_mirror_of"
    )
    primary_id: int
    primary: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="ha_mirrors"
    )
    active_node: models.CharField[str] = models.CharField(
        max_length=16,
        choices=HAActiveNodeChoices,
        default=HAActiveNodeChoices.PRIMARY,
        help_text="Which node serves; the other pulls content from it.",
    )
    cloudflare_lb: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="The pair sits behind the Cloudflare load balancer.",
    )
    seeded: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="The mirror holds the primary's data (seed restore done), so replication may run both ways.",
    )
    mirror_serves_web: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="The mirror is set up to answer the service's web requests (its own web and app "
        "config, pointed at its local copy), so it can take the visitors when the primary "
        "is down or switched over. Off: the mirror only holds the data.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["primary", "mirror"]
        verbose_name = "HA Mirror"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["mirror", "primary"], name="netbox_services_hamirror_unique"),
        )

    def __str__(self) -> str:
        return f"{self.mirror} ⇒ mirror of {self.primary}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hamirror", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        if self.mirror_id and self.primary_id:
            if self.mirror_id == self.primary_id:
                raise ValidationError("A service instance cannot be its own HA mirror.")
            if self.mirror.catalog_id != self.primary.catalog_id:
                raise ValidationError("HA mirror and primary must be the same service type.")


class HAMirrorPolicy(NetBoxModel):
    """The rule that derives a primary guest's HA mirror (``ha_derive.derive_mirror``). A guest in
    ``source_cluster`` whose name starts with ``source_name_prefix`` gets a mirror guest named
    ``mirror_name_prefix`` + the rest of its name in ``target_cluster``: VMID = the primary's +
    ``vmid_offset``; one interface ``interface_name`` on ``vlan`` with ``gateway``; its address is the
    primary's host offset inside ``prefix`` (203.0.113.20/25 → 198.18.0.20/24). The mirror carries one
    instance of each primary instance whose catalog is in ``catalogs``, with config values per
    ``CatalogConfigParam.mirror_mode``, an :class:`HAMirror` row for each catalog whose
    ``ha_strategy`` is not none, and, for MariaDB master-master, the netbox-database server,
    replication (``replication_name_prefix`` + key + ``-replication``) and node rows. Deriving creates
    and syncs; it never deletes a mirror or changes a mirror guest's status."""

    name: models.CharField[str] = models.CharField(max_length=100, unique=True)
    enabled: models.BooleanField[bool] = models.BooleanField(default=True)
    source_cluster_id: int
    source_cluster: models.ForeignKey[Any] = models.ForeignKey(
        "virtualization.Cluster", on_delete=models.PROTECT, related_name="+", help_text="Where primaries run."
    )
    source_name_prefix: models.CharField[str] = models.CharField(
        max_length=64, help_text="Primary guest name prefix, e.g. prod-wp-."
    )
    mirror_name_prefix: models.CharField[str] = models.CharField(
        max_length=64, help_text="Mirror guest name prefix, e.g. mirror-wp-."
    )
    vmid_offset: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        help_text="Mirror VMID = primary VMID + this (320 + 10700 = 11020)."
    )
    target_cluster_id: int
    target_cluster: models.ForeignKey[Any] = models.ForeignKey(
        "virtualization.Cluster", on_delete=models.PROTECT, related_name="+", help_text="Where mirrors run."
    )
    target_device: models.ForeignKey[Any | None] = models.ForeignKey(
        "dcim.Device",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        help_text="The mirror guest's host device in the target cluster.",
    )
    interface_name: models.CharField[str] = models.CharField(max_length=64, default="eth0")
    vlan_id: int
    vlan: models.ForeignKey[Any] = models.ForeignKey("ipam.VLAN", on_delete=models.PROTECT, related_name="+")
    prefix_id: int
    prefix: models.ForeignKey[Any] = models.ForeignKey("ipam.Prefix", on_delete=models.PROTECT, related_name="+")
    gateway: models.GenericIPAddressField[str] = models.GenericIPAddressField(
        protocol="IPv4", help_text="Set explicitly on every mirror interface."
    )
    catalogs: models.ManyToManyField[ServiceCatalog, Any] = models.ManyToManyField(
        ServiceCatalog, related_name="+", help_text="Services the mirror carries."
    )
    replication_name_prefix: models.CharField[str] = models.CharField(max_length=64, blank=True, default="wp-")
    replication_semi_sync: models.BooleanField[bool] = models.BooleanField(default=True)
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "HA Mirror Policy"
        verbose_name_plural = "HA Mirror Policies"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hamirrorpolicy", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        if (
            self.source_cluster_id
            and self.source_cluster_id == self.target_cluster_id
            and self.source_name_prefix == self.mirror_name_prefix
        ):
            raise ValidationError("A mirror must differ from its primary in cluster or name prefix.")
        if self.prefix_id and self.gateway and IPAddress(self.gateway) not in self.prefix.prefix:
            raise ValidationError({"gateway": f"{self.gateway} is outside {self.prefix.prefix}."})
        if self.prefix_id and self.vlan_id and self.prefix.vlan_id not in (None, self.vlan_id):
            raise ValidationError({"prefix": f"{self.prefix.prefix} is on another VLAN than {self.vlan}."})

    def matches(self, vm: VirtualMachine) -> bool:
        """True when ``vm`` is a primary this policy mirrors."""
        return self.enabled and vm.cluster_id == self.source_cluster_id and vm.name.startswith(self.source_name_prefix)

    def mirror_name(self, vm: VirtualMachine) -> str:
        return self.mirror_name_prefix + vm.name[len(self.source_name_prefix) :]


# --------------------------------------------------------------------------- host-role layer


class HostRole(NetBoxModel):
    """A scoped ansible role/task-file catalog entry — the host-level analogue of
    :class:`ServiceCatalog`, applied to a target regardless of which (if any) application also
    runs there. ``name`` is the stable catalog key; ``playbook`` is the task-file/playbook path
    relative to the ansible repo (e.g. ``common/baremetal/install_fail2ban.yml``); ``ansible_tags``
    scopes which tagged block(s) of a shared playbook to run when the role is one of several tagged
    sections rather than its own file. ``idempotent`` documents whether a re-apply is a safe no-op
    (the consuming tofu module's contract with the operator; not enforced here)."""

    name: models.SlugField[str] = models.SlugField(
        max_length=100, unique=True, help_text="Catalog key (ansible role/task-file identifier)."
    )
    display_name: models.CharField[str] = models.CharField(max_length=200)
    description: models.CharField[str] = models.CharField(max_length=500, blank=True)
    playbook: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Task-file/playbook path relative to the ansible repo.",
    )
    ansible_tags: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=100),
        default=list,
        blank=True,
        help_text="ansible-playbook --tags scope, when the role is a tagged block of a shared playbook.",
    )
    idempotent: models.BooleanField[bool] = models.BooleanField(
        default=True, help_text="Safe to re-apply without side effects."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "Host Role"

    def __str__(self) -> str:
        return self.display_name or self.name

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hostrole", args=[self.pk])


class RotationPolicy(NetBoxModel):
    """Run intent for one service-owned secret rotation: rotate ``secret_kind`` at ``openbao_path``
    on ``cadence_days`` (or on-demand only, when null), fanning the update out to every declared
    ``consumers`` instance before recording completion. NetBox stores only the OpenBao path and
    orchestration metadata — never the secret value.

    ``host_role`` (not a bare ``playbook`` string) is the atomic unit that performs the rotation:
    an FK reuses the same referential integrity + typed :class:`HostRoleParam` var schema every
    other host-level operation in this file already gets, instead of a stringly-typed path that can
    drift or typo (mirrors why ``Integration``/``HAMirror`` are FKs, not name strings). It is
    **nullable** so a rotation can be declared as intent (a secret that must eventually rotate,
    with a cadence or not) before its automation exists — the SoT-first pattern used elsewhere in
    this plugin (e.g. a required catalog param with no default yet)."""

    instance: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance, on_delete=models.CASCADE, related_name="rotation_policies"
    )
    name: models.SlugField[str] = models.SlugField(max_length=100)
    secret_kind: models.CharField[str] = models.CharField(max_length=32, choices=SecretKindChoices)
    openbao_path: models.CharField[str] = models.CharField(max_length=255)
    cadence_days: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="Null = on-demand/manual only."
    )
    last_rotated_at: models.DateTimeField[datetime | None] = models.DateTimeField(null=True, blank=True)
    next_due_at: models.DateTimeField[datetime | None] = models.DateTimeField(null=True, blank=True)
    trigger_version: models.PositiveBigIntegerField[int] = models.PositiveBigIntegerField(
        default=0,
        help_text="Incremented to force an out-of-cadence run; automation writes it back.",
    )
    host_role: models.ForeignKey[HostRole | None] = models.ForeignKey(
        HostRole,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="rotation_policies",
        help_text="The atomic rotate_*.yml role that performs this. Null = no automation yet (on-demand only).",
    )
    consumers: models.ManyToManyField[ServiceInstance, Any] = models.ManyToManyField(
        ServiceInstance,
        related_name="consumed_rotation_policies",
        blank=True,
        help_text="Every instance that must be updated in lockstep when this secret rotates.",
    )
    semaphore_schedule_ref: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Semaphore schedule id/name driving cadence_days (blank = unscheduled).",
    )
    enabled: models.BooleanField[bool] = models.BooleanField(default=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["instance", "name"]
        verbose_name = "Rotation Policy"
        verbose_name_plural = "Rotation Policies"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["instance", "name"], name="netbox_services_rotationpolicy_unique_instance_name"
            ),
        )

    def __str__(self) -> str:
        return f"{self.instance}: {self.name}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:rotationpolicy", args=[self.pk])

    def get_secret_kind_color(self) -> str | None:
        return SecretKindChoices.colors.get(self.secret_kind)

    def clean(self) -> None:
        super().clean()
        if "://" in self.openbao_path or "@" in self.openbao_path or "/" not in self.openbao_path:
            raise ValidationError("openbao_path must be an OpenBao path reference, never an inline secret or URL.")
        if self.next_due_at and not self.cadence_days:
            raise ValidationError("next_due_at requires cadence_days; leave both blank for on-demand rotation.")
        if self.last_rotated_at and self.next_due_at and self.next_due_at <= self.last_rotated_at:
            raise ValidationError("next_due_at must be later than last_rotated_at.")


class HostRoleParam(NetBoxModel):
    """A typed var a host role accepts — the :class:`CatalogConfigParam` analogue for
    :class:`HostRole`. ``default`` is the catalog default; a :class:`HostRoleAssignment` stores a
    :class:`HostRoleAssignmentVar` row **only when it overrides** this (or for a required param with
    no default). ``secret`` ⇒ the value is a ``secret_ref`` (OpenBao path), never inline."""

    role_id: int
    role: models.ForeignKey[HostRole] = models.ForeignKey(HostRole, on_delete=models.CASCADE, related_name="params")
    key: models.CharField[str] = models.CharField(
        max_length=100, help_text="Var key (e.g. wordpress_php_disable_functions)."
    )
    value_type: models.CharField[str] = models.CharField(max_length=16, choices=IntegrationParamValueTypeChoices)
    required: models.BooleanField[bool] = models.BooleanField(default=False)
    default: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Catalog default; an assignment stores a row only when it overrides this.",
    )
    secret: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="When set, the value is a secret_ref (OpenBao path), never an inline value."
    )
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["role", "key"]
        verbose_name = "Host Role Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["role", "key"], name="netbox_services_hostroleparam_unique_role_key"),
        )

    def __str__(self) -> str:
        return f"{self.role.name}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hostroleparam", args=[self.pk])

    def get_value_type_color(self) -> str | None:
        return IntegrationParamValueTypeChoices.colors.get(self.value_type)


class HostRoleAssignment(NetBoxModel):
    """Which target — a guest VM or a raw-OS device — runs a :class:`HostRole`, and in what apply
    order among the target's other assignments. ``target`` follows the same GFK pattern as
    :attr:`ServiceInstance.parent` (limited to ``dcim.Device`` | ``virtualization.VirtualMachine`` via
    the shared :data:`PARENT_CT_LIMIT`); a role is unrelated to any particular :class:`ServiceInstance`
    on the same target — it applies at the host/OS level regardless of which app(s) run there."""

    role_id: int
    role: models.ForeignKey[HostRole] = models.ForeignKey(
        HostRole, on_delete=models.PROTECT, related_name="assignments"
    )
    target_object_type: models.ForeignKey[Any] = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.PROTECT,
        related_name="+",
        limit_choices_to=PARENT_CT_LIMIT,
    )
    target_object_id: models.PositiveBigIntegerField[int] = models.PositiveBigIntegerField()
    target: GenericForeignKey = GenericForeignKey("target_object_type", "target_object_id")
    order: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        default=0, help_text="Apply ordering among this target's assignments (ascending)."
    )
    enabled: models.BooleanField[bool] = models.BooleanField(default=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["target_object_type", "target_object_id", "order", "role"]
        verbose_name = "Host Role Assignment"
        indexes: tuple[models.Index, ...] = (
            models.Index(fields=["target_object_type", "target_object_id"], name="netbox_serv_hr_target_idx"),
        )
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["target_object_type", "target_object_id", "role"],
                name="netbox_services_hostroleassignment_unique_target_role",
            ),
        )

    def __str__(self) -> str:
        return f"{self.target} → {self.role}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hostroleassignment", args=[self.pk])


def validate_host_role_assignment_var(assignment_var: HostRoleAssignmentVar) -> None:
    """Validate a :class:`HostRoleAssignmentVar`. The referenced :class:`HostRoleParam` must belong
    to the assignment's **own role** (an assignment may only override params declared on its role),
    and its ``value`` must satisfy the param's typed contract via
    :func:`validate_integration_param_value` (the shared typed-value validator)."""
    if not (assignment_var.assignment_id and assignment_var.param_id):
        return
    if assignment_var.param.role_id != assignment_var.assignment.role_id:
        raise ValidationError(
            f"Var param '{assignment_var.param.key}' belongs to role {assignment_var.param.role.name}, "
            f"not the assignment's role {assignment_var.assignment.role.name}."
        )
    validate_integration_param_value(assignment_var.param, assignment_var.value)


class HostRoleAssignmentVar(NetBoxModel):
    """A per-assignment override of ONE of a role's typed vars — the instance-level SoT for the
    parameters typed by :class:`HostRoleParam`. Stored **only on override** of the catalog default
    (or for a required param with no default); the consuming tofu module merges catalog defaults with
    these rows for the effective ``ansible_role`` vars. ``value`` is rendered per the linked
    :class:`HostRoleParam`'s ``value_type`` (``list`` = newline-delimited, order preserved; a
    ``secret`` param = OpenBao path reference, never the secret value). This is the host-role
    analogue of :class:`ServiceInstanceConfigValue`."""

    assignment_id: int
    assignment: models.ForeignKey[HostRoleAssignment] = models.ForeignKey(
        HostRoleAssignment, on_delete=models.CASCADE, related_name="vars"
    )
    param_id: int
    param: models.ForeignKey[HostRoleParam] = models.ForeignKey(
        HostRoleParam, on_delete=models.CASCADE, related_name="assignment_values"
    )
    value: models.CharField[str] = models.CharField(
        max_length=255, help_text="Rendered per value_type (list = newline-delimited; secret = OpenBao path)."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["assignment", "param"]
        verbose_name = "Host Role Assignment Var"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["assignment", "param"],
                name="netbox_services_hostroleassignmentvar_unique_assignment_param",
            ),
        )

    def __str__(self) -> str:
        return f"{self.assignment}: {self.param.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:hostroleassignmentvar", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        validate_host_role_assignment_var(self)


# --------------------------------------------------------------------- MCP companion layer


class CatalogMcpServer(NetBoxModel):
    """An **MCP companion server** a service *type* can have bolted on — the catalog half of the
    companion pattern (e.g. ``netbox-mcp-server`` for the NetBox catalog entry, ``semaphore-mcp``
    for Semaphore). Declares what the companion *is*; :class:`McpServer` declares that a specific
    instance runs one.

    Deliberately **not** a :class:`CatalogExtension`: an extension is an in-process add-on installed
    *into* the app (a WordPress plugin, a NetBox plugin) with only kind/name/version. A companion is
    a **separate daemon** with its own upstream source, its own listener, its own credential, its own
    unit lifecycle and its own trust level — genuinely divergent behaviour, so it gets its own thin
    pair rather than being forced into the extension model.

    ``source`` is a *reference* (repo URL / package name / image), never vendored content."""

    catalog_id: int
    catalog: models.ForeignKey[ServiceCatalog] = models.ForeignKey(
        ServiceCatalog, on_delete=models.CASCADE, related_name="mcp_servers"
    )
    name: models.CharField[str] = models.CharField(max_length=200, help_text="Companion name (e.g. netbox-mcp-server).")
    source_type: models.CharField[str] = models.CharField(max_length=16, choices=McpSourceTypeChoices)
    source: models.CharField[str] = models.CharField(
        max_length=255, help_text="Reference only: repo URL, PyPI package, or OCI image."
    )
    default_version: models.CharField[str] = models.CharField(
        max_length=100, blank=True, help_text="Version the type pins by default (blank = latest)."
    )
    transport: models.CharField[str] = models.CharField(
        max_length=16, choices=McpTransportChoices, default=McpTransportChoices.HTTP
    )
    default_port: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Conventional port for http transport. Advisory only — the realized listener is an "
        "ipam.Service on the McpServer row, never a port column here.",
    )
    capability: models.CharField[str] = models.CharField(
        max_length=16,
        choices=McpCapabilityChoices,
        default=McpCapabilityChoices.READ_ONLY,
        help_text="Trust level over the fronted service. Upstream read-only servers MUST stay read_only.",
    )
    upstream_url: models.URLField[str] = models.URLField(blank=True, help_text="Project homepage, for provenance.")
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog", "name"]
        verbose_name = "Catalog MCP Server"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["catalog", "name"],
                name="netbox_services_catalogmcpserver_unique_catalog_name",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog.name}: {self.name}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogmcpserver", args=[self.pk])

    def get_transport_color(self) -> str | None:
        return McpTransportChoices.colors.get(self.transport)

    def get_capability_color(self) -> str | None:
        return McpCapabilityChoices.colors.get(self.capability)

    def get_source_type_color(self) -> str | None:
        return McpSourceTypeChoices.colors.get(self.source_type)

    def clean(self) -> None:
        super().clean()
        if self.transport == McpTransportChoices.STDIO and self.default_port:
            raise ValidationError("A stdio companion has no listener; leave default_port unset.")


class CatalogMcpServerParam(NetBoxModel):
    """A config/env param an MCP companion *type* accepts — the typed schema for the knobs that
    would otherwise become an untyped env blob (``ENABLE_PLUGIN_DISCOVERY``, ``LOG_LEVEL``,
    ``VERIFY_SSL``, …). Exact sibling of :class:`IntegrationCatalogParam`: ``default`` is the catalog
    default and an instance stores an :class:`McpServerParam` row **only when it overrides** it (or
    for a required param with no default). ``secret`` ⇒ the value is an OpenBao path reference."""

    catalog_mcp: models.ForeignKey[CatalogMcpServer] = models.ForeignKey(
        CatalogMcpServer, on_delete=models.CASCADE, related_name="params"
    )
    key: models.CharField[str] = models.CharField(max_length=100, help_text="Param key (e.g. ENABLE_PLUGIN_DISCOVERY).")
    value_type: models.CharField[str] = models.CharField(max_length=16, choices=IntegrationParamValueTypeChoices)
    required: models.BooleanField[bool] = models.BooleanField(default=False)
    default: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Catalog default; an instance stores a row only when it overrides this.",
    )
    secret: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="When set, the value is an OpenBao path, never an inline value."
    )
    description: models.CharField[str] = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["catalog_mcp", "key"]
        verbose_name = "Catalog MCP Server Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["catalog_mcp", "key"],
                name="netbox_services_catalogmcpserverparam_unique_catalog_mcp_key",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog_mcp}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:catalogmcpserverparam", args=[self.pk])

    def get_value_type_color(self) -> str | None:
        return IntegrationParamValueTypeChoices.colors.get(self.value_type)


def validate_mcp_server(mcp_server: McpServer) -> None:
    """Validate an :class:`McpServer`. The companion's catalog entry must belong to the **fronted
    instance's own service type** (you cannot bolt Semaphore's companion onto NetBox), and an
    ``http`` companion must reference a token key that exists on the fronted instance so the unit
    has a credential to start with. ``stdio`` companions take no listener."""
    if not (mcp_server.service_instance_id and mcp_server.catalog_mcp_id):
        return
    instance_catalog_id = mcp_server.service_instance.catalog_id
    if mcp_server.catalog_mcp.catalog_id != instance_catalog_id:
        raise ValidationError(
            f"MCP companion '{mcp_server.catalog_mcp.name}' is declared on service type "
            f"'{mcp_server.catalog_mcp.catalog}', not on this instance's type "
            f"'{mcp_server.service_instance.catalog}'."
        )
    transport = mcp_server.transport or mcp_server.catalog_mcp.transport
    for field in ("token_key", "auth_token_key"):
        key = getattr(mcp_server, field, "")
        if not key:
            continue
        if not mcp_server.service_instance.openbao_paths.filter(key=key).exists():
            raise ValidationError(
                f"{field} '{key}' is not an InstanceOpenBaoPath key on the fronted instance "
                f"'{mcp_server.service_instance}'."
            )
    if transport == McpTransportChoices.STDIO and mcp_server.bind_address:
        raise ValidationError("A stdio companion has no listener; leave bind_address unset.")


class McpServer(NetBoxModel):
    """THE bolt-on resource: one MCP companion daemon running alongside ONE
    :class:`ServiceInstance`, in its own right — its own version, listener, credential references
    and unit lifecycle. This is the row the ``tofu-services`` ``mcp_server`` resource reads to
    realize the venv + systemd unit.

    Ports are **native ``ipam.Service`` rows** linked via ``listeners``, exactly as on
    :class:`ServiceInstance` — no port column here. Secret *values* never live here: ``token_key``
    and ``auth_token_key`` name :class:`InstanceOpenBaoPath` keys on the fronted instance, so the
    companion reuses the service's existing credential records instead of duplicating them."""

    service_instance_id: int
    service_instance: models.ForeignKey[ServiceInstance] = models.ForeignKey(
        ServiceInstance,
        on_delete=models.CASCADE,
        related_name="mcp_servers",
        help_text="The instance this companion fronts; the companion is meaningless without it.",
    )
    catalog_mcp_id: int
    catalog_mcp: models.ForeignKey[CatalogMcpServer] = models.ForeignKey(
        CatalogMcpServer, on_delete=models.PROTECT, related_name="instances"
    )
    version: models.CharField[str] = models.CharField(
        max_length=100, blank=True, help_text="Pinned version (blank = catalog default)."
    )
    transport: models.CharField[str] = models.CharField(
        max_length=16,
        choices=McpTransportChoices,
        blank=True,
        help_text="Blank = inherit the catalog transport.",
    )
    status: models.CharField[str] = models.CharField(
        max_length=20, choices=ServiceInstanceStatusChoices, default=ServiceInstanceStatusChoices.STAGED
    )
    bind_address: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Listen address for http transport (e.g. 127.0.0.1)."
    )
    listeners: models.ManyToManyField[Any, Any] = models.ManyToManyField(
        "ipam.Service",
        related_name="mcp_servers",
        blank=True,
        help_text="The L4 listeners this companion exposes (ports live in IPAM).",
    )
    token_key: models.CharField[str] = models.CharField(
        max_length=100,
        blank=True,
        help_text="InstanceOpenBaoPath key on the fronted instance holding the credential the "
        "companion uses to reach that service. A reference, never a value.",
    )
    auth_token_key: models.CharField[str] = models.CharField(
        max_length=100,
        blank=True,
        help_text="InstanceOpenBaoPath key holding the companion's OWN bearer token for its http "
        "endpoint. Blank on an http companion means the endpoint is unauthenticated.",
    )
    autostart: models.BooleanField[bool] = models.BooleanField(
        default=True, help_text="Unit is enabled to start on boot."
    )
    managed: models.BooleanField[bool] = models.BooleanField(
        default=True, help_text="The tofu-services provider owns this companion's lifecycle."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["service_instance", "catalog_mcp"]
        verbose_name = "MCP Server"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["service_instance", "catalog_mcp"],
                name="netbox_services_mcpserver_unique_instance_catalog_mcp",
            ),
        )

    def __str__(self) -> str:
        return f"{self.catalog_mcp.name} @ {self.service_instance}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:mcpserver", args=[self.pk])

    def get_status_color(self) -> str | None:
        return ServiceInstanceStatusChoices.colors.get(self.status)

    @property
    def effective_transport(self) -> str:
        """Declared transport, falling back to the catalog default."""
        return self.transport or self.catalog_mcp.transport

    @property
    def effective_version(self) -> str:
        """Declared version, falling back to the catalog default (blank = track latest)."""
        return self.version or self.catalog_mcp.default_version

    @property
    def capability(self) -> str:
        """Trust level is a property of the companion TYPE — never overridable per instance, so an
        instance cannot quietly widen a read-only companion into a mutating one."""
        return self.catalog_mcp.capability

    def clean(self) -> None:
        super().clean()
        validate_mcp_server(self)


def validate_mcp_server_param(param: McpServerParam) -> None:
    """Every :class:`McpServerParam` key must be a declared :class:`CatalogMcpServerParam` on the
    companion's catalog entry, and its ``value`` must satisfy the shared typed-value contract in
    :func:`validate_integration_param_value` (so ``secret`` params are rejected unless they are
    OpenBao path references)."""
    if not (param.mcp_server_id and param.key):
        return
    catalog_param = CatalogMcpServerParam.objects.filter(
        catalog_mcp=param.mcp_server.catalog_mcp_id, key=param.key
    ).first()
    if catalog_param is None:
        raise ValidationError(
            f"'{param.key}' is not a declared param of MCP companion '{param.mcp_server.catalog_mcp.name}'."
        )
    validate_integration_param_value(catalog_param, param.value)


class McpServerParam(NetBoxModel):
    """A per-companion config/env value on ONE :class:`McpServer`. Stored **only on override** of the
    :class:`CatalogMcpServerParam` default (or for a required param with no default); the provider
    merges catalog defaults with these rows for the effective environment."""

    mcp_server_id: int
    mcp_server: models.ForeignKey[McpServer] = models.ForeignKey(
        McpServer, on_delete=models.CASCADE, related_name="params"
    )
    key: models.CharField[str] = models.CharField(max_length=100, help_text="Matches a CatalogMcpServerParam.key.")
    value: models.CharField[str] = models.CharField(
        max_length=255,
        help_text="Rendered per value_type (list/map = newline-delimited; secret = OpenBao path).",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["mcp_server", "key"]
        verbose_name = "MCP Server Param"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["mcp_server", "key"], name="netbox_services_mcpserverparam_unique_mcp_server_key"
            ),
        )

    def __str__(self) -> str:
        return f"{self.mcp_server}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:mcpserverparam", args=[self.pk])

    def clean(self) -> None:
        super().clean()
        validate_mcp_server_param(self)


class SecretReference(NetBoxModel):
    """Where a credential for any NetBox object lives in OpenBao (N8, card 593): ``key`` is the logical name,
    ``path`` the OpenBao KV path and ``field`` the key inside that secret (blank = ``key``). Never the secret.
    Typed home of the retired ``bao_secret_path`` device and tenant custom field."""

    assigned_object_type_id: int
    assigned_object_type: models.ForeignKey[Any] = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.PROTECT, related_name="+"
    )
    assigned_object_id: models.PositiveBigIntegerField[int] = models.PositiveBigIntegerField()
    assigned_object: GenericForeignKey = GenericForeignKey("assigned_object_type", "assigned_object_id")
    key: models.CharField[str] = models.CharField(max_length=100, help_text="Logical credential name.")
    path: models.CharField[str] = models.CharField(
        max_length=255, validators=[validate_openbao_ref], help_text="OpenBao KV path (a reference, never the secret)."
    )
    field: models.CharField[str] = models.CharField(
        max_length=100, blank=True, help_text="Key inside the secret at path (blank = key)."
    )
    description: models.CharField[str] = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["assigned_object_type", "assigned_object_id", "key"]
        verbose_name = "Secret Reference"
        indexes: tuple[models.Index, ...] = (
            models.Index(fields=["assigned_object_type", "assigned_object_id"], name="netbox_serv_secref_obj_idx"),
        )
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["assigned_object_type", "assigned_object_id", "key"],
                name="netbox_services_secretreference_unique_object_key",
            ),
        )

    def __str__(self) -> str:
        return f"{self.assigned_object}: {self.key}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_services:secretreference", args=[self.pk])
