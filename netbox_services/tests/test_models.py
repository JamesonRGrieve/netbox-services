# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str/url, constraints, the GFK parent + M2M
listeners, and — the load-bearing logic — Integration cardinality (clean() + the pre_save backstop)
and the HAMirror same-type / no-self-mirror rules."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import ProtectedError as models_ProtectedError
from django.db.utils import IntegrityError
from django.test import TestCase
from tenancy.models import Tenant
from utilities.testing import create_test_device
from virtualization.models import VirtualMachine

from ..choices import (
    ExtensionInstallTierChoices,
    ExtensionKindChoices,
    HAActiveNodeChoices,
    HAStrategyChoices,
    InstanceOpenBaoPathGeneratorChoices,
    IntegrationParamValueTypeChoices,
    ProviderScopeChoices,
    SecretKindChoices,
    ServiceInstanceStatusChoices,
)
from ..models import (
    CatalogConfigParam,
    CatalogCredential,
    CatalogExtension,
    CatalogTestIntegration,
    CatalogTestState,
    CatalogToken,
    HAMirror,
    HostRoleAssignment,
    HostRoleAssignmentVar,
    HostRoleParam,
    InstanceOpenBaoPath,
    Integration,
    IntegrationCatalog,
    IntegrationCatalogParam,
    IntegrationParam,
    RotationPolicy,
    ServiceInstance,
    ServiceInstanceConfigValue,
    ServiceInstanceExtension,
)
from .utils import make_assignment, make_catalog, make_instance, make_ipam_service, make_role, make_vm

if TYPE_CHECKING:
    from netbox_services.models import HostRole, ServiceCatalog


class ServiceCatalogModelTest(TestCase):
    def test_create_str_url_defaults(self) -> None:
        c = make_catalog("forgejo", display_name="Forgejo")
        self.assertEqual(str(c), "Forgejo")
        self.assertIn("/plugins/services/service-catalog/", c.get_absolute_url())
        self.assertEqual(c.ha_strategy, HAStrategyChoices.NONE)
        self.assertFalse(c.ingress_haproxy_backup)

    def test_name_unique(self) -> None:
        make_catalog("openbao")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_catalog("openbao")

    def test_child_unique_and_cascade(self) -> None:
        c = make_catalog("authentik")
        CatalogCredential.objects.create(catalog=c, cred_id="admin_pass", deploy_var="authentik_admin_password")
        with self.assertRaises(IntegrityError), transaction.atomic():
            CatalogCredential.objects.create(catalog=c, cred_id="admin_pass", deploy_var="x")
        CatalogToken.objects.create(catalog=c, name="authentik_api_token", output_var="tok_file")
        c.delete()
        self.assertEqual(CatalogCredential.objects.count(), 0)
        self.assertEqual(CatalogToken.objects.count(), 0)


class CatalogTestStateModelTest(TestCase):
    def test_unique_per_catalog_distro_and_nested_integration(self) -> None:
        c = make_catalog("nextcloud")
        ts = CatalogTestState.objects.create(catalog=c, distro="debian", install=True, init=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CatalogTestState.objects.create(catalog=c, distro="debian")
        CatalogTestIntegration.objects.create(test_state=ts, provider_service="openbao", passed=True)
        self.assertEqual(ts.integrations.count(), 1)
        ts.delete()
        self.assertEqual(CatalogTestIntegration.objects.count(), 0)


class ServiceInstanceModelTest(TestCase):
    def test_vm_parent_str_url(self) -> None:
        c = make_catalog("forgejo")
        vm = make_vm("ct-forgejo")
        inst = make_instance(c, parent=vm, hostname="forgejo")
        self.assertEqual(inst.parent, vm)
        self.assertEqual(inst.status, ServiceInstanceStatusChoices.STAGED)
        self.assertIn("/plugins/services/service-instances/", inst.get_absolute_url())
        self.assertIn("forgejo", str(inst))

    def test_device_parent(self) -> None:
        c = make_catalog("openbao")
        dev = create_test_device("baremetal-1")
        inst = make_instance(c, parent=dev, hostname="bao")
        self.assertEqual(inst.parent, dev)

    def test_listeners_m2m(self) -> None:
        c = make_catalog("forgejo")
        inst = make_instance(c, hostname="fj")
        svc = make_ipam_service("forgejo-web", inst.parent, "tcp", 3000)
        inst.listeners.add(svc)
        self.assertEqual(list(inst.listeners.all()), [svc])


class RotationPolicyModelTest(TestCase):
    role: HostRole
    catalog: ServiceCatalog
    consumer: ServiceInstance
    instance: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.catalog = make_catalog("postgres")
        cls.instance = make_instance(cls.catalog, hostname="postgres")
        cls.consumer = make_instance(make_catalog("forgejo"), hostname="forgejo")
        cls.role = make_role("rotate-postgres-role")

    def test_create_consumer_fanout_and_url(self) -> None:
        policy = RotationPolicy.objects.create(
            instance=self.instance,
            name="forgejo-db",
            secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
            openbao_path="secret/data/postgres/forgejo",
            cadence_days=90,
            host_role=self.role,
        )
        policy.consumers.add(self.consumer)
        self.assertEqual(list(policy.consumers.all()), [self.consumer])
        self.assertIn("/plugins/services/rotation-policies/", policy.get_absolute_url())
        self.assertIn("forgejo-db", str(policy))
        self.assertEqual(policy.get_secret_kind_color(), SecretKindChoices.colors.get("db_service_account"))

    def test_unique_per_instance(self) -> None:
        RotationPolicy.objects.create(
            instance=self.instance,
            name="role-password",
            secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
            openbao_path="secret/data/postgres/app",
            host_role=self.role,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            RotationPolicy.objects.create(
                instance=self.instance,
                name="role-password",
                secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
                openbao_path="secret/data/postgres/other",
                host_role=self.role,
            )

    def test_reject_inline_secret_and_invalid_schedule(self) -> None:
        with self.assertRaises(ValidationError):
            RotationPolicy(
                instance=self.instance,
                name="bad",
                secret_kind=SecretKindChoices.API_TOKEN,
                openbao_path="literal-secret",
                host_role=self.role,
            ).full_clean()
        with self.assertRaises(ValidationError):
            RotationPolicy(
                instance=self.instance,
                name="bad-schedule",
                secret_kind=SecretKindChoices.API_TOKEN,
                openbao_path="secret/data/app/token",
                next_due_at="2026-08-01T00:00:00Z",
                host_role=self.role,
            ).full_clean()

    def test_host_role_optional_for_on_demand_rotation(self) -> None:
        # No automation yet: a rotation policy may be declared with no host_role and no cadence
        # (on-demand/manual only) — SoT-first intent ahead of its automation.
        policy = RotationPolicy(
            instance=self.instance,
            name="manual-only",
            secret_kind=SecretKindChoices.SEAL_KEY,
            openbao_path="secret/data/openbao/seal",
        )
        policy.full_clean()
        policy.save()
        self.assertIsNone(policy.host_role)


class IntegrationCardinalityTest(TestCase):
    authentik: ServiceCatalog
    openbao: ServiceCatalog
    provider: ServiceInstance
    consumer: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.openbao = make_catalog("openbao", default_port=8200)
        cls.authentik = make_catalog("authentik", default_port=9000)
        # authentik consumes openbao, shared, max 1.
        IntegrationCatalog.objects.create(
            catalog=cls.authentik,
            type="openbao",
            requires_service="openbao",
            provider_scope=ProviderScopeChoices.SHARED,
            consumer_max=1,
        )
        cls.consumer = make_instance(cls.authentik, hostname="authentik")
        cls.provider = make_instance(cls.openbao, hostname="openbao")

    def test_valid_edge(self) -> None:
        edge = Integration.objects.create(consumer=self.consumer, provider=self.provider, type="openbao")
        self.assertIn("openbao", str(edge))
        self.assertIn("/plugins/services/integrations/", edge.get_absolute_url())

    def test_self_integration_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            Integration.objects.create(consumer=self.consumer, provider=self.consumer, type="openbao")

    def test_unknown_type_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            Integration.objects.create(consumer=self.consumer, provider=self.provider, type="stalwart")

    def test_provider_type_mismatch_rejected(self) -> None:
        wrong = make_instance(self.authentik, hostname="not-openbao")
        with self.assertRaises(ValidationError):
            Integration.objects.create(consumer=self.consumer, provider=wrong, type="openbao")

    def test_consumer_max_enforced(self) -> None:
        Integration.objects.create(consumer=self.consumer, provider=self.provider, type="openbao")
        second = make_instance(self.openbao, hostname="openbao-2")
        with self.assertRaises(ValidationError):
            Integration.objects.create(consumer=self.consumer, provider=second, type="openbao")

    def test_dedicated_provider_single_consumer(self) -> None:
        forgejo = make_catalog("forgejo")
        IntegrationCatalog.objects.create(
            catalog=forgejo,
            type="openbao",
            requires_service="openbao",
            provider_scope=ProviderScopeChoices.DEDICATED,
            consumer_max=1,
        )
        c1 = make_instance(forgejo, hostname="forgejo-1")
        c2 = make_instance(forgejo, hostname="forgejo-2")
        Integration.objects.create(consumer=c1, provider=self.provider, type="openbao")
        with self.assertRaises(ValidationError):
            Integration.objects.create(consumer=c2, provider=self.provider, type="openbao")

    def test_unique_edge(self) -> None:
        Integration.objects.create(consumer=self.consumer, provider=self.provider, type="openbao")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Integration(consumer=self.consumer, provider=self.provider, type="openbao").save()


class IntegrationParamModelTest(TestCase):
    authentik: ServiceCatalog
    openbao: ServiceCatalog
    edge: Integration
    provider: ServiceInstance
    consumer: ServiceInstance
    icat: IntegrationCatalog

    @classmethod
    def setUpTestData(cls) -> None:
        cls.openbao = make_catalog("openbao")
        cls.authentik = make_catalog("authentik")
        cls.icat = IntegrationCatalog.objects.create(catalog=cls.authentik, type="openbao", requires_service="openbao")
        IntegrationCatalogParam.objects.create(
            integration_catalog=cls.icat,
            key="db_index",
            value_type=IntegrationParamValueTypeChoices.INT,
            default="0",
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=cls.icat, key="scopes", value_type=IntegrationParamValueTypeChoices.LIST
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=cls.icat, key="redirect", value_type=IntegrationParamValueTypeChoices.URL
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=cls.icat, key="enabled", value_type=IntegrationParamValueTypeChoices.BOOL
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=cls.icat,
            key="client_secret",
            value_type=IntegrationParamValueTypeChoices.SECRET_REF,
            secret=True,
        )
        cls.consumer = make_instance(cls.authentik, hostname="authentik")
        cls.provider = make_instance(cls.openbao, hostname="openbao")
        cls.edge = Integration.objects.create(consumer=cls.consumer, provider=cls.provider, type="openbao")

    def test_catalog_param_declaration_str_url(self) -> None:
        p = IntegrationCatalogParam.objects.get(integration_catalog=self.icat, key="db_index")
        self.assertIn("db_index", str(p))
        self.assertIn("/plugins/services/integration-catalog-params/", p.get_absolute_url())

    def test_params_are_not_checked_before_the_edge_is_saved_or_without_a_type(self) -> None:
        IntegrationCatalogParam.objects.create(
            integration_catalog=self.icat, key="realm", value_type="string", required=True
        )
        with self.assertRaises(ValidationError):
            self.edge.clean()
        self.edge.type = ""
        self.edge.clean()
        Integration().clean()

    def test_catalog_param_unique_and_cascade(self) -> None:
        icat2 = IntegrationCatalog.objects.create(
            catalog=make_catalog("nextcloud"), type="s3", requires_service="minio"
        )
        IntegrationCatalogParam.objects.create(
            integration_catalog=icat2, key="bucket", value_type=IntegrationParamValueTypeChoices.STRING
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            IntegrationCatalogParam.objects.create(
                integration_catalog=icat2,
                key="bucket",
                value_type=IntegrationParamValueTypeChoices.STRING,
            )
        icat2.delete()
        self.assertFalse(IntegrationCatalogParam.objects.filter(key="bucket").exists())

    def test_instance_override_valid(self) -> None:
        param = IntegrationParam(integration=self.edge, key="db_index", value="3")
        param.full_clean()
        param.save()
        self.assertIn("db_index", str(param))
        self.assertIn("/plugins/services/integration-params/", param.get_absolute_url())

    def test_instance_param_unique(self) -> None:
        IntegrationParam.objects.create(integration=self.edge, key="db_index", value="1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            IntegrationParam(integration=self.edge, key="db_index", value="2").save()

    def test_reject_unknown_key(self) -> None:
        with self.assertRaises(ValidationError):
            IntegrationParam(integration=self.edge, key="not_declared", value="x").full_clean()

    def test_reject_bad_int(self) -> None:
        with self.assertRaises(ValidationError):
            IntegrationParam(integration=self.edge, key="db_index", value="not-an-int").full_clean()

    def test_reject_bad_bool(self) -> None:
        with self.assertRaises(ValidationError):
            IntegrationParam(integration=self.edge, key="enabled", value="maybe").full_clean()
        IntegrationParam(integration=self.edge, key="enabled", value="true").full_clean()

    def test_reject_bad_url(self) -> None:
        with self.assertRaises(ValidationError):
            IntegrationParam(integration=self.edge, key="redirect", value="not a url").full_clean()
        IntegrationParam(integration=self.edge, key="redirect", value="https://authentik.example/cb").full_clean()

    def test_reject_inline_secret(self) -> None:
        # An inline literal (a URL / an email / a bare token with no path) is rejected on a secret param.
        for inline in ("https://example.com/token", "user@example.com", "literaltoken"):
            with self.assertRaises(ValidationError):
                IntegrationParam(integration=self.edge, key="client_secret", value=inline).full_clean()
        # An OpenBao path reference is accepted.
        IntegrationParam(integration=self.edge, key="client_secret", value="secret/data/authentik/client").full_clean()

    def test_missing_required_without_default(self) -> None:
        # A required param with no default must have an instance row; the edge's clean() reports it missing.
        IntegrationCatalogParam.objects.create(
            integration_catalog=self.icat,
            key="issuer_url",
            value_type=IntegrationParamValueTypeChoices.URL,
            required=True,
        )
        with self.assertRaises(ValidationError):
            self.edge.full_clean()
        IntegrationParam.objects.create(integration=self.edge, key="issuer_url", value="https://id.example/")
        self.edge.full_clean()

    def test_list_order_round_trips(self) -> None:
        value = "openid\nprofile\nemail\ngroups"
        param = IntegrationParam.objects.create(integration=self.edge, key="scopes", value=value)
        param.refresh_from_db()
        self.assertEqual(param.value.split("\n"), ["openid", "profile", "email", "groups"])


class CatalogConfigParamModelTest(TestCase):
    """CatalogConfigParam (the service-config schema) + ServiceInstanceConfigValue (the per-instance
    override): str/url, uniqueness/cascade, the typed-value contract, the secret ⇒ path rule, and
    the cross-type guard (a value may only reference a param of the instance's own service type)."""

    forgejo: ServiceCatalog

    instance: ServiceInstance

    p_secret: CatalogConfigParam

    p_map: CatalogConfigParam

    p_float: CatalogConfigParam

    p_bool: CatalogConfigParam

    p_url: CatalogConfigParam

    p_list: CatalogConfigParam

    p_int: CatalogConfigParam

    @classmethod
    def setUpTestData(cls) -> None:
        cls.forgejo = make_catalog("forgejo")
        cls.p_int = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="workers",
            value_type=IntegrationParamValueTypeChoices.INT,
            default="4",
            provider_attr="forgejo_service.workers",
        )
        cls.p_list = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="allowed_hosts",
            value_type=IntegrationParamValueTypeChoices.LIST,
        )
        cls.p_url = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="root_url",
            value_type=IntegrationParamValueTypeChoices.URL,
        )
        cls.p_bool = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="registration_open",
            value_type=IntegrationParamValueTypeChoices.BOOL,
        )
        cls.p_float = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="threshold",
            value_type=IntegrationParamValueTypeChoices.FLOAT,
        )
        cls.p_map = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="settings",
            value_type=IntegrationParamValueTypeChoices.MAP,
        )
        cls.p_secret = CatalogConfigParam.objects.create(
            catalog=cls.forgejo,
            key="smtp_password",
            value_type=IntegrationParamValueTypeChoices.SECRET,
            secret=True,
        )
        cls.instance = make_instance(cls.forgejo, hostname="forgejo")

    def test_catalog_param_str_url(self) -> None:
        self.assertIn("workers", str(self.p_int))
        self.assertIn("/plugins/services/catalog-config-params/", self.p_int.get_absolute_url())

    def test_catalog_param_unique_and_cascade(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            CatalogConfigParam.objects.create(
                catalog=self.forgejo,
                key="workers",
                value_type=IntegrationParamValueTypeChoices.INT,
            )
        other = make_catalog("openbao")
        p = CatalogConfigParam.objects.create(
            catalog=other,
            key="listen_addr",
            value_type=IntegrationParamValueTypeChoices.STRING,
        )
        other.delete()
        self.assertFalse(CatalogConfigParam.objects.filter(pk=p.pk).exists())

    def test_instance_override_valid(self) -> None:
        cv = ServiceInstanceConfigValue(instance=self.instance, param=self.p_int, value="8")
        cv.full_clean()
        cv.save()
        self.assertIn("workers", str(cv))
        self.assertIn("/plugins/services/instance-config-values/", cv.get_absolute_url())

    def test_instance_value_unique_and_cascade(self) -> None:
        ServiceInstanceConfigValue.objects.create(instance=self.instance, param=self.p_int, value="6")
        with self.assertRaises(IntegrityError), transaction.atomic():
            ServiceInstanceConfigValue(instance=self.instance, param=self.p_int, value="7").save()
        self.p_int.delete()
        self.assertEqual(ServiceInstanceConfigValue.objects.filter(param=self.p_int.pk).count(), 0)

    def test_reject_bad_int(self) -> None:
        with self.assertRaises(ValidationError):
            ServiceInstanceConfigValue(instance=self.instance, param=self.p_int, value="lots").full_clean()

    def test_reject_bad_bool(self) -> None:
        with self.assertRaises(ValidationError):
            ServiceInstanceConfigValue(instance=self.instance, param=self.p_bool, value="maybe").full_clean()
        ServiceInstanceConfigValue(instance=self.instance, param=self.p_bool, value="true").full_clean()

    def test_reject_bad_url(self) -> None:
        with self.assertRaises(ValidationError):
            ServiceInstanceConfigValue(instance=self.instance, param=self.p_url, value="not a url").full_clean()
        ServiceInstanceConfigValue(
            instance=self.instance, param=self.p_url, value="https://forgejo.example/"
        ).full_clean()

    def test_float_is_finite(self) -> None:
        ServiceInstanceConfigValue(instance=self.instance, param=self.p_float, value="0.75").full_clean()
        for value in ("lots", "nan", "inf"):
            with self.assertRaises(ValidationError):
                ServiceInstanceConfigValue(instance=self.instance, param=self.p_float, value=value).full_clean()

    def test_flat_map_requires_unique_key_value_lines(self) -> None:
        ServiceInstanceConfigValue(
            instance=self.instance,
            param=self.p_map,
            value="region=ca\nmode=strict",
        ).full_clean()
        for value in ("missing-separator", "=missing-key", "region=ca\nregion=us"):
            with self.assertRaises(ValidationError):
                ServiceInstanceConfigValue(instance=self.instance, param=self.p_map, value=value).full_clean()

    def test_reject_inline_secret(self) -> None:
        for inline in ("https://example.com/token", "user@example.com", "literaltoken"):
            with self.assertRaises(ValidationError):
                ServiceInstanceConfigValue(instance=self.instance, param=self.p_secret, value=inline).full_clean()
        ServiceInstanceConfigValue(
            instance=self.instance, param=self.p_secret, value="secret/data/forgejo/smtp"
        ).full_clean()

    def test_reject_cross_type_param(self) -> None:
        # A value may only reference a config param declared on the instance's own service type.
        openbao = make_catalog("openbao")
        foreign = CatalogConfigParam.objects.create(
            catalog=openbao,
            key="listen_addr",
            value_type=IntegrationParamValueTypeChoices.STRING,
        )
        with self.assertRaises(ValidationError):
            ServiceInstanceConfigValue(instance=self.instance, param=foreign, value="0.0.0.0").full_clean()

    def test_list_order_round_trips(self) -> None:
        value = "forgejo.example\ngit.example\nlocalhost"
        cv = ServiceInstanceConfigValue.objects.create(instance=self.instance, param=self.p_list, value=value)
        cv.refresh_from_db()
        self.assertEqual(cv.value.split("\n"), ["forgejo.example", "git.example", "localhost"])

    def test_long_multiline_value_round_trips_exactly(self) -> None:
        # Whole config files (an adopted site's live Apache vhost) are stored as one value: no 255 cap,
        # and the exact bytes — indentation, blank lines, trailing newline — survive the round trip.
        p_text = CatalogConfigParam.objects.create(
            catalog=self.forgejo,
            key="vhost_override",
            value_type=IntegrationParamValueTypeChoices.STRING,
        )
        value = (
            "<VirtualHost *:80>\n"
            + "".join(f'    Header set X-Line-{i} "{i}"\n' for i in range(60))
            + "\n</VirtualHost>\n"
        )
        self.assertGreater(len(value), 1300)
        cv = ServiceInstanceConfigValue(instance=self.instance, param=p_text, value=value)
        cv.full_clean()
        cv.save()
        cv.refresh_from_db()
        self.assertEqual(cv.value, value)


class ExtensionModelTest(TestCase):
    """CatalogExtension (the known/default extension set) + ServiceInstanceExtension (the per-instance
    declared inventory): str/url, the (catalog|instance, kind, name) uniqueness + cascade, and that an
    instance may declare ARBITRARY extensions (no CatalogExtension required)."""

    wp: ServiceCatalog

    instance: ServiceInstance

    cat_ext: CatalogExtension

    @classmethod
    def setUpTestData(cls) -> None:
        cls.wp = make_catalog("wordpress")
        cls.cat_ext = CatalogExtension.objects.create(
            catalog=cls.wp,
            kind=ExtensionKindChoices.PLUGIN,
            name="akismet",
            default_version="5.3",
            required=True,
        )
        cls.instance = make_instance(cls.wp, hostname="wp")

    def test_catalog_extension_str_url_defaults(self) -> None:
        self.assertEqual(str(self.cat_ext), "wordpress: plugin/akismet")
        self.assertIn("/plugins/services/catalog-extensions/", self.cat_ext.get_absolute_url())
        self.assertEqual(self.cat_ext.get_kind_color(), ExtensionKindChoices.colors.get("plugin"))

    def test_catalog_extension_unique_and_cascade(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            CatalogExtension.objects.create(
                catalog=self.wp,
                kind=ExtensionKindChoices.PLUGIN,
                name="akismet",
            )
        # Same name under a different kind is allowed (kind is part of the key).
        CatalogExtension.objects.create(catalog=self.wp, kind=ExtensionKindChoices.THEME, name="akismet")
        # ServiceInstance.catalog is PROTECT, so the catalog's instance goes first.
        self.instance.delete()
        self.wp.delete()
        self.assertEqual(CatalogExtension.objects.count(), 0)

    def test_instance_extension_str_url_and_defaults(self) -> None:
        ext = ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.PLUGIN,
            name="woocommerce",
            version="8.5",
        )
        self.assertEqual(str(ext), f"{self.instance}: plugin/woocommerce")
        self.assertIn("/plugins/services/instance-extensions/", ext.get_absolute_url())
        self.assertTrue(ext.enabled)
        self.assertTrue(ext.managed)

    def test_instance_extension_source_defaults_blank(self) -> None:
        ext = ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.PLUGIN,
            name="classic-editor",
        )
        self.assertEqual(ext.source_url, "")
        self.assertEqual(ext.branch, "")

    def test_instance_extension_source_and_branch_round_trip(self) -> None:
        ext = ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="wordpress_import",
            source_url="https://github.com/JamesonRGrieve/frappe-wordpress-import",
            branch="main",
            version="1ce4d33",
        )
        ext.refresh_from_db()
        self.assertEqual(ext.source_url, "https://github.com/JamesonRGrieve/frappe-wordpress-import")
        self.assertEqual(ext.branch, "main")
        self.assertEqual(ext.version, "1ce4d33")

    def test_instance_extension_source_must_be_a_url(self) -> None:
        ext = ServiceInstanceExtension(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="bad-source",
            source_url="not a url",
        )
        with self.assertRaises(ValidationError):
            ext.full_clean()

    def test_instance_extension_arbitrary_no_catalog_required(self) -> None:
        # An extension with no matching CatalogExtension is still allowed (any plugin, any instance).
        ext = ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="some-random-unlisted-app",
            enabled=False,
            managed=False,
        )
        self.assertEqual(ext.name, "some-random-unlisted-app")
        self.assertFalse(ext.enabled)
        self.assertFalse(ext.managed)

    def test_instance_extension_unique_and_cascade(self) -> None:
        ServiceInstanceExtension.objects.create(
            instance=self.instance,
            kind=ExtensionKindChoices.PLUGIN,
            name="jetpack",
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            ServiceInstanceExtension(
                instance=self.instance,
                kind=ExtensionKindChoices.PLUGIN,
                name="jetpack",
            ).save()
        self.instance.delete()
        self.assertEqual(ServiceInstanceExtension.objects.count(), 0)


class HAMirrorModelTest(TestCase):
    def test_same_type_pairing(self) -> None:
        wp = make_catalog("wordpress", ha_strategy=HAStrategyChoices.CONTENT_RSYNC)
        primary = make_instance(wp, hostname="wp-primary")
        mirror = make_instance(wp, hostname="wp-mirror")
        edge = HAMirror.objects.create(mirror=mirror, primary=primary)
        edge.full_clean()
        self.assertIn("mirror of", str(edge))

    def test_self_mirror_rejected(self) -> None:
        wp = make_catalog("wordpress")
        inst = make_instance(wp, hostname="wp")
        with self.assertRaises(ValidationError):
            HAMirror(mirror=inst, primary=inst).full_clean()

    def test_cross_type_rejected(self) -> None:
        wp = make_catalog("wordpress")
        db = make_catalog("mariadb")
        with self.assertRaises(ValidationError):
            HAMirror(mirror=make_instance(wp, hostname="wp"), primary=make_instance(db, hostname="db")).full_clean()

    def test_serving_roles_default_to_primary_without_cloudflare(self) -> None:
        wp = make_catalog("wordpress")
        edge = HAMirror.objects.create(mirror=make_instance(wp, hostname="m"), primary=make_instance(wp, hostname="p"))
        edge.refresh_from_db()
        self.assertEqual(edge.active_node, HAActiveNodeChoices.PRIMARY)
        self.assertFalse(edge.cloudflare_lb)

    def test_serving_roles_round_trip(self) -> None:
        wp = make_catalog("wordpress")
        edge = HAMirror.objects.create(
            mirror=make_instance(wp, hostname="m"),
            primary=make_instance(wp, hostname="p"),
            active_node=HAActiveNodeChoices.MIRROR,
            cloudflare_lb=True,
        )
        edge.full_clean()
        edge.refresh_from_db()
        self.assertEqual((edge.active_node, edge.cloudflare_lb), (HAActiveNodeChoices.MIRROR, True))

    def test_unknown_active_node_rejected(self) -> None:
        wp = make_catalog("wordpress")
        edge = HAMirror(
            mirror=make_instance(wp, hostname="m"), primary=make_instance(wp, hostname="p"), active_node="both"
        )
        with self.assertRaises(ValidationError):
            edge.full_clean()


class HostRoleModelTest(TestCase):
    def test_create_str_url_defaults(self) -> None:
        r = make_role("wire_fail2ban", display_name="Wire fail2ban")
        self.assertEqual(str(r), "Wire fail2ban")
        self.assertIn("/plugins/services/host-roles/", r.get_absolute_url())
        self.assertTrue(r.idempotent)

    def test_name_unique(self) -> None:
        make_role("harden_php_ini")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_role("harden_php_ini")

    def test_child_unique_and_cascade(self) -> None:
        r = make_role("harden_apache_vhost")
        HostRoleParam.objects.create(role=r, key="disable_xmlrpc", value_type=IntegrationParamValueTypeChoices.BOOL)
        with self.assertRaises(IntegrityError), transaction.atomic():
            HostRoleParam.objects.create(role=r, key="disable_xmlrpc", value_type=IntegrationParamValueTypeChoices.BOOL)
        r.delete()
        self.assertEqual(HostRoleParam.objects.count(), 0)


class HostRoleAssignmentModelTest(TestCase):
    def test_vm_target_str_url_order_default(self) -> None:
        role = make_role("wire_aide")
        vm = make_vm("ct-wp-1")
        a = make_assignment(role, target=vm)
        self.assertEqual(a.target, vm)
        self.assertEqual(a.order, 0)
        self.assertTrue(a.enabled)
        self.assertIn("/plugins/services/host-role-assignments/", a.get_absolute_url())
        self.assertEqual(str(a), f"{vm} → {role}")

    def test_device_target(self) -> None:
        role = make_role("wire_rkhunter")
        dev = create_test_device("baremetal-hr-1")
        a = make_assignment(role, target=dev)
        self.assertEqual(a.target, dev)

    def test_unique_target_role(self) -> None:
        role = make_role("harden_php_fpm_pool")
        vm = make_vm("ct-wp-2")
        make_assignment(role, target=vm)
        with self.assertRaises(IntegrityError), transaction.atomic():
            HostRoleAssignment(role=role, target=vm).save()

    def test_multiple_roles_same_target_distinct_order(self) -> None:
        vm = make_vm("ct-wp-3")
        r1, r2 = make_role("harden_php_ini"), make_role("wire_fail2ban")
        a1 = make_assignment(r1, target=vm, order=1)
        a2 = make_assignment(r2, target=vm, order=2)
        ordered = list(HostRoleAssignment.objects.filter(target_object_id=vm.pk).order_by("order"))
        self.assertEqual(ordered, [a1, a2])


class HostRoleAssignmentVarModelTest(TestCase):
    role: HostRole
    assignment: HostRoleAssignment
    p_secret: HostRoleParam
    p_str: HostRoleParam

    @classmethod
    def setUpTestData(cls) -> None:
        cls.role = make_role("harden_php_ini")
        cls.p_str = HostRoleParam.objects.create(
            role=cls.role,
            key="disable_functions",
            value_type=IntegrationParamValueTypeChoices.STRING,
            default="exec,system",
        )
        cls.p_secret = HostRoleParam.objects.create(
            role=cls.role,
            key="db_tuning_ref",
            value_type=IntegrationParamValueTypeChoices.SECRET_REF,
            secret=True,
        )
        cls.assignment = make_assignment(cls.role)

    def test_override_valid(self) -> None:
        v = HostRoleAssignmentVar(assignment=self.assignment, param=self.p_str, value="exec,system,passthru")
        v.full_clean()
        v.save()
        self.assertIn("disable_functions", str(v))
        self.assertIn("/plugins/services/host-role-assignment-vars/", v.get_absolute_url())

    def test_unique_assignment_param(self) -> None:
        HostRoleAssignmentVar.objects.create(assignment=self.assignment, param=self.p_str, value="a")
        with self.assertRaises(IntegrityError), transaction.atomic():
            HostRoleAssignmentVar(assignment=self.assignment, param=self.p_str, value="b").save()

    def test_reject_inline_secret(self) -> None:
        with self.assertRaises(ValidationError):
            HostRoleAssignmentVar(assignment=self.assignment, param=self.p_secret, value="literaltoken").full_clean()
        HostRoleAssignmentVar(
            assignment=self.assignment, param=self.p_secret, value="secret/data/wp/db_tuning"
        ).full_clean()

    def test_reject_cross_role_param(self) -> None:
        other = make_role("wire_rkhunter")
        foreign = HostRoleParam.objects.create(
            role=other, key="scan_hour", value_type=IntegrationParamValueTypeChoices.INT
        )
        with self.assertRaises(ValidationError):
            HostRoleAssignmentVar(assignment=self.assignment, param=foreign, value="3").full_clean()


class InstanceOpenBaoPathVaultTest(TestCase):
    """effective_vault: explicit vault, else the active vault of the host's tenant, else the active vault
    on an untenanted host; None when the rule finds no single vault. Only active vaults count."""

    app: ServiceCatalog

    ob: ServiceCatalog

    home: ServiceInstance

    charlies: Tenant

    bravos: Tenant

    hub: Tenant

    @classmethod
    def setUpTestData(cls) -> None:
        cls.hub, cls.bravos, cls.charlies = (
            Tenant.objects.create(name=n, slug=n) for n in ("hub", "bravos", "charlies")
        )
        cls.ob = make_catalog("openbao")
        cls.app = make_catalog("wordpress")
        cls.home = make_instance(
            cls.ob, make_vm("prod-openbao"), hostname="prod-openbao", status=ServiceInstanceStatusChoices.ACTIVE
        )

    def vm(self, name: str, tenant: Tenant | None = None) -> VirtualMachine:
        v = make_vm(name)
        v.tenant = tenant
        v.save()
        return v

    def pointer(self, host: VirtualMachine, **kwargs: Any) -> InstanceOpenBaoPath:
        inst = make_instance(self.app, host, hostname=host.name)
        return InstanceOpenBaoPath.objects.create(instance=inst, key="db", path="prod/x/db", **kwargs)

    def test_untenanted_host_uses_the_untenanted_vault(self) -> None:
        self.assertEqual(self.pointer(self.vm("prod-wiki")).effective_vault, self.home)

    def test_tenant_without_a_vault_falls_back(self) -> None:
        self.assertEqual(self.pointer(self.vm("dev-erp", self.charlies)).effective_vault, self.home)

    def test_tenant_vault_takes_over_only_when_active(self) -> None:
        p = self.pointer(self.vm("prod-wp-alphas", self.hub))
        client = make_instance(self.ob, self.vm("hub-openbao", self.hub), hostname="hub-openbao")
        self.assertEqual(p.effective_vault, self.home)
        client.status = ServiceInstanceStatusChoices.ACTIVE
        client.save()
        self.assertEqual(p.effective_vault, client)
        self.assertEqual(self.pointer(self.vm("prod-wiki")).effective_vault, self.home)

    def test_explicit_vault_wins(self) -> None:
        bravos = make_instance(
            self.ob,
            self.vm("bravos-openbao", self.bravos),
            hostname="bravos-openbao",
            status=ServiceInstanceStatusChoices.ACTIVE,
        )
        p = self.pointer(self.vm("prod-authentik"), vault=bravos)
        self.assertEqual(p.effective_vault, bravos)
        self.assertEqual(list(bravos.vault_paths.all()), [p])

    def test_two_active_vaults_for_one_tenant_resolve_to_none(self) -> None:
        for n in ("hub-openbao-a", "hub-openbao-b"):
            make_instance(self.ob, self.vm(n, self.hub), hostname=n, status=ServiceInstanceStatusChoices.ACTIVE)
        self.assertIsNone(self.pointer(self.vm("prod-wp-x", self.hub)).effective_vault)

    def test_device_host_uses_its_tenant(self) -> None:
        dev = create_test_device("hub-router")
        dev.tenant = self.hub
        dev.save()
        client = make_instance(
            self.ob,
            self.vm("hub-openbao", self.hub),
            hostname="hub-openbao",
            status=ServiceInstanceStatusChoices.ACTIVE,
        )
        self.assertEqual(self.pointer(dev).effective_vault, client)

    def test_vault_must_be_an_openbao_instance(self) -> None:
        p = InstanceOpenBaoPath(
            instance=make_instance(self.app, self.vm("a"), hostname="a"),
            key="k",
            path="p",
            vault=make_instance(self.app, self.vm("b"), hostname="b"),
        )
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_vault_in_use_is_protected(self) -> None:
        self.pointer(self.vm("prod-authentik"), vault=self.home)
        with self.assertRaises(models_ProtectedError):
            self.home.delete()


class ExternalInstanceModelTest(TestCase):
    """ServiceCatalog.external (an outside SaaS, e.g. a payment provider): its instances are accounts with
    no parent, named by hostname; every hosted catalog still needs its parent (ServiceInstance.clean)."""

    forgejo: ServiceCatalog

    square: ServiceCatalog

    @classmethod
    def setUpTestData(cls) -> None:
        cls.square = make_catalog("square", external=True, default_port=None, playbook="")
        cls.forgejo = make_catalog("forgejo")

    def test_external_instance_saves_without_parent(self) -> None:
        inst = ServiceInstance(catalog=self.square, hostname="alphas-shop-sandbox")
        inst.full_clean()
        inst.save()
        inst.refresh_from_db()
        self.assertIsNone(inst.parent_object_type)
        self.assertIsNone(inst.parent_object_id)
        self.assertIsNone(inst.parent)
        self.assertEqual(str(inst), "square @ alphas-shop-sandbox")

    def test_external_instance_rejects_a_parent(self) -> None:
        inst = ServiceInstance(catalog=self.square, hostname="acct", parent=make_vm("vm-square"))
        with self.assertRaises(ValidationError) as cm:
            inst.full_clean()
        self.assertIn("parent_object_type", cm.exception.message_dict)

    def test_external_instance_needs_a_hostname(self) -> None:
        inst = ServiceInstance(catalog=self.square, hostname="")
        with self.assertRaises(ValidationError) as cm:
            inst.full_clean()
        self.assertIn("hostname", cm.exception.message_dict)

    def test_hosted_instance_still_needs_a_parent(self) -> None:
        inst = ServiceInstance(catalog=self.forgejo, hostname="git")
        with self.assertRaises(ValidationError) as cm:
            inst.full_clean()
        self.assertIn("parent_object_type", cm.exception.message_dict)

    def test_hosted_instance_with_parent_is_valid(self) -> None:
        inst = ServiceInstance(catalog=self.forgejo, hostname="git", parent=make_vm("vm-git"))
        inst.full_clean()

    def test_catalog_external_defaults_false(self) -> None:
        self.assertFalse(self.forgejo.external)
        self.assertTrue(self.square.external)

    def test_external_instance_openbao_path_uses_the_untenanted_vault(self) -> None:
        vault = make_instance(make_catalog("openbao"), hostname="bao", status=ServiceInstanceStatusChoices.ACTIVE)
        acct = ServiceInstance.objects.create(catalog=self.square, hostname="acct")
        p = InstanceOpenBaoPath.objects.create(
            instance=acct,
            key="token",
            path="prod/example/external/square/acct/sandbox/api",
            field="token",
        )
        self.assertEqual(p.effective_vault, vault)


class ExtensionInstallTierModelTest(TestCase):
    """ServiceInstanceExtension.install_tier: an app's place in its service's install order."""

    instance: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.instance = make_instance(make_catalog("erpnext"), hostname="erp")

    def test_install_tier_defaults_blank(self) -> None:
        ext = ServiceInstanceExtension.objects.create(instance=self.instance, kind=ExtensionKindChoices.APP, name="crm")
        self.assertEqual(ext.install_tier, "")

    def test_install_tier_round_trip_every_choice(self) -> None:
        for i, (tier, _label, _color) in enumerate(ExtensionInstallTierChoices.CHOICES):
            ext = ServiceInstanceExtension.objects.create(
                instance=self.instance,
                kind=ExtensionKindChoices.APP,
                name=f"app{i}",
                install_tier=tier,
            )
            ext.refresh_from_db()
            self.assertEqual(ext.install_tier, tier)
            ext.full_clean()

    def test_install_tier_rejects_an_unknown_tier(self) -> None:
        ext = ServiceInstanceExtension(
            instance=self.instance,
            kind=ExtensionKindChoices.APP,
            name="bad",
            install_tier="sometime",
        )
        with self.assertRaises(ValidationError) as cm:
            ext.full_clean()
        self.assertIn("install_tier", cm.exception.message_dict)


class FrappeAppSetFieldsTest(TestCase):
    """The Frappe app set (card 393): an app's moves_together and required_asset_keys, an instance's
    maintenance_window. All default off or empty; the extension fields belong to apps only."""

    instance: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.instance = make_instance(make_catalog("erpnext"), hostname="erp")

    def extension(self, kind: str = ExtensionKindChoices.APP, **fields: Any) -> ServiceInstanceExtension:
        return ServiceInstanceExtension(instance=self.instance, kind=kind, name="crm", **fields)

    def test_defaults(self) -> None:
        ext = ServiceInstanceExtension.objects.create(instance=self.instance, kind=ExtensionKindChoices.APP, name="crm")
        ext.refresh_from_db()
        self.assertEqual((ext.moves_together, ext.required_asset_keys), (False, []))
        self.assertFalse(self.instance.maintenance_window)

    def test_an_app_moves_with_the_set_and_lists_its_asset_keys(self) -> None:
        ext = self.extension(moves_together=True, required_asset_keys=["crm.bundle.js", "crm.bundle.css"])
        ext.full_clean()
        ext.save()
        ext.refresh_from_db()
        self.assertEqual((ext.moves_together, ext.required_asset_keys), (True, ["crm.bundle.js", "crm.bundle.css"]))

    def test_the_rules(self) -> None:
        cases: list[tuple[str, dict[str, Any], str, str]] = [
            (
                ExtensionKindChoices.PLUGIN,
                {"moves_together": True},
                "moves_together",
                "Only an app moves with the set.",
            ),
            (
                ExtensionKindChoices.THEME,
                {"required_asset_keys": ["a"]},
                "required_asset_keys",
                "Only an app has required asset keys.",
            ),
            (ExtensionKindChoices.APP, {"required_asset_keys": ["a", "a"]}, "required_asset_keys", "List each"),
            (ExtensionKindChoices.APP, {"required_asset_keys": ["a", " "]}, "required_asset_keys", "none blank"),
        ]
        for kind, fields, field, message in cases:
            with self.subTest(kind=kind, fields=fields), self.assertRaises(ValidationError) as cm:
                self.extension(kind, **fields).full_clean()
            self.assertIn(message, " ".join(cm.exception.message_dict[field]))

    def test_other_kinds_without_the_fields_are_valid(self) -> None:
        self.extension(ExtensionKindChoices.PLUGIN).full_clean()

    def test_the_maintenance_window_round_trips(self) -> None:
        self.instance.maintenance_window = True
        self.instance.full_clean()
        self.instance.save()
        self.instance.refresh_from_db()
        self.assertTrue(self.instance.maintenance_window)

    def test_only_an_erpnext_instance_has_a_maintenance_window(self) -> None:
        other = make_instance(make_catalog("forgejo"), hostname="git", maintenance_window=True)
        with self.assertRaises(ValidationError) as cm:
            other.full_clean()
        self.assertEqual(
            cm.exception.message_dict["maintenance_window"], ["Only an erpnext instance has a maintenance window."]
        )


class InstanceOpenBaoPathGeneratorTest(TestCase):
    """generator: blank (supplied) by default; pointers at one path + effective field may not name two
    different generators, while blank beside a generator is allowed (the consumer checks whole-leaf marking)."""

    app: ServiceCatalog

    b: ServiceInstance

    a: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.app = make_catalog("wordpress")
        cls.a = make_instance(cls.app, hostname="prod-wp-alphas")
        cls.b = make_instance(cls.app, hostname="prod-wp-alphas-mirror")

    def pointer(
        self,
        instance: ServiceInstance,
        generator: str,
        key: str = "db",
        field: str = "",
        path: str = "prod/hub/guest/alphas/svc/db",
    ) -> InstanceOpenBaoPath:
        p = InstanceOpenBaoPath(instance=instance, key=key, path=path, field=field, generator=generator)
        p.full_clean()
        p.save()
        return p

    def test_defaults_to_supplied(self) -> None:
        p = InstanceOpenBaoPath.objects.create(instance=self.a, key="db", path="prod/x")
        self.assertEqual(p.generator, InstanceOpenBaoPathGeneratorChoices.SUPPLIED)

    def test_blank_beside_a_generator_is_accepted(self) -> None:
        self.pointer(self.a, "")
        self.pointer(self.b, "alnum32")
        self.pointer(self.a, "policy32", key="other", path="prod/hub/guest/alphas/svc/other")

    def test_marking_one_twin_at_a_time_is_accepted(self) -> None:
        first, second = self.pointer(self.a, ""), self.pointer(self.b, "")
        for p in (first, second):
            p.generator = "alnum32"
            p.full_clean()
            p.save()
        self.assertEqual(set(InstanceOpenBaoPath.objects.values_list("generator", flat=True)), {"alnum32"})

    def test_same_generator_is_accepted(self) -> None:
        self.pointer(self.a, "alnum32")
        self.pointer(self.b, "alnum32")

    def test_different_generators_on_one_leaf_field_are_rejected(self) -> None:
        self.pointer(self.a, "alnum32")
        with self.assertRaises(ValidationError) as e:
            self.pointer(self.b, "policy32")
        self.assertIn("generator", e.exception.message_dict)

    def test_effective_field_decides_the_leaf_field(self) -> None:
        self.pointer(self.a, "alnum32", key="admin_password", field="password")
        with self.assertRaises(ValidationError):
            self.pointer(self.b, "policy32", key="password")
        self.pointer(self.b, "policy32", key="token")

    def test_editing_a_row_does_not_clash_with_itself(self) -> None:
        p = self.pointer(self.a, "alnum32")
        p.generator = "policy32"
        p.full_clean()


class InstanceOpenBaoPathGeneratorKindsTest(TestCase):
    """fernet32, ed25519, ed25519_public and config: an ed25519_public pointer needs an ed25519 pointer at
    the same path; a config pointer needs the instance's <catalog>_<key> config value; the two-marks rule
    still holds across the new values."""

    app: ServiceCatalog

    p_user: CatalogConfigParam

    other: ServiceInstance

    inst: ServiceInstance

    @classmethod
    def setUpTestData(cls) -> None:
        cls.app = make_catalog("nextcloud")
        cls.inst = make_instance(cls.app, hostname="prod-nextcloud")
        cls.other = make_instance(cls.app, hostname="prod-nextcloud-2")
        cls.p_user = CatalogConfigParam.objects.create(
            catalog=cls.app,
            key="nextcloud_admin_user",
            value_type=IntegrationParamValueTypeChoices.STRING,
            default="",
            provider_attr="",
        )

    def pointer(
        self, generator: str, key: str, path: str, instance: ServiceInstance | None = None, field: str = ""
    ) -> InstanceOpenBaoPath:
        p = InstanceOpenBaoPath(instance=instance or self.inst, key=key, path=path, field=field, generator=generator)
        p.full_clean()
        p.save()
        return p

    def test_new_values_are_valid_choices(self) -> None:
        for i, g in enumerate(("fernet32", "ed25519")):
            self.assertEqual(self.pointer(g, f"k{i}", f"prod/example/guest/x/svc/k{i}").generator, g)

    def test_public_half_needs_its_private_key(self) -> None:
        with self.assertRaises(ValidationError) as e:
            self.pointer("ed25519_public", "deploy_pub", "prod/example/guest/x/svc/deploy", field="public_key")
        self.assertIn("generator", e.exception.message_dict)
        self.pointer("ed25519", "deploy_key", "prod/example/guest/x/svc/deploy", field="private_key")
        self.pointer("ed25519_public", "deploy_pub", "prod/example/guest/x/svc/deploy", field="public_key")

    def test_private_key_elsewhere_does_not_count(self) -> None:
        self.pointer("ed25519", "deploy_key", "prod/example/guest/x/svc/other", field="private_key")
        with self.assertRaises(ValidationError):
            self.pointer("ed25519_public", "deploy_pub", "prod/example/guest/x/svc/deploy", field="public_key")

    def test_config_needs_the_instance_config_value(self) -> None:
        with self.assertRaises(ValidationError) as e:
            self.pointer("config", "admin_user", "prod/example/guest/x/svc/admin", field="username")
        self.assertIn("nextcloud_admin_user", str(e.exception))
        ServiceInstanceConfigValue.objects.create(instance=self.other, param=self.p_user, value="ops")
        with self.assertRaises(ValidationError):
            self.pointer("config", "admin_user", "prod/example/guest/x/svc/admin", field="username")
        ServiceInstanceConfigValue.objects.create(instance=self.inst, param=self.p_user, value="admin")
        self.pointer("config", "admin_user", "prod/example/guest/x/svc/admin", field="username")

    def test_two_marks_rule_still_rejects_fernet_beside_alnum(self) -> None:
        self.pointer("alnum32", "secret_key", "prod/example/guest/x/svc/app", field="key")
        with self.assertRaises(ValidationError):
            self.pointer("fernet32", "secret_key", "prod/example/guest/x/svc/app", instance=self.other, field="key")

    def test_ntfy_values_are_valid_choices(self) -> None:
        for i, g in enumerate(("bcrypt32", "tk_lower29")):
            self.assertEqual(self.pointer(g, f"n{i}", f"prod/example/guest/x/svc/n{i}").generator, g)

    def test_bcrypt_password_needs_its_hash(self) -> None:
        with self.assertRaises(ValidationError) as e:
            self.pointer("bcrypt32_password", "admin_password", "prod/example/guest/x/svc/ntfy", field="password")
        self.assertIn("bcrypt32 hash", str(e.exception))
        self.pointer("bcrypt32", "admin_hash", "prod/example/guest/x/svc/ntfy", field="hash")
        p = self.pointer("bcrypt32_password", "admin_password", "prod/example/guest/x/svc/ntfy", field="password")
        self.assertEqual(p.generator, "bcrypt32_password")

    def test_bcrypt_hash_elsewhere_does_not_count(self) -> None:
        self.pointer("bcrypt32", "admin_hash", "prod/example/guest/x/svc/other", field="hash")
        with self.assertRaises(ValidationError):
            self.pointer("bcrypt32_password", "admin_password", "prod/example/guest/x/svc/ntfy", field="password")
