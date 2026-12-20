from __future__ import annotations

from typing import TYPE_CHECKING

# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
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
from .serializers import (
    CatalogConfigParamSerializer,
    CatalogCredentialSerializer,
    CatalogExtensionSerializer,
    CatalogMcpServerParamSerializer,
    CatalogMcpServerSerializer,
    CatalogSecondaryPortSerializer,
    CatalogTestIntegrationSerializer,
    CatalogTestStateSerializer,
    CatalogTokenSerializer,
    HAMirrorPolicySerializer,
    HAMirrorSerializer,
    HostRoleAssignmentSerializer,
    HostRoleAssignmentVarSerializer,
    HostRoleParamSerializer,
    HostRoleSerializer,
    InstanceOpenBaoPathSerializer,
    IntegrationCatalogParamSerializer,
    IntegrationCatalogSerializer,
    IntegrationParamSerializer,
    IntegrationSerializer,
    McpServerParamSerializer,
    McpServerSerializer,
    RotationPolicySerializer,
    ServiceCatalogSerializer,
    ServiceInstanceConfigValueSerializer,
    ServiceInstanceExtensionSerializer,
    ServiceInstanceSerializer,
)


class ServiceCatalogViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[ServiceCatalog, ServiceCatalog] = ServiceCatalog.objects.prefetch_related("tags")
    serializer_class = ServiceCatalogSerializer
    filterset_class = filtersets.ServiceCatalogFilterSet


class CatalogCredentialViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogCredential, CatalogCredential] = CatalogCredential.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = CatalogCredentialSerializer
    filterset_class = filtersets.CatalogCredentialFilterSet


class CatalogTokenViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogToken, CatalogToken] = CatalogToken.objects.prefetch_related("catalog", "tags")
    serializer_class = CatalogTokenSerializer
    filterset_class = filtersets.CatalogTokenFilterSet


class CatalogSecondaryPortViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogSecondaryPort, CatalogSecondaryPort] = (
        CatalogSecondaryPort.objects.prefetch_related("catalog", "tags")
    )
    serializer_class = CatalogSecondaryPortSerializer
    filterset_class = filtersets.CatalogSecondaryPortFilterSet


class IntegrationCatalogViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[IntegrationCatalog, IntegrationCatalog] = IntegrationCatalog.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = IntegrationCatalogSerializer
    filterset_class = filtersets.IntegrationCatalogFilterSet


class IntegrationCatalogParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[IntegrationCatalogParam, IntegrationCatalogParam] = (
        IntegrationCatalogParam.objects.prefetch_related("integration_catalog", "tags")
    )
    serializer_class = IntegrationCatalogParamSerializer
    filterset_class = filtersets.IntegrationCatalogParamFilterSet


class CatalogConfigParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogConfigParam, CatalogConfigParam] = CatalogConfigParam.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = CatalogConfigParamSerializer
    filterset_class = filtersets.CatalogConfigParamFilterSet


class CatalogExtensionViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogExtension, CatalogExtension] = CatalogExtension.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = CatalogExtensionSerializer
    filterset_class = filtersets.CatalogExtensionFilterSet


class CatalogTestStateViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogTestState, CatalogTestState] = CatalogTestState.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = CatalogTestStateSerializer
    filterset_class = filtersets.CatalogTestStateFilterSet


class CatalogTestIntegrationViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogTestIntegration, CatalogTestIntegration] = (
        CatalogTestIntegration.objects.prefetch_related("test_state", "tags")
    )
    serializer_class = CatalogTestIntegrationSerializer
    filterset_class = filtersets.CatalogTestIntegrationFilterSet


class ServiceInstanceViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[ServiceInstance, ServiceInstance] = ServiceInstance.objects.prefetch_related(
        "catalog", "parent_object_type", "listeners", "tags"
    )
    serializer_class = ServiceInstanceSerializer
    filterset_class = filtersets.ServiceInstanceFilterSet


class InstanceOpenBaoPathViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[InstanceOpenBaoPath, InstanceOpenBaoPath] = (
        InstanceOpenBaoPath.objects.prefetch_related("instance", "tags")
    )
    serializer_class = InstanceOpenBaoPathSerializer
    filterset_class = filtersets.InstanceOpenBaoPathFilterSet


class ServiceInstanceConfigValueViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[ServiceInstanceConfigValue, ServiceInstanceConfigValue] = (
        ServiceInstanceConfigValue.objects.prefetch_related("instance", "param", "tags")
    )
    serializer_class = ServiceInstanceConfigValueSerializer
    filterset_class = filtersets.ServiceInstanceConfigValueFilterSet


class ServiceInstanceExtensionViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[ServiceInstanceExtension, ServiceInstanceExtension] = (
        ServiceInstanceExtension.objects.prefetch_related("instance", "tags")
    )
    serializer_class = ServiceInstanceExtensionSerializer
    filterset_class = filtersets.ServiceInstanceExtensionFilterSet


class IntegrationViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[Integration, Integration] = Integration.objects.prefetch_related(
        "consumer", "provider", "tags"
    )
    serializer_class = IntegrationSerializer
    filterset_class = filtersets.IntegrationFilterSet


class IntegrationParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[IntegrationParam, IntegrationParam] = IntegrationParam.objects.prefetch_related(
        "integration", "tags"
    )
    serializer_class = IntegrationParamSerializer
    filterset_class = filtersets.IntegrationParamFilterSet


class HAMirrorViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HAMirror, HAMirror] = HAMirror.objects.prefetch_related("mirror", "primary", "tags")
    serializer_class = HAMirrorSerializer
    filterset_class = filtersets.HAMirrorFilterSet


class HAMirrorPolicyViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HAMirrorPolicy, HAMirrorPolicy] = HAMirrorPolicy.objects.prefetch_related(
        "source_cluster", "target_cluster", "target_device", "vlan", "prefix", "catalogs", "tags"
    )
    serializer_class = HAMirrorPolicySerializer
    filterset_class = filtersets.HAMirrorPolicyFilterSet


class HostRoleViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HostRole, HostRole] = HostRole.objects.prefetch_related("tags")
    serializer_class = HostRoleSerializer
    filterset_class = filtersets.HostRoleFilterSet


class RotationPolicyViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[RotationPolicy, RotationPolicy] = RotationPolicy.objects.prefetch_related(
        "instance", "host_role", "consumers", "tags"
    )
    serializer_class = RotationPolicySerializer
    filterset_class = filtersets.RotationPolicyFilterSet


class HostRoleParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HostRoleParam, HostRoleParam] = HostRoleParam.objects.prefetch_related("role", "tags")
    serializer_class = HostRoleParamSerializer
    filterset_class = filtersets.HostRoleParamFilterSet


class HostRoleAssignmentViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HostRoleAssignment, HostRoleAssignment] = HostRoleAssignment.objects.prefetch_related(
        "role", "target_object_type", "tags"
    )
    serializer_class = HostRoleAssignmentSerializer
    filterset_class = filtersets.HostRoleAssignmentFilterSet


class HostRoleAssignmentVarViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[HostRoleAssignmentVar, HostRoleAssignmentVar] = (
        HostRoleAssignmentVar.objects.prefetch_related("assignment", "param", "tags")
    )
    serializer_class = HostRoleAssignmentVarSerializer
    filterset_class = filtersets.HostRoleAssignmentVarFilterSet


class CatalogMcpServerViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogMcpServer, CatalogMcpServer] = CatalogMcpServer.objects.prefetch_related(
        "catalog", "tags"
    )
    serializer_class = CatalogMcpServerSerializer
    filterset_class = filtersets.CatalogMcpServerFilterSet


class CatalogMcpServerParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[CatalogMcpServerParam, CatalogMcpServerParam] = (
        CatalogMcpServerParam.objects.prefetch_related("catalog_mcp", "tags")
    )
    serializer_class = CatalogMcpServerParamSerializer
    filterset_class = filtersets.CatalogMcpServerParamFilterSet


class McpServerViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[McpServer, McpServer] = McpServer.objects.prefetch_related(
        "service_instance", "catalog_mcp", "listeners", "tags"
    )
    serializer_class = McpServerSerializer
    filterset_class = filtersets.McpServerFilterSet


class McpServerParamViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[McpServerParam, McpServerParam] = McpServerParam.objects.prefetch_related(
        "mcp_server", "tags"
    )
    serializer_class = McpServerParamSerializer
    filterset_class = filtersets.McpServerParamFilterSet


from ..models import SecretReference
from .serializers import SecretReferenceSerializer

if TYPE_CHECKING:
    from utilities.querysets import RestrictedQuerySet


class SecretReferenceViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[SecretReference, SecretReference] = SecretReference.objects.prefetch_related(
        "assigned_object_type", "tags"
    )
    serializer_class = SecretReferenceSerializer
    filterset_class = filtersets.SecretReferenceFilterSet
