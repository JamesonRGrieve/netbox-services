# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks). Composes the explicit CRUD
mixins (no GraphQL type yet). Integration create_data is kept within the cardinality rules (shared,
unbounded provider) so the pre_save backstop accepts every created edge."""

from __future__ import annotations

import unittest
from typing import Any, ClassVar

from django.db.models import Model
from django.urls import reverse
from ipam.models import VLAN, Prefix
from netaddr import IPNetwork
from utilities.testing import APIViewTestCases
from virtualization.models import Cluster, ClusterType

from ..choices import ExtensionKindChoices, IntegrationParamValueTypeChoices, SecretKindChoices
from ..models import (
    CatalogConfigParam,
    CatalogCredential,
    CatalogExtension,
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
    RotationPolicy,
    ServiceCatalog,
    ServiceInstance,
    ServiceInstanceConfigValue,
    ServiceInstanceExtension,
)
from .utils import make_assignment, make_catalog, make_instance, make_role, make_vm


class CRUDTestBase(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under the `plugins-api:<app_label>-api` namespace;
    # without this override the test base reverses `<app_label>-api:…` (no
    # `plugins-api` prefix) → NoReverseMatch. See utilities/testing/api.py.
    view_namespace = "plugins-api:netbox_services"

    @classmethod
    def setUpClass(cls) -> None:
        if cls is CRUDTestBase:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


class ServiceCatalogAPITest(CRUDTestBase):
    model: type[Model] = ServiceCatalog
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "display_name", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"tier": 2}

    @classmethod
    def setUpTestData(cls) -> None:
        for n in ("forgejo", "openbao", "authentik"):
            make_catalog(n)
        cls.create_data = [
            {"name": "nextcloud", "display_name": "Nextcloud", "default_port": 80},
            {"name": "stalwart", "display_name": "Stalwart", "default_port": 443},
            {"name": "alloy", "display_name": "Alloy"},
        ]


class CatalogCredentialAPITest(CRUDTestBase):
    model: type[Model] = CatalogCredential
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["cred_id", "display", "id", "url"]
    bulk_update_data: ClassVar[Any] = {"length": 32}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("authentik")
        CatalogCredential.objects.bulk_create(
            [CatalogCredential(catalog=cat, cred_id=f"c{i}", deploy_var=f"v{i}") for i in range(3)]
        )
        cls.create_data = [
            {"catalog": cat.pk, "cred_id": "admin_pass", "length": 24, "deploy_var": "authentik_admin_password"},
            {"catalog": cat.pk, "cred_id": "db_pass", "length": 32, "deploy_var": "authentik_db_password"},
            {"catalog": cat.pk, "cred_id": "api_pass", "deploy_var": "authentik_api"},
        ]


class CatalogTokenAPITest(CRUDTestBase):
    model: type[Model] = CatalogToken
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"output_var": "out_file"}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("openbao")
        CatalogToken.objects.bulk_create(
            [CatalogToken(catalog=cat, name=f"t{i}", output_var=f"o{i}") for i in range(3)]
        )
        cls.create_data = [
            {"catalog": cat.pk, "name": "openbao_addr", "output_var": "addr_file"},
            {"catalog": cat.pk, "name": "admin_token", "output_var": "token_file"},
            {"catalog": cat.pk, "name": "openbao_unseal_key", "output_var": "unseal_file"},
        ]


class CatalogSecondaryPortAPITest(CRUDTestBase):
    model: type[Model] = CatalogSecondaryPort
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "port", "protocol", "url"]
    bulk_update_data: ClassVar[Any] = {"name": "renamed"}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("forgejo")
        CatalogSecondaryPort.objects.bulk_create(
            [CatalogSecondaryPort(catalog=cat, port=p, name=f"p{p}") for p in (2200, 2201, 2202)]
        )
        cls.create_data = [
            {"catalog": cat.pk, "port": 2222, "protocol": "tcp", "name": "ssh"},
            {"catalog": cat.pk, "port": 9418, "protocol": "tcp", "name": "git"},
            {"catalog": cat.pk, "port": 53, "protocol": "udp", "name": "dns"},
        ]


class IntegrationCatalogAPITest(CRUDTestBase):
    model: type[Model] = IntegrationCatalog
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "requires_service", "type", "url"]
    bulk_update_data: ClassVar[Any] = {"provider_scope": "dedicated"}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("authentik")
        IntegrationCatalog.objects.bulk_create(
            [IntegrationCatalog(catalog=cat, type=f"svc{i}", requires_service=f"svc{i}") for i in range(3)]
        )
        cls.create_data = [
            {"catalog": cat.pk, "type": "openbao", "requires_service": "openbao", "consumer_max": 1},
            {"catalog": cat.pk, "type": "stalwart", "requires_service": "stalwart"},
            {"catalog": cat.pk, "type": "alloy", "requires_service": "alloy", "provider_scope": "shared"},
        ]


class IntegrationCatalogParamAPITest(CRUDTestBase):
    model: type[Model] = IntegrationCatalogParam
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "key", "url", "value_type"]
    bulk_update_data: ClassVar[Any] = {"required": True}

    @classmethod
    def setUpTestData(cls) -> None:
        icat = IntegrationCatalog.objects.create(
            catalog=make_catalog("authentik"), type="openbao", requires_service="openbao"
        )
        IntegrationCatalogParam.objects.bulk_create(
            [
                IntegrationCatalogParam(
                    integration_catalog=icat, key=f"k{i}", value_type=IntegrationParamValueTypeChoices.STRING
                )
                for i in range(3)
            ]
        )
        cls.create_data = [
            {"integration_catalog": icat.pk, "key": "db_index", "value_type": "int", "default": "0"},
            {"integration_catalog": icat.pk, "key": "scopes", "value_type": "list", "required": True},
            {"integration_catalog": icat.pk, "key": "client_secret", "value_type": "secret_ref", "secret": True},
        ]


class CatalogConfigParamAPITest(CRUDTestBase):
    model: type[Model] = CatalogConfigParam
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "key", "url", "value_type"]
    bulk_update_data: ClassVar[Any] = {"required": True}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("forgejo")
        CatalogConfigParam.objects.bulk_create(
            [
                CatalogConfigParam(catalog=cat, key=f"k{i}", value_type=IntegrationParamValueTypeChoices.STRING)
                for i in range(3)
            ]
        )
        cls.create_data = [
            {
                "catalog": cat.pk,
                "key": "workers",
                "value_type": "int",
                "default": "4",
                "provider_attr": "forgejo_service.workers",
            },
            {"catalog": cat.pk, "key": "allowed_hosts", "value_type": "list", "required": True},
            {"catalog": cat.pk, "key": "smtp_password", "value_type": "secret_ref", "secret": True},
            {
                "catalog": cat.pk,
                "key": "force_ssl",
                "value_type": "bool",
                "mirror_mode": "fixed",
                "mirror_value": "false",
            },
            {"catalog": cat.pk, "key": "sso_slug", "value_type": "string", "mirror_mode": "omit"},
        ]


class CatalogExtensionAPITest(CRUDTestBase):
    model: type[Model] = CatalogExtension
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "kind", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"required": True}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("wordpress")
        CatalogExtension.objects.bulk_create(
            [CatalogExtension(catalog=cat, kind=ExtensionKindChoices.PLUGIN, name=f"plugin{i}") for i in range(3)]
        )
        cls.create_data = [
            {"catalog": cat.pk, "kind": "plugin", "name": "akismet", "default_version": "5.3", "required": True},
            {"catalog": cat.pk, "kind": "theme", "name": "twentytwentyfour"},
            {"catalog": cat.pk, "kind": "app", "name": "multisite"},
        ]


class CatalogTestStateAPITest(CRUDTestBase):
    model: type[Model] = CatalogTestState
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "distro", "id", "url"]
    bulk_update_data: ClassVar[Any] = {"install": True}

    @classmethod
    def setUpTestData(cls) -> None:
        c1, c2, c3 = make_catalog("a"), make_catalog("b"), make_catalog("c")
        CatalogTestState.objects.bulk_create(
            [
                CatalogTestState(catalog=c1, distro="debian"),
                CatalogTestState(catalog=c2, distro="debian"),
                CatalogTestState(catalog=c3, distro="debian"),
            ]
        )
        cls.create_data = [
            {"catalog": c1.pk, "distro": "alpine", "install": True, "init": True},
            {"catalog": c2.pk, "distro": "alpine", "install": True},
            {"catalog": c3.pk, "distro": "redhat", "install": False},
        ]


class CatalogTestIntegrationAPITest(CRUDTestBase):
    model: type[Model] = CatalogTestIntegration
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "passed", "provider_service", "url"]
    bulk_update_data: ClassVar[Any] = {"passed": True}

    @classmethod
    def setUpTestData(cls) -> None:
        ts = CatalogTestState.objects.create(catalog=make_catalog("nextcloud"), distro="debian")
        CatalogTestIntegration.objects.bulk_create(
            [CatalogTestIntegration(test_state=ts, provider_service=f"p{i}") for i in range(3)]
        )
        cls.create_data = [
            {"test_state": ts.pk, "provider_service": "openbao", "passed": True},
            {"test_state": ts.pk, "provider_service": "authentik", "passed": False},
            {"test_state": ts.pk, "provider_service": "alloy", "passed": True},
        ]


class ServiceInstanceAPITest(CRUDTestBase):
    model: type[Model] = ServiceInstance
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["catalog", "display", "hostname", "id", "status", "url"]
    bulk_update_data: ClassVar[Any] = {"status": "active"}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("forgejo")
        for i in range(3):
            make_instance(cat, parent=make_vm(f"vm-existing-{i}"), hostname=f"existing-{i}")
        vms = [make_vm(f"vm-new-{i}") for i in range(3)]
        ct = "virtualization.virtualmachine"
        cls.create_data = [
            {
                "catalog": cat.pk,
                "parent_object_type": ct,
                "parent_object_id": vms[0].pk,
                "hostname": "n0",
                "status": "staged",
            },
            {
                "catalog": cat.pk,
                "parent_object_type": ct,
                "parent_object_id": vms[1].pk,
                "hostname": "n1",
                "status": "active",
            },
            {"catalog": cat.pk, "parent_object_type": ct, "parent_object_id": vms[2].pk, "hostname": "n2"},
        ]

    def test_catalog_fk_fields_denormalized(self) -> None:
        """The catalog FK's provider-contract fields (playbook / default_port /
        requires_database) are denormalized onto the instance, so the tofu-services
        reader resolves them in a single fetch — no separate catalog GET."""
        self.add_permissions("netbox_services.view_serviceinstance")
        cat = make_catalog(
            "wordpress",
            requires_database=True,
            default_port=443,
            playbook="applications/wordpress/baremetal/install_wordpress.yml",
        )
        inst = make_instance(cat, hostname="wp")
        url = reverse("plugins-api:netbox_services-api:serviceinstance-detail", kwargs={"pk": inst.pk})
        response = self.client.get(url, **self.header)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["catalog_playbook"], cat.playbook)
        self.assertEqual(response.data["catalog_default_port"], 443)
        self.assertEqual(response.data["catalog_requires_database"], True)
        self.assertIsNone(response.data["catalog_install_memory"])
        self.assertIsNone(response.data["catalog_install_cores"])

    def test_catalog_install_size_denormalized(self) -> None:
        """The catalog's build-time size rides on the instance, so hv/pve can size a
        staged guest for its build in the same single fetch."""
        self.add_permissions("netbox_services.view_serviceinstance")
        cat = make_catalog("documenso", install_memory=12288, install_cores=4)
        inst = make_instance(cat, hostname="esign")
        url = reverse("plugins-api:netbox_services-api:serviceinstance-detail", kwargs={"pk": inst.pk})
        response = self.client.get(url, **self.header)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["catalog_install_memory"], 12288)
        self.assertEqual(response.data["catalog_install_cores"], 4)

    def test_a_maintenance_window_is_served_everywhere_and_set_on_erpnext_only(self) -> None:
        """Every instance serves maintenance_window (false unless set); true is accepted on an erpnext
        instance and refused with a 400 on any other catalog (Tofu, card 393)."""
        self.add_permissions("netbox_services.view_serviceinstance", "netbox_services.change_serviceinstance")
        erp = make_instance(make_catalog("erpnext"), parent=make_vm("vm-erp"), hostname="erp")
        git = ServiceInstance.objects.get(hostname="existing-0")

        def url(inst: ServiceInstance) -> str:
            return reverse("plugins-api:netbox_services-api:serviceinstance-detail", kwargs={"pk": inst.pk})

        self.assertIs(self.client.get(url(git), **self.header).data["maintenance_window"], False)
        r = self.client.patch(url(erp), {"maintenance_window": True}, format="json", **self.header)
        self.assertEqual(r.status_code, 200)
        self.assertIs(r.data["maintenance_window"], True)
        r = self.client.patch(url(git), {"maintenance_window": True}, format="json", **self.header)
        self.assertEqual(r.status_code, 400)
        self.assertIn("maintenance_window", r.data)


class ExternalServiceInstanceAPITest(CRUDTestBase):
    """An external catalog's instance (an outside SaaS account) is created over the API with no parent;
    a hosted catalog's instance without one is refused (ServiceInstance.clean through full_clean)."""

    square: ServiceCatalog

    # Its own query-count key: it lists the same model as another API test with other rows (NetBox 4.7).
    query_count_model_label: ClassVar[str] = "serviceinstance-external"
    model: type[Model] = ServiceInstance
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["catalog", "display", "hostname", "id", "status", "url"]
    bulk_update_data: ClassVar[Any] = {"status": "active"}

    @classmethod
    def setUpTestData(cls) -> None:
        cls.square = make_catalog("square", external=True, default_port=None, playbook="")
        for i in range(3):
            ServiceInstance.objects.create(catalog=cls.square, hostname=f"existing-{i}")
        cls.create_data = [
            {"catalog": cls.square.pk, "hostname": "handmade-by-hannah-sandbox", "status": "active"},
            {"catalog": cls.square.pk, "hostname": "handmade-by-hannah-production"},
            {
                "catalog": cls.square.pk,
                "hostname": "another-account",
                "parent_object_type": None,
                "parent_object_id": None,
            },
        ]

    def test_external_flag_denormalized_and_parent_null(self) -> None:
        self.add_permissions("netbox_services.view_serviceinstance")
        inst = ServiceInstance.objects.get(hostname="existing-0")
        url = reverse("plugins-api:netbox_services-api:serviceinstance-detail", kwargs={"pk": inst.pk})
        data = self.client.get(url, **self.header).data
        self.assertTrue(data["catalog_external"])
        self.assertIsNone(data["parent"])
        self.assertIsNone(data["parent_object_type"])

    def test_hosted_instance_without_parent_is_refused(self) -> None:
        self.add_permissions("netbox_services.add_serviceinstance")
        forgejo = make_catalog("forgejo")
        url = reverse("plugins-api:netbox_services-api:serviceinstance-list")
        r = self.client.post(url, {"catalog": forgejo.pk, "hostname": "git"}, format="json", **self.header)
        self.assertEqual(r.status_code, 400)

    def test_external_instance_with_parent_is_refused(self) -> None:
        self.add_permissions("netbox_services.add_serviceinstance")
        vm = make_vm("vm-square")
        url = reverse("plugins-api:netbox_services-api:serviceinstance-list")
        r = self.client.post(
            url,
            {
                "catalog": self.square.pk,
                "hostname": "x",
                "parent_object_type": "virtualization.virtualmachine",
                "parent_object_id": vm.pk,
            },
            format="json",
            **self.header,
        )
        self.assertEqual(r.status_code, 400)


class InstanceOpenBaoPathAPITest(CRUDTestBase):
    model: type[Model] = InstanceOpenBaoPath
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "key", "url"]
    bulk_update_data: ClassVar[Any] = {"path": "secret/data/renamed"}

    @classmethod
    def setUpTestData(cls) -> None:
        inst = make_instance(make_catalog("authentik"), hostname="authentik")
        InstanceOpenBaoPath.objects.bulk_create(
            [InstanceOpenBaoPath(instance=inst, key=f"k{i}", path=f"secret/data/k{i}") for i in range(3)]
        )
        cls.create_data = [
            # `field` names the key inside a grammar leaf when it differs from the logical key.
            {"instance": inst.pk, "key": "admin_pass", "path": "secret/data/authentik/admin", "field": "password"},
            {"instance": inst.pk, "key": "db_pass", "path": "secret/data/authentik/db"},
            {"instance": inst.pk, "key": "api_token", "path": "secret/data/authentik/api", "field": "token"},
        ]

    def test_field_defaults_blank_and_round_trips(self) -> None:
        self.add_permissions("netbox_services.view_instanceopenbaopath")
        blank = InstanceOpenBaoPath.objects.get(key="k0")
        self.assertEqual(blank.field, "")
        blank.field = "password"
        blank.full_clean()
        blank.save()
        url = reverse("plugins-api:netbox_services-api:instanceopenbaopath-detail", kwargs={"pk": blank.pk})
        self.assertEqual(self.client.get(url, **self.header).data["field"], "password")

    def test_vault_and_effective_vault_round_trip(self) -> None:
        self.add_permissions("netbox_services.view_instanceopenbaopath", "netbox_services.change_instanceopenbaopath")
        home = make_instance(make_catalog("openbao"), hostname="prod-openbao", status="active")
        p = InstanceOpenBaoPath.objects.get(key="k1")
        url = reverse("plugins-api:netbox_services-api:instanceopenbaopath-detail", kwargs={"pk": p.pk})
        data = self.client.get(url, **self.header).data
        self.assertIsNone(data["vault"])
        self.assertEqual(data["effective_vault"]["id"], home.pk)
        other = make_instance(make_catalog("openbao-other-catalog"), hostname="not-a-vault")
        r = self.client.patch(url, {"vault": other.pk}, format="json", **self.header)
        self.assertEqual(r.status_code, 400)
        r = self.client.patch(url, {"vault": home.pk}, format="json", **self.header)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["vault"]["id"], home.pk)

    def test_generator_round_trips_and_filters(self) -> None:
        self.add_permissions("netbox_services.view_instanceopenbaopath", "netbox_services.change_instanceopenbaopath")
        p, twin = InstanceOpenBaoPath.objects.get(key="k2"), InstanceOpenBaoPath.objects.get(key="k0")
        url = reverse("plugins-api:netbox_services-api:instanceopenbaopath-detail", kwargs={"pk": p.pk})
        self.assertEqual(self.client.get(url, **self.header).data["generator"], "")
        r = self.client.patch(url, {"generator": "alnum32"}, format="json", **self.header)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["generator"], "alnum32")
        self.assertEqual(self.client.patch(url, {"generator": "bogus"}, format="json", **self.header).status_code, 400)
        twin_url = reverse("plugins-api:netbox_services-api:instanceopenbaopath-detail", kwargs={"pk": twin.pk})
        self.client.patch(twin_url, {"path": p.path, "field": "k2"}, format="json", **self.header)
        self.assertEqual(
            self.client.patch(twin_url, {"generator": "policy32"}, format="json", **self.header).status_code, 400
        )
        self.assertEqual(
            self.client.patch(twin_url, {"generator": "alnum32"}, format="json", **self.header).status_code, 200
        )
        listed = self.client.get(
            reverse("plugins-api:netbox_services-api:instanceopenbaopath-list") + "?generator=alnum32", **self.header
        ).data
        self.assertEqual(sorted(r["key"] for r in listed["results"]), ["k0", "k2"])

    def test_new_generator_values_round_trip(self) -> None:
        self.add_permissions("netbox_services.view_instanceopenbaopath", "netbox_services.change_instanceopenbaopath")

        def url(p: InstanceOpenBaoPath) -> str:
            return reverse("plugins-api:netbox_services-api:instanceopenbaopath-detail", kwargs={"pk": p.pk})

        priv, pub = InstanceOpenBaoPath.objects.get(key="k0"), InstanceOpenBaoPath.objects.get(key="k1")
        r = self.client.patch(
            url(priv),
            {"path": "secret/data/deploy", "field": "private_key", "generator": "ed25519"},
            format="json",
            **self.header,
        )
        self.assertEqual((r.status_code, r.data["generator"]), (200, "ed25519"))
        r = self.client.patch(
            url(pub),
            {"path": "secret/data/deploy", "field": "public_key", "generator": "ed25519_public"},
            format="json",
            **self.header,
        )
        self.assertEqual((r.status_code, r.data["generator"]), (200, "ed25519_public"))
        r = self.client.patch(
            url(InstanceOpenBaoPath.objects.get(key="k2")), {"generator": "fernet32"}, format="json", **self.header
        )
        self.assertEqual((r.status_code, r.data["generator"]), (200, "fernet32"))
        self.assertEqual(
            self.client.patch(
                url(InstanceOpenBaoPath.objects.get(key="k2")), {"generator": "config"}, format="json", **self.header
            ).status_code,
            400,
        )
        listed = self.client.get(
            reverse("plugins-api:netbox_services-api:instanceopenbaopath-list") + "?generator=fernet32", **self.header
        ).data
        self.assertEqual([r["key"] for r in listed["results"]], ["k2"])


class ServiceInstanceConfigValueAPITest(CRUDTestBase):
    file_param: CatalogConfigParam
    model: type[Model] = ServiceInstanceConfigValue
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "param", "url", "value"]
    bulk_update_data: ClassVar[Any] = {"value": "changed"}

    @classmethod
    def setUpTestData(cls) -> None:
        cat = make_catalog("forgejo")
        # STRING params so every created/updated value parses; distinct params so (instance, param)
        # stays unique. API create runs full_clean(), so each param must belong to the instance's type.
        params = [
            CatalogConfigParam.objects.create(
                catalog=cat, key=f"k{i}", value_type=IntegrationParamValueTypeChoices.STRING
            )
            for i in range(6)
        ]
        inst = make_instance(cat, hostname="forgejo")
        ServiceInstanceConfigValue.objects.bulk_create(
            [ServiceInstanceConfigValue(instance=inst, param=params[i], value="v") for i in range(3)]
        )
        cls.create_data = [
            {"instance": inst.pk, "param": params[3].pk, "value": "listen"},
            {"instance": inst.pk, "param": params[4].pk, "value": "web"},
            {"instance": inst.pk, "param": params[5].pk, "value": "app"},
        ]
        cls.file_param = CatalogConfigParam.objects.create(
            catalog=cat, key="vhost_override", value_type=IntegrationParamValueTypeChoices.STRING
        )
        cls.inst = inst

    def test_value_whitespace_is_preserved(self) -> None:
        # A value can be a whole config file; the API must store it byte-for-byte. DRF trims by
        # default, which dropped every file's trailing newline and made each adopted file a diff.
        self.add_permissions("netbox_services.add_serviceinstanceconfigvalue")
        value = "  <VirtualHost *:80>\n    ServerName example.test\n</VirtualHost>\n"
        resp = self.client.post(
            reverse("plugins-api:netbox_services-api:serviceinstanceconfigvalue-list"),
            {"instance": self.inst.pk, "param": self.file_param.pk, "value": value},
            format="json",
            **self.header,
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.data["value"], value)
        self.assertEqual(ServiceInstanceConfigValue.objects.get(pk=resp.data["id"]).value, value)


class ServiceInstanceExtensionAPITest(CRUDTestBase):
    model: type[Model] = ServiceInstanceExtension
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "kind", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"enabled": False}

    @classmethod
    def setUpTestData(cls) -> None:
        inst = make_instance(make_catalog("wordpress"), hostname="wp")
        ServiceInstanceExtension.objects.bulk_create(
            [
                ServiceInstanceExtension(instance=inst, kind=ExtensionKindChoices.PLUGIN, name=f"plugin{i}")
                for i in range(3)
            ]
        )
        cls.create_data = [
            {"instance": inst.pk, "kind": "plugin", "name": "akismet", "version": "5.3"},
            {"instance": inst.pk, "kind": "plugin", "name": "woocommerce", "enabled": False},
            {"instance": inst.pk, "kind": "theme", "name": "twentytwentyfour", "managed": False},
            {
                "instance": inst.pk,
                "kind": "app",
                "name": "wordpress_import",
                "source_url": "https://github.com/JamesonRGrieve/frappe-wordpress-import",
                "branch": "main",
            },
            {
                "instance": inst.pk,
                "kind": "plugin",
                "name": "netbox-plugin-dns",
                "version": "1.5.8",
                "module": "netbox_dns",
                "position": 10,
            },
            {"instance": inst.pk, "kind": "app", "name": "payment_square", "install_tier": "dependent"},
            {
                "instance": inst.pk,
                "kind": "app",
                "name": "crm",
                "moves_together": True,
                "required_asset_keys": ["crm.bundle.js"],
            },
        ]


class IntegrationAPITest(CRUDTestBase):
    consumer: ServiceInstance
    model: type[Model] = Integration
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "type", "url"]
    bulk_update_data: ClassVar[Any] = {"description": "updated"}

    @classmethod
    def setUpTestData(cls) -> None:
        openbao = make_catalog("openbao")
        authentik = make_catalog("authentik")
        IntegrationCatalog.objects.create(catalog=authentik, type="openbao", requires_service="openbao")
        cls.consumer = make_instance(authentik, hostname="authentik")
        providers = [make_instance(openbao, hostname=f"openbao-{i}") for i in range(6)]
        # Existing edges (bulk_create skips the pre_save signal) — distinct providers.
        Integration.objects.bulk_create(
            [Integration(consumer=cls.consumer, provider=providers[i], type="openbao") for i in range(3)]
        )
        cls.create_data = [
            {"consumer": cls.consumer.pk, "provider": providers[3].pk, "type": "openbao"},
            {"consumer": cls.consumer.pk, "provider": providers[4].pk, "type": "openbao"},
            {"consumer": cls.consumer.pk, "provider": providers[5].pk, "type": "openbao"},
        ]


class IntegrationParamAPITest(CRUDTestBase):
    model: type[Model] = IntegrationParam
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "key", "url"]
    bulk_update_data: ClassVar[Any] = {"value": "changed"}

    @classmethod
    def setUpTestData(cls) -> None:
        authentik = make_catalog("authentik")
        openbao = make_catalog("openbao")
        icat = IntegrationCatalog.objects.create(catalog=authentik, type="openbao", requires_service="openbao")
        # Declared catalog params for every key the tests touch (create + existing); API create runs
        # full_clean(), so each key must be declared and each value must parse for its value_type.
        for key, vt in (
            ("k0", "string"),
            ("k1", "string"),
            ("k2", "string"),
            ("db_index", "int"),
            ("bucket", "string"),
            ("from_address", "string"),
        ):
            IntegrationCatalogParam.objects.create(integration_catalog=icat, key=key, value_type=vt)
        consumer = make_instance(authentik, hostname="authentik")
        provider = make_instance(openbao, hostname="openbao")
        edge = Integration.objects.create(consumer=consumer, provider=provider, type="openbao")
        IntegrationParam.objects.bulk_create(
            [IntegrationParam(integration=edge, key=f"k{i}", value="v") for i in range(3)]
        )
        cls.create_data = [
            {"integration": edge.pk, "key": "db_index", "value": "3"},
            {"integration": edge.pk, "key": "bucket", "value": "assets"},
            {"integration": edge.pk, "key": "from_address", "value": "noreply@example.com"},
        ]


class HAMirrorAPITest(CRUDTestBase):
    bulk_update_data: ClassVar[Any]
    model: type[Model] = HAMirror
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "mirror", "primary", "url"]

    @classmethod
    def setUpTestData(cls) -> None:
        wp = make_catalog("wordpress")
        primaries = [make_instance(wp, hostname=f"wp-p{i}") for i in range(6)]
        mirrors = [make_instance(wp, hostname=f"wp-m{i}") for i in range(6)]
        HAMirror.objects.bulk_create([HAMirror(mirror=mirrors[i], primary=primaries[i]) for i in range(3)])
        cls.create_data = [
            {"mirror": mirrors[3].pk, "primary": primaries[3].pk},
            {"mirror": mirrors[4].pk, "primary": primaries[4].pk, "cloudflare_lb": True},
            {"mirror": mirrors[5].pk, "primary": primaries[5].pk, "active_node": "mirror", "cloudflare_lb": True},
        ]
        cls.bulk_update_data = {
            "active_node": "mirror",
            "cloudflare_lb": True,
            "seeded": True,
            "mirror_serves_web": True,
        }


class HAMirrorPolicyAPITest(CRUDTestBase):
    model: type[Model] = HAMirrorPolicy
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"enabled": False, "replication_semi_sync": False}

    @classmethod
    def setUpTestData(cls) -> None:
        ctype = ClusterType.objects.create(name="PVE", slug="pve")
        source = Cluster.objects.create(name="omg-proxmox", type=ctype)
        target = Cluster.objects.create(name="backup", type=ctype)
        vlan = VLAN.objects.create(vid=11, name="HA_OMG")
        prefix = Prefix.objects.create(prefix=IPNetwork("198.18.0.0/24"), vlan=vlan)
        wp, db = make_catalog("wordpress"), make_catalog("mariadb")
        common = {
            "source_cluster": source,
            "target_cluster": target,
            "vlan": vlan,
            "prefix": prefix,
            "gateway": "198.18.0.254",
            "mirror_name_prefix": "mirror-",
            "vmid_offset": 10700,
        }
        for i in range(3):
            HAMirrorPolicy.objects.create(name=f"policy-{i}", source_name_prefix=f"prod-{i}-", **common)
        base = {
            "source_cluster": source.pk,
            "target_cluster": target.pk,
            "vlan": vlan.pk,
            "prefix": prefix.pk,
            "gateway": "198.18.0.254",
            "mirror_name_prefix": "mirror-wp-",
            "vmid_offset": 10700,
            "catalogs": [wp.pk, db.pk],
        }
        cls.create_data = [
            {"name": "omg-wordpress", "source_name_prefix": "prod-wp-", **base},
            {"name": "omg-erp", "source_name_prefix": "prod-erp-", "enabled": False, **base},
            {
                "name": "omg-other",
                "source_name_prefix": "prod-x-",
                "interface_name": "net0",
                "replication_name_prefix": "",
                **base,
            },
        ]


class HostRoleAPITest(CRUDTestBase):
    model: type[Model] = HostRole
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "display_name", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"idempotent": False}

    @classmethod
    def setUpTestData(cls) -> None:
        for n in ("wire_fail2ban", "wire_aide", "wire_rkhunter"):
            make_role(n)
        cls.create_data = [
            {"name": "harden_php_ini", "display_name": "Harden PHP ini"},
            {"name": "harden_apache_vhost", "display_name": "Harden Apache vhost"},
            {"name": "wire_unattended_upgrades", "display_name": "Wire unattended-upgrades"},
        ]


class RotationPolicyAPITest(CRUDTestBase):
    model: type[Model] = RotationPolicy
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "enabled", "id", "instance", "name", "secret_kind", "url"]
    bulk_update_data: ClassVar[Any] = {"enabled": False}

    @classmethod
    def setUpTestData(cls) -> None:
        catalog = make_catalog("postgres")
        role = make_role("rotate-postgres-role")
        instances = [make_instance(catalog, hostname=f"postgres-{i}") for i in range(6)]
        consumer = make_instance(make_catalog("forgejo"), hostname="forgejo")
        for i in range(3):
            policy = RotationPolicy.objects.create(
                instance=instances[i],
                name=f"existing-{i}",
                secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
                openbao_path=f"secret/data/postgres/existing-{i}",
                host_role=role,
            )
            policy.consumers.add(consumer)
        cls.create_data = [
            {
                "instance": instances[i].pk,
                "name": f"new-{i}",
                "secret_kind": SecretKindChoices.DB_SERVICE_ACCOUNT,
                "openbao_path": f"secret/data/postgres/new-{i}",
                "host_role": role.pk,
                "consumers": [consumer.pk],
                "cadence_days": 90,
            }
            for i in range(3, 6)
        ]


class HostRoleParamAPITest(CRUDTestBase):
    model: type[Model] = HostRoleParam
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "key", "url", "value_type"]
    bulk_update_data: ClassVar[Any] = {"required": True}

    @classmethod
    def setUpTestData(cls) -> None:
        role = make_role("harden_php_ini")
        HostRoleParam.objects.bulk_create(
            [
                HostRoleParam(role=role, key=f"k{i}", value_type=IntegrationParamValueTypeChoices.STRING)
                for i in range(3)
            ]
        )
        cls.create_data = [
            {"role": role.pk, "key": "disable_functions", "value_type": "string", "default": "exec,system"},
            {"role": role.pk, "key": "max_execution_time", "value_type": "int", "default": "60"},
            {"role": role.pk, "key": "smtp_password", "value_type": "secret_ref", "secret": True},
        ]


class HostRoleAssignmentAPITest(CRUDTestBase):
    model: type[Model] = HostRoleAssignment
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "enabled", "id", "order", "role", "url"]
    bulk_update_data: ClassVar[Any] = {"enabled": False}

    @classmethod
    def setUpTestData(cls) -> None:
        role = make_role("wire_fail2ban")
        for i in range(3):
            make_assignment(role, target=make_vm(f"vm-existing-hr-{i}"), order=i)
        vms = [make_vm(f"vm-new-hr-{i}") for i in range(3)]
        ct = "virtualization.virtualmachine"
        cls.create_data = [
            {"role": role.pk, "target_object_type": ct, "target_object_id": vms[0].pk, "order": 1},
            {"role": role.pk, "target_object_type": ct, "target_object_id": vms[1].pk, "order": 2},
            {"role": role.pk, "target_object_type": ct, "target_object_id": vms[2].pk, "order": 3},
        ]


class HostRoleAssignmentVarAPITest(CRUDTestBase):
    model: type[Model] = HostRoleAssignmentVar
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["display", "id", "param", "url", "value"]
    bulk_update_data: ClassVar[Any] = {"value": "changed"}

    @classmethod
    def setUpTestData(cls) -> None:
        role = make_role("harden_php_ini")
        params = [
            HostRoleParam.objects.create(role=role, key=f"k{i}", value_type=IntegrationParamValueTypeChoices.STRING)
            for i in range(6)
        ]
        assignment = make_assignment(role)
        HostRoleAssignmentVar.objects.bulk_create(
            [HostRoleAssignmentVar(assignment=assignment, param=params[i], value="v") for i in range(3)]
        )
        cls.create_data = [
            {"assignment": assignment.pk, "param": params[3].pk, "value": "a"},
            {"assignment": assignment.pk, "param": params[4].pk, "value": "b"},
            {"assignment": assignment.pk, "param": params[5].pk, "value": "c"},
        ]
