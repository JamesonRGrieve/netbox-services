# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model helpers that need little or no data: detail URLs, status colours, ``__str__``, the early returns of the
validators for rows that are not filled in yet, and the validator branches the CRUD tests do not reach."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import resolve
from django.utils import timezone
from tenancy.models import Tenant
from utilities.choices import ChoiceSet

from ..api.serializers import HostRoleAssignmentSerializer, SecretReferenceSerializer
from ..choices import (
    ExtensionKindChoices,
    HAStrategyChoices,
    IntegrationParamValueTypeChoices,
    McpCapabilityChoices,
    McpSourceTypeChoices,
    McpTransportChoices,
    MirrorModeChoices,
    ProviderScopeChoices,
    ServiceInstanceStatusChoices,
)
from ..models import (
    CatalogConfigParam,
    CatalogCredential,
    CatalogMcpServer,
    CatalogMcpServerParam,
    CatalogSecondaryPort,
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
    McpServer,
    McpServerParam,
    RotationPolicy,
    SecretReference,
    ServiceCatalog,
    ServiceInstance,
    ServiceInstanceConfigValue,
    ServiceInstanceExtension,
    validate_host_role_assignment_var,
    validate_integration_cardinality,
    validate_integration_param,
    validate_integration_params,
    validate_mcp_server,
    validate_mcp_server_param,
    validate_service_instance_config_value,
)
from .utils import make_catalog, make_catalog_mcp, make_instance, make_mcp_server


def _first_value(choices: type[ChoiceSet]) -> str:
    """The first value of a choice set, for a colour lookup."""
    return str(choices.CHOICES[0][0])


class DetailUrlTest(SimpleTestCase):
    def test_each_model_links_to_its_own_detail_view(self) -> None:
        for model in (
            CatalogCredential,
            CatalogSecondaryPort,
            CatalogTestIntegration,
            CatalogTestState,
            CatalogToken,
            CatalogMcpServerParam,
            HAMirror,
            HostRoleParam,
            InstanceOpenBaoPath,
            IntegrationCatalog,
            McpServerParam,
            SecretReference,
        ):
            with self.subTest(model=model.__name__):
                match = resolve(model(pk=5).get_absolute_url())
                self.assertEqual(match.view_name, f"plugins:netbox_services:{model._meta.model_name}")
                self.assertEqual(match.kwargs, {"pk": 5})


class ColourTest(SimpleTestCase):
    def test_each_colour_is_the_one_of_its_choice_set(self) -> None:
        mirror = _first_value(MirrorModeChoices)
        cases: tuple[tuple[Any, str, type[ChoiceSet], str], ...] = (
            (
                ServiceCatalog(ha_strategy=HAStrategyChoices.MARIADB_MASTER_MASTER),
                "get_ha_strategy_color",
                HAStrategyChoices,
                "mariadb_master_master",
            ),
            (
                IntegrationCatalog(provider_scope=ProviderScopeChoices.DEDICATED),
                "get_provider_scope_color",
                ProviderScopeChoices,
                "dedicated",
            ),
            (
                IntegrationCatalogParam(value_type="int"),
                "get_value_type_color",
                IntegrationParamValueTypeChoices,
                "int",
            ),
            (CatalogConfigParam(value_type="int"), "get_value_type_color", IntegrationParamValueTypeChoices, "int"),
            (CatalogConfigParam(mirror_mode=mirror), "get_mirror_mode_color", MirrorModeChoices, mirror),
            (
                ServiceInstance(status=ServiceInstanceStatusChoices.FAILED),
                "get_status_color",
                ServiceInstanceStatusChoices,
                "failed",
            ),
            (
                McpServer(status=ServiceInstanceStatusChoices.FAILED),
                "get_status_color",
                ServiceInstanceStatusChoices,
                "failed",
            ),
            (
                ServiceInstanceExtension(kind=_first_value(ExtensionKindChoices)),
                "get_kind_color",
                ExtensionKindChoices,
                _first_value(ExtensionKindChoices),
            ),
            (HostRoleParam(value_type="int"), "get_value_type_color", IntegrationParamValueTypeChoices, "int"),
            (CatalogMcpServerParam(value_type="int"), "get_value_type_color", IntegrationParamValueTypeChoices, "int"),
            (
                CatalogMcpServer(transport=_first_value(McpTransportChoices)),
                "get_transport_color",
                McpTransportChoices,
                _first_value(McpTransportChoices),
            ),
            (
                CatalogMcpServer(capability=_first_value(McpCapabilityChoices)),
                "get_capability_color",
                McpCapabilityChoices,
                _first_value(McpCapabilityChoices),
            ),
            (
                CatalogMcpServer(source_type=_first_value(McpSourceTypeChoices)),
                "get_source_type_color",
                McpSourceTypeChoices,
                _first_value(McpSourceTypeChoices),
            ),
        )
        for obj, method, choices, value in cases:
            with self.subTest(model=type(obj).__name__, method=method):
                colour = getattr(obj, method)()
                self.assertIsNotNone(colour)
                self.assertEqual(colour, dict(choices.colors)[value])


class IncompleteRowTest(SimpleTestCase):
    """A row that is not filled in yet validates clean: its checks wait for the links they need."""

    def test_service_instance_without_a_catalog_is_not_checked(self) -> None:
        ServiceInstance().clean()

    def test_validators_return_without_their_links(self) -> None:
        self.assertIsNone(validate_integration_cardinality(Integration()))
        self.assertIsNone(validate_integration_params(Integration()))
        self.assertIsNone(validate_integration_param(IntegrationParam()))
        self.assertIsNone(validate_service_instance_config_value(ServiceInstanceConfigValue()))
        self.assertIsNone(validate_host_role_assignment_var(HostRoleAssignmentVar()))
        self.assertIsNone(validate_mcp_server(McpServer()))
        self.assertIsNone(validate_mcp_server_param(McpServerParam()))


class SerializerTargetTest(SimpleTestCase):
    def test_a_row_without_a_target_serialises_it_as_none(self) -> None:
        self.assertIsNone(HostRoleAssignmentSerializer().get_target(HostRoleAssignment()))
        self.assertIsNone(SecretReferenceSerializer().get_assigned_object(SecretReference()))


class RotationPolicyDatesTest(SimpleTestCase):
    def test_next_due_must_be_later_than_last_rotated(self) -> None:
        now = timezone.now()
        policy = RotationPolicy(
            openbao_path="svc/example/key", cadence_days=30, last_rotated_at=now, next_due_at=now - timedelta(days=1)
        )
        with self.assertRaisesMessage(ValidationError, "next_due_at must be later than last_rotated_at."):
            policy.clean()
        policy.next_due_at = now + timedelta(days=30)
        policy.clean()


class IntegrationEdgeResaveTest(TestCase):
    edge: Integration
    provider: ServiceInstance
    consumer: ServiceInstance
    forgejo: ServiceCatalog
    openbao: ServiceCatalog

    @classmethod
    def setUpTestData(cls) -> None:
        cls.openbao = make_catalog("openbao", default_port=8200)
        cls.forgejo = make_catalog("forgejo")
        IntegrationCatalog.objects.create(
            catalog=cls.forgejo,
            type="openbao",
            requires_service="openbao",
            provider_scope=ProviderScopeChoices.DEDICATED,
            consumer_max=2,
        )
        cls.consumer = make_instance(cls.forgejo, hostname="forgejo-1")
        cls.provider = make_instance(cls.openbao, hostname="openbao")
        cls.edge = Integration.objects.create(consumer=cls.consumer, provider=cls.provider, type="openbao")

    def test_a_saved_edge_does_not_count_against_itself(self) -> None:
        validate_integration_cardinality(self.edge)

    def test_a_param_of_an_edge_whose_type_left_the_catalog_is_rejected(self) -> None:
        IntegrationCatalog.objects.filter(catalog=self.forgejo).delete()
        param = IntegrationParam(integration=self.edge, key="region", value="a")
        with self.assertRaisesMessage(ValidationError, "has no catalog entry; cannot validate param 'region'"):
            validate_integration_param(param)


class McpParamStrTest(TestCase):
    def test_a_param_is_named_after_its_companion_and_key(self) -> None:
        catalog = make_catalog("netbox", default_port=8080)
        companion = make_catalog_mcp(catalog)
        self.assertEqual(str(CatalogMcpServerParam(catalog_mcp=companion, key="token_env")), f"{companion}: token_env")
        server = make_mcp_server(make_instance(catalog, hostname="netbox-1"), companion)
        self.assertEqual(str(McpServerParam(mcp_server=server, key="token_env")), f"{server}: token_env")


class SecretReferenceTargetTest(TestCase):
    def test_a_reference_to_an_object_that_does_not_exist_is_rejected(self) -> None:
        tenant = Tenant.objects.create(name="Example Tenant", slug="example-tenant")
        ref = SecretReference(assigned_object=tenant, key="api", path="tenant/example/api")
        ref.assigned_object_id = 999999
        with self.assertRaises(ValidationError) as caught:
            ref.clean()
        self.assertEqual(caught.exception.message_dict, {"assigned_object_id": ["No such object."]})
