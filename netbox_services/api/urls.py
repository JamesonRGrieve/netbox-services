from __future__ import annotations

# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.routers import NetBoxRouter

from . import views

app_name = "netbox_services"

router: NetBoxRouter = NetBoxRouter()
router.register("service-catalog", views.ServiceCatalogViewSet)
router.register("catalog-credentials", views.CatalogCredentialViewSet)
router.register("catalog-tokens", views.CatalogTokenViewSet)
router.register("catalog-secondary-ports", views.CatalogSecondaryPortViewSet)
router.register("integration-catalog", views.IntegrationCatalogViewSet)
router.register("integration-catalog-params", views.IntegrationCatalogParamViewSet)
router.register("catalog-config-params", views.CatalogConfigParamViewSet)
router.register("catalog-extensions", views.CatalogExtensionViewSet)
router.register("catalog-test-states", views.CatalogTestStateViewSet)
router.register("catalog-test-integrations", views.CatalogTestIntegrationViewSet)
router.register("service-instances", views.ServiceInstanceViewSet)
router.register("instance-openbao-paths", views.InstanceOpenBaoPathViewSet)
router.register("instance-config-values", views.ServiceInstanceConfigValueViewSet)
router.register("instance-extensions", views.ServiceInstanceExtensionViewSet)
router.register("integrations", views.IntegrationViewSet)
router.register("integration-params", views.IntegrationParamViewSet)
router.register("ha-mirrors", views.HAMirrorViewSet)
router.register("ha-mirror-policies", views.HAMirrorPolicyViewSet)
router.register("host-roles", views.HostRoleViewSet)
router.register("rotation-policies", views.RotationPolicyViewSet)
router.register("host-role-params", views.HostRoleParamViewSet)
router.register("host-role-assignments", views.HostRoleAssignmentViewSet)
router.register("secret-references", views.SecretReferenceViewSet)
router.register("host-role-assignment-vars", views.HostRoleAssignmentVarViewSet)
router.register("catalog-mcp-servers", views.CatalogMcpServerViewSet)
router.register("catalog-mcp-server-params", views.CatalogMcpServerParamViewSet)
router.register("mcp-servers", views.McpServerViewSet)
router.register("mcp-server-params", views.McpServerParamViewSet)

urlpatterns = router.urls
