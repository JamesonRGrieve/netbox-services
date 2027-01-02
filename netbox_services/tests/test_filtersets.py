# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks): the explicit FK + choice filters and search."""

from __future__ import annotations

from datetime import timedelta
from importlib import import_module
from typing import TYPE_CHECKING, Any

from django.test import TestCase
from django.utils import timezone
from tenancy.models import Contact, ContactAssignment, ContactRole, Tenant
from users.models import Owner

from ..choices import (
    ExtensionKindChoices,
    HAActiveNodeChoices,
    HAStrategyChoices,
    IntegrationParamValueTypeChoices,
    ProviderScopeChoices,
    SecretKindChoices,
    ServiceInstanceStatusChoices,
)
from ..filtersets import (
    CatalogConfigParamFilterSet,
    CatalogExtensionFilterSet,
    HAMirrorFilterSet,
    HostRoleAssignmentFilterSet,
    HostRoleAssignmentVarFilterSet,
    HostRoleFilterSet,
    HostRoleParamFilterSet,
    InstanceOpenBaoPathFilterSet,
    IntegrationCatalogFilterSet,
    IntegrationCatalogParamFilterSet,
    IntegrationFilterSet,
    RotationPolicyFilterSet,
    ServiceCatalogFilterSet,
    ServiceInstanceConfigValueFilterSet,
    ServiceInstanceExtensionFilterSet,
    ServiceInstanceFilterSet,
)
from ..models import (
    CatalogConfigParam,
    CatalogExtension,
    HAMirror,
    HostRole,
    HostRoleAssignment,
    HostRoleAssignmentVar,
    HostRoleParam,
    InstanceOpenBaoPath,
    Integration,
    IntegrationCatalog,
    IntegrationCatalogParam,
    RotationPolicy,
    ServiceCatalog,
    ServiceInstance,
    ServiceInstanceConfigValue,
    ServiceInstanceExtension,
)
from .utils import make_assignment, make_catalog, make_instance, make_role, make_vm

if TYPE_CHECKING:
    from utilities.querysets import RestrictedQuerySet


class ServiceCatalogFilterTest(TestCase):
    queryset: RestrictedQuerySet[ServiceCatalog, ServiceCatalog] = ServiceCatalog.objects.all()
    filterset = ServiceCatalogFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        make_catalog("forgejo", tier=1, requires_gpu=False)
        make_catalog("vllm", tier=2, requires_gpu=True, ha_strategy=HAStrategyChoices.NONE)
        make_catalog("wordpress", tier=1, ha_strategy=HAStrategyChoices.CONTENT_RSYNC)

    def test_name(self) -> None:
        self.assertEqual(self.filterset({"name": ["forgejo"]}, self.queryset).qs.count(), 1)

    def test_requires_gpu(self) -> None:
        self.assertEqual(self.filterset({"requires_gpu": True}, self.queryset).qs.count(), 1)

    def test_external(self) -> None:
        make_catalog("square", external=True)
        self.assertEqual(self.filterset({"external": True}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"external": False}, self.queryset).qs.count(), 3)

    def test_ha_strategy(self) -> None:
        self.assertEqual(
            self.filterset({"ha_strategy": [HAStrategyChoices.CONTENT_RSYNC]}, self.queryset).qs.count(), 1
        )

    def test_search(self) -> None:
        self.assertEqual(self.filterset({"q": "word"}, self.queryset).qs.count(), 1)


class IntegrationCatalogFilterTest(TestCase):
    queryset: RestrictedQuerySet[IntegrationCatalog, IntegrationCatalog] = IntegrationCatalog.objects.all()
    filterset = IntegrationCatalogFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("authentik")
        IntegrationCatalog.objects.create(
            catalog=cat, type="openbao", requires_service="openbao", provider_scope=ProviderScopeChoices.DEDICATED
        )
        IntegrationCatalog.objects.create(catalog=cat, type="alloy", requires_service="alloy")

    def test_catalog_by_name(self) -> None:
        self.assertEqual(self.filterset({"catalog": ["authentik"]}, self.queryset).qs.count(), 2)

    def test_provider_scope(self) -> None:
        self.assertEqual(
            self.filterset({"provider_scope": [ProviderScopeChoices.DEDICATED]}, self.queryset).qs.count(), 1
        )

    def test_requires_service(self) -> None:
        self.assertEqual(self.filterset({"requires_service": ["openbao"]}, self.queryset).qs.count(), 1)


class IntegrationCatalogParamFilterTest(TestCase):
    queryset: RestrictedQuerySet[IntegrationCatalogParam, IntegrationCatalogParam] = (
        IntegrationCatalogParam.objects.all()
    )
    filterset = IntegrationCatalogParamFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        icat = IntegrationCatalog.objects.create(
            catalog=make_catalog("authentik"), type="openbao", requires_service="openbao"
        )
        cls.icat = icat
        IntegrationCatalogParam.objects.create(
            integration_catalog=icat, key="db_index", value_type=IntegrationParamValueTypeChoices.INT
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=icat,
            key="scopes",
            value_type=IntegrationParamValueTypeChoices.LIST,
            required=True,
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=icat,
            key="client_secret",
            value_type=IntegrationParamValueTypeChoices.SECRET_REF,
            secret=True,
        )

    def test_integration_catalog_id(self) -> None:
        self.assertEqual(self.filterset({"integration_catalog_id": [self.icat.pk]}, self.queryset).qs.count(), 3)

    def test_value_type(self) -> None:
        self.assertEqual(
            self.filterset({"value_type": [IntegrationParamValueTypeChoices.LIST]}, self.queryset).qs.count(), 1
        )

    def test_required(self) -> None:
        self.assertEqual(self.filterset({"required": True}, self.queryset).qs.count(), 1)

    def test_secret(self) -> None:
        self.assertEqual(self.filterset({"secret": True}, self.queryset).qs.count(), 1)

    def test_search_key(self) -> None:
        self.assertEqual(self.filterset({"q": "db_index"}, self.queryset).qs.count(), 1)


class CatalogConfigParamFilterTest(TestCase):
    cat: ServiceCatalog
    queryset: RestrictedQuerySet[CatalogConfigParam, CatalogConfigParam] = CatalogConfigParam.objects.all()
    filterset = CatalogConfigParamFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.cat = make_catalog("forgejo")
        CatalogConfigParam.objects.create(
            catalog=cls.cat,
            key="workers",
            value_type=IntegrationParamValueTypeChoices.INT,
            provider_attr="forgejo_service.workers",
        )
        CatalogConfigParam.objects.create(
            catalog=cls.cat,
            key="allowed_hosts",
            value_type=IntegrationParamValueTypeChoices.LIST,
            required=True,
        )
        CatalogConfigParam.objects.create(
            catalog=cls.cat,
            key="smtp_password",
            value_type=IntegrationParamValueTypeChoices.SECRET_REF,
            secret=True,
        )

    def test_catalog_by_name(self) -> None:
        self.assertEqual(self.filterset({"catalog": ["forgejo"]}, self.queryset).qs.count(), 3)

    def test_value_type(self) -> None:
        self.assertEqual(
            self.filterset({"value_type": [IntegrationParamValueTypeChoices.LIST]}, self.queryset).qs.count(), 1
        )

    def test_required(self) -> None:
        self.assertEqual(self.filterset({"required": True}, self.queryset).qs.count(), 1)

    def test_secret(self) -> None:
        self.assertEqual(self.filterset({"secret": True}, self.queryset).qs.count(), 1)

    def test_search_provider_attr(self) -> None:
        self.assertEqual(self.filterset({"q": "forgejo_service"}, self.queryset).qs.count(), 1)


class ServiceInstanceConfigValueFilterTest(TestCase):
    instance: ServiceInstance
    param: CatalogConfigParam
    queryset: RestrictedQuerySet[ServiceInstanceConfigValue, ServiceInstanceConfigValue] = (
        ServiceInstanceConfigValue.objects.all()
    )
    filterset = ServiceInstanceConfigValueFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("forgejo")
        cls.param = CatalogConfigParam.objects.create(
            catalog=cat,
            key="workers",
            value_type=IntegrationParamValueTypeChoices.INT,
        )
        cls.instance = make_instance(cat, hostname="forgejo")
        ServiceInstanceConfigValue.objects.create(instance=cls.instance, param=cls.param, value="8")

    def test_instance_id(self) -> None:
        self.assertEqual(self.filterset({"instance_id": [self.instance.pk]}, self.queryset).qs.count(), 1)

    def test_param_id(self) -> None:
        self.assertEqual(self.filterset({"param_id": [self.param.pk]}, self.queryset).qs.count(), 1)

    def test_search_param_key(self) -> None:
        self.assertEqual(self.filterset({"q": "workers"}, self.queryset).qs.count(), 1)


class CatalogExtensionFilterTest(TestCase):
    wp: ServiceCatalog
    queryset: RestrictedQuerySet[CatalogExtension, CatalogExtension] = CatalogExtension.objects.all()
    filterset = CatalogExtensionFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.wp = make_catalog("wordpress")
        CatalogExtension.objects.create(
            catalog=cls.wp,
            kind=ExtensionKindChoices.PLUGIN,
            name="akismet",
            required=True,
        )
        CatalogExtension.objects.create(
            catalog=cls.wp,
            kind=ExtensionKindChoices.THEME,
            name="twentytwentyfour",
        )
        CatalogExtension.objects.create(
            catalog=cls.wp,
            kind=ExtensionKindChoices.PLUGIN,
            name="woocommerce",
        )

    def test_catalog_by_name(self) -> None:
        self.assertEqual(self.filterset({"catalog": ["wordpress"]}, self.queryset).qs.count(), 3)

    def test_kind(self) -> None:
        self.assertEqual(self.filterset({"kind": [ExtensionKindChoices.PLUGIN]}, self.queryset).qs.count(), 2)

    def test_required(self) -> None:
        self.assertEqual(self.filterset({"required": True}, self.queryset).qs.count(), 1)

    def test_search_name(self) -> None:
        self.assertEqual(self.filterset({"q": "woocommerce"}, self.queryset).qs.count(), 1)


class ServiceInstanceExtensionFilterTest(TestCase):
    instance: ServiceInstance
    queryset: RestrictedQuerySet[ServiceInstanceExtension, ServiceInstanceExtension] = (
        ServiceInstanceExtension.objects.all()
    )
    filterset = ServiceInstanceExtensionFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.instance = make_instance(make_catalog("wordpress"), hostname="wp")
        ServiceInstanceExtension.objects.create(
            instance=cls.instance,
            kind=ExtensionKindChoices.PLUGIN,
            name="akismet",
            version="5.3",
            enabled=True,
            managed=True,
        )
        ServiceInstanceExtension.objects.create(
            instance=cls.instance,
            kind=ExtensionKindChoices.PLUGIN,
            name="jetpack",
            enabled=False,
            managed=False,
        )
        ServiceInstanceExtension.objects.create(
            instance=cls.instance,
            kind=ExtensionKindChoices.APP,
            name="wordpress_import",
            source_url="https://github.com/JamesonRGrieve/frappe-wordpress-import",
            branch="main",
        )
        ServiceInstanceExtension.objects.create(
            instance=cls.instance,
            kind=ExtensionKindChoices.MODULE,
            name="netbox-plugin-dns",
            version="1.5.8",
            module="netbox_dns",
            position=10,
        )

    def test_instance_id(self) -> None:
        self.assertEqual(self.filterset({"instance_id": [self.instance.pk]}, self.queryset).qs.count(), 4)

    def test_module(self) -> None:
        self.assertEqual(self.filterset({"module": ["netbox_dns"]}, self.queryset).qs.count(), 1)

    def test_install_tier(self) -> None:
        ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="payment_square",
            install_tier="dependent",
        )
        ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="frappe",
            install_tier="framework",
        )
        self.assertEqual(self.filterset({"install_tier": ["dependent"]}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"install_tier": ["dependent", "framework"]}, self.queryset).qs.count(), 2)

    def test_moves_together(self) -> None:
        ServiceInstanceExtension.objects.create(
            instance=self.instance, kind=ExtensionKindChoices.APP, name="crm", moves_together=True
        )
        self.assertEqual(self.filterset({"moves_together": True}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"moves_together": False}, self.queryset).qs.count(), 4)

    def test_position(self) -> None:
        self.assertEqual(self.filterset({"position": [10]}, self.queryset).qs.count(), 1)

    def test_kind(self) -> None:
        self.assertEqual(self.filterset({"kind": [ExtensionKindChoices.PLUGIN]}, self.queryset).qs.count(), 2)

    def test_enabled(self) -> None:
        self.assertEqual(self.filterset({"enabled": True}, self.queryset).qs.count(), 3)

    def test_managed(self) -> None:
        self.assertEqual(self.filterset({"managed": False}, self.queryset).qs.count(), 1)

    def test_branch(self) -> None:
        self.assertEqual(self.filterset({"branch": ["main"]}, self.queryset).qs.count(), 1)

    def test_source_url(self) -> None:
        url = "https://github.com/JamesonRGrieve/frappe-wordpress-import"
        self.assertEqual(self.filterset({"source_url": [url]}, self.queryset).qs.count(), 1)

    def test_search_matches_source_url(self) -> None:
        self.assertEqual(self.filterset({"q": "frappe-wordpress-import"}, self.queryset).qs.count(), 1)

    def test_search_name(self) -> None:
        self.assertEqual(self.filterset({"q": "jetpack"}, self.queryset).qs.count(), 1)


class ServiceInstanceFilterTest(TestCase):
    cat: ServiceCatalog
    queryset: RestrictedQuerySet[ServiceInstance, ServiceInstance] = ServiceInstance.objects.all()
    filterset = ServiceInstanceFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.cat = make_catalog("forgejo")
        make_instance(cls.cat, hostname="fj-1", status=ServiceInstanceStatusChoices.ACTIVE)
        make_instance(cls.cat, hostname="fj-2", status=ServiceInstanceStatusChoices.STAGED)

    def test_catalog_id(self) -> None:
        self.assertEqual(self.filterset({"catalog_id": [self.cat.pk]}, self.queryset).qs.count(), 2)

    def test_status(self) -> None:
        self.assertEqual(self.filterset({"status": [ServiceInstanceStatusChoices.ACTIVE]}, self.queryset).qs.count(), 1)

    def test_search_hostname(self) -> None:
        self.assertEqual(self.filterset({"q": "fj-1"}, self.queryset).qs.count(), 1)

    def test_maintenance_window(self) -> None:
        ServiceInstance.objects.filter(hostname="fj-1").update(maintenance_window=True)
        self.assertEqual(
            list(self.filterset({"maintenance_window": True}, self.queryset).qs.values_list("hostname", flat=True)),
            ["fj-1"],
        )

    def test_tenant_owner_and_contacts(self) -> None:
        """G3 and G4: who a service belongs to, who owns it and whom to call are filters on the list."""
        client = Tenant.objects.create(name="Client A", slug="client-a")
        ops = Owner.objects.create(name="Operations")
        role = ContactRole.objects.create(name="On call", slug="on-call")
        person = Contact.objects.create(name="Pat")
        first = ServiceInstance.objects.get(hostname="fj-1")
        ServiceInstance.objects.filter(pk=first.pk).update(tenant=client, owner=ops)
        ContactAssignment.objects.create(object=first, contact=person, role=role)
        self.assertEqual(list(self.filterset({"tenant_id": [client.pk]}, self.queryset).qs), [first])
        self.assertEqual(list(self.filterset({"tenant": ["client-a"]}, self.queryset).qs), [first])
        self.assertEqual(list(self.filterset({"owner_id": [ops.pk]}, self.queryset).qs), [first])
        self.assertEqual(list(self.filterset({"contact": [person.pk]}, self.queryset).qs), [first])
        self.assertEqual(list(self.filterset({"contact_role": [role.pk]}, self.queryset).qs), [first])
        self.assertEqual(list(first.get_contacts()), [ContactAssignment.objects.get(contact=person)])


class IntegrationFilterTest(TestCase):
    consumer: ServiceInstance
    queryset: RestrictedQuerySet[Integration, Integration] = Integration.objects.all()
    filterset = IntegrationFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        openbao = make_catalog("openbao")
        authentik = make_catalog("authentik")
        IntegrationCatalog.objects.create(catalog=authentik, type="openbao", requires_service="openbao")
        cls.consumer = make_instance(authentik, hostname="authentik")
        provider = make_instance(openbao, hostname="openbao")
        Integration.objects.create(consumer=cls.consumer, provider=provider, type="openbao")

    def test_consumer_id(self) -> None:
        self.assertEqual(self.filterset({"consumer_id": [self.consumer.pk]}, self.queryset).qs.count(), 1)

    def test_type(self) -> None:
        self.assertEqual(self.filterset({"type": ["openbao"]}, self.queryset).qs.count(), 1)


class HostRoleFilterTest(TestCase):
    queryset: RestrictedQuerySet[HostRole, HostRole] = HostRole.objects.all()
    filterset = HostRoleFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        make_role("wire_fail2ban", idempotent=True)
        make_role("harden_php_ini", idempotent=False)

    def test_name(self) -> None:
        self.assertEqual(self.filterset({"name": ["wire_fail2ban"]}, self.queryset).qs.count(), 1)

    def test_idempotent(self) -> None:
        self.assertEqual(self.filterset({"idempotent": False}, self.queryset).qs.count(), 1)

    def test_search(self) -> None:
        self.assertEqual(self.filterset({"q": "fail2ban"}, self.queryset).qs.count(), 1)


class RotationPolicyFilterTest(TestCase):
    consumer: ServiceInstance
    role: HostRole
    queryset: RestrictedQuerySet[RotationPolicy, RotationPolicy] = RotationPolicy.objects.all()
    filterset = RotationPolicyFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        catalog = make_catalog("postgres")
        cls.role = make_role("rotate-postgres-role")
        cls.consumer = make_instance(make_catalog("forgejo"), hostname="forgejo")
        for i, enabled in enumerate((True, False)):
            policy = RotationPolicy.objects.create(
                instance=make_instance(catalog, hostname=f"postgres-{i}"),
                name=f"role-{i}",
                secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
                openbao_path=f"secret/data/postgres/role-{i}",
                host_role=cls.role,
                enabled=enabled,
            )
            if i == 0:
                policy.consumers.add(cls.consumer)

    def test_role_consumer_enabled_and_search(self) -> None:
        self.assertEqual(self.filterset({"host_role_id": [self.role.pk]}, self.queryset).qs.count(), 2)
        self.assertEqual(self.filterset({"consumer_id": [self.consumer.pk]}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"enabled": True}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"q": "role-1"}, self.queryset).qs.count(), 1)

    def test_overdue(self) -> None:
        """Due by now and enabled: the rows the daily notice and the dashboard tile count (G5)."""
        past = timezone.now() - timedelta(days=1)
        RotationPolicy.objects.update(next_due_at=past)
        self.assertEqual([p.name for p in self.filterset({"overdue": True}, self.queryset).qs], ["role-0"])
        self.assertEqual(self.filterset({"overdue": False}, self.queryset).qs.count(), 1)
        RotationPolicy.objects.update(next_due_at=timezone.now() + timedelta(days=1))
        self.assertEqual(self.filterset({"overdue": True}, self.queryset).qs.count(), 0)


class HostRoleParamFilterTest(TestCase):
    role: HostRole
    queryset: RestrictedQuerySet[HostRoleParam, HostRoleParam] = HostRoleParam.objects.all()
    filterset = HostRoleParamFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.role = make_role("harden_php_ini")
        HostRoleParam.objects.create(
            role=cls.role, key="disable_functions", value_type=IntegrationParamValueTypeChoices.STRING
        )
        HostRoleParam.objects.create(
            role=cls.role,
            key="max_execution_time",
            value_type=IntegrationParamValueTypeChoices.INT,
            required=True,
        )
        HostRoleParam.objects.create(
            role=cls.role,
            key="db_password",
            value_type=IntegrationParamValueTypeChoices.SECRET_REF,
            secret=True,
        )

    def test_role_by_name(self) -> None:
        self.assertEqual(self.filterset({"role": ["harden_php_ini"]}, self.queryset).qs.count(), 3)

    def test_value_type(self) -> None:
        self.assertEqual(
            self.filterset({"value_type": [IntegrationParamValueTypeChoices.INT]}, self.queryset).qs.count(), 1
        )

    def test_required(self) -> None:
        self.assertEqual(self.filterset({"required": True}, self.queryset).qs.count(), 1)

    def test_secret(self) -> None:
        self.assertEqual(self.filterset({"secret": True}, self.queryset).qs.count(), 1)

    def test_search_key(self) -> None:
        self.assertEqual(self.filterset({"q": "disable_functions"}, self.queryset).qs.count(), 1)


class HostRoleAssignmentFilterTest(TestCase):
    role: HostRole
    queryset: RestrictedQuerySet[HostRoleAssignment, HostRoleAssignment] = HostRoleAssignment.objects.all()
    filterset = HostRoleAssignmentFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.role = make_role("wire_aide")
        make_assignment(cls.role, target=make_vm("vm-wire-aide-1"), enabled=True)
        make_assignment(cls.role, target=make_vm("vm-wire-aide-2"), enabled=False)

    def test_role_id(self) -> None:
        self.assertEqual(self.filterset({"role_id": [self.role.pk]}, self.queryset).qs.count(), 2)

    def test_enabled(self) -> None:
        self.assertEqual(self.filterset({"enabled": True}, self.queryset).qs.count(), 1)


class HostRoleAssignmentVarFilterTest(TestCase):
    assignment: HostRoleAssignment
    param: HostRoleParam
    queryset: RestrictedQuerySet[HostRoleAssignmentVar, HostRoleAssignmentVar] = HostRoleAssignmentVar.objects.all()
    filterset = HostRoleAssignmentVarFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        role = make_role("harden_php_ini")
        cls.param = HostRoleParam.objects.create(
            role=role, key="max_execution_time", value_type=IntegrationParamValueTypeChoices.INT
        )
        cls.assignment = make_assignment(role)
        HostRoleAssignmentVar.objects.create(assignment=cls.assignment, param=cls.param, value="90")

    def test_assignment_id(self) -> None:
        self.assertEqual(self.filterset({"assignment_id": [self.assignment.pk]}, self.queryset).qs.count(), 1)

    def test_param_id(self) -> None:
        self.assertEqual(self.filterset({"param_id": [self.param.pk]}, self.queryset).qs.count(), 1)

    def test_search_param_key(self) -> None:
        self.assertEqual(self.filterset({"q": "max_execution_time"}, self.queryset).qs.count(), 1)


class HAMirrorFilterTest(TestCase):
    queryset: RestrictedQuerySet[HAMirror, HAMirror] = HAMirror.objects.all()
    filterset = HAMirrorFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        wp = make_catalog("wordpress")
        pairs = [(make_instance(wp, hostname=f"m{i}"), make_instance(wp, hostname=f"p{i}")) for i in range(3)]
        HAMirror.objects.create(mirror=pairs[0][0], primary=pairs[0][1])
        HAMirror.objects.create(mirror=pairs[1][0], primary=pairs[1][1], cloudflare_lb=True)
        HAMirror.objects.create(
            mirror=pairs[2][0],
            primary=pairs[2][1],
            cloudflare_lb=True,
            active_node=HAActiveNodeChoices.MIRROR,
        )

    def test_active_node(self) -> None:
        self.assertEqual(self.filterset({"active_node": [HAActiveNodeChoices.MIRROR]}, self.queryset).qs.count(), 1)
        self.assertEqual(self.filterset({"active_node": [HAActiveNodeChoices.PRIMARY]}, self.queryset).qs.count(), 2)

    def test_cloudflare_lb(self) -> None:
        self.assertEqual(self.filterset({"cloudflare_lb": True}, self.queryset).qs.count(), 2)
        self.assertEqual(self.filterset({"cloudflare_lb": False}, self.queryset).qs.count(), 1)


class InstanceOpenBaoPathFilterTest(TestCase):
    vault: ServiceInstance
    queryset: RestrictedQuerySet[InstanceOpenBaoPath, InstanceOpenBaoPath] = InstanceOpenBaoPath.objects.all()
    filterset = InstanceOpenBaoPathFilterSet

    @classmethod
    def setUpTestData(cls) -> None:
        cls.vault = make_instance(make_catalog("openbao"), hostname="alphas-openbao")
        inst = make_instance(make_catalog("authentik"), hostname="prod-authentik")
        InstanceOpenBaoPath.objects.create(instance=inst, key="alphas_oauth", path="prod/alphas/x", vault=cls.vault)
        InstanceOpenBaoPath.objects.create(instance=inst, key="db", path="prod/example/x")
        InstanceOpenBaoPath.objects.create(
            instance=inst, key="app", path="prod/hub/guest/a/svc/app", generator="alnum32"
        )
        InstanceOpenBaoPath.objects.create(
            instance=inst, key="root", path="prod/hub/guest/o/svc/root", generator="policy32"
        )

    def test_generator(self) -> None:
        def keys(params: dict[str, Any]) -> list[str]:
            return sorted(self.filterset(params, self.queryset).qs.values_list("key", flat=True))

        self.assertEqual(keys({"generator": ["alnum32"]}), ["app"])
        self.assertEqual(keys({"generator": ["alnum32", "policy32"]}), ["app", "root"])
        self.assertEqual(keys({"generator__n": ["alnum32", "policy32"]}), ["alphas_oauth", "db"])

    def test_vault_id(self) -> None:
        self.assertEqual(self.filterset({"vault_id": [self.vault.pk]}, self.queryset).qs.get().key, "alphas_oauth")


class FilterSetSearchTest(TestCase):
    """Every filterset's free-text ``q`` search runs against the database (each model's search fields exist)."""

    def test_every_filterset_searches(self) -> None:
        module: Any = import_module("netbox_services.filtersets")
        orm: Any = import_module("netbox_services.orm")
        found = 0
        for name in dir(module):
            filterset: Any = getattr(module, name)
            if name.endswith("FilterSet") and getattr(filterset, "__module__", "") == module.__name__:
                queryset = orm.all_of(filterset.Meta.model)
                self.assertEqual(filterset({"q": "no-such-name"}, queryset).qs.count(), 0)
                found += 1
        self.assertEqual(found, 28)
