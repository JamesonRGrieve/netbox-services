from __future__ import annotations

from typing import Any

# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.views import generic

from . import filtersets, forms, models, tables
from .detail import GenericDetailView


class ServiceCatalogView(GenericDetailView):
    queryset: Any = models.ServiceCatalog.objects.all()


class ServiceCatalogListView(generic.ObjectListView):
    queryset: Any = models.ServiceCatalog.objects.all()
    table = tables.ServiceCatalogTable
    filterset = filtersets.ServiceCatalogFilterSet
    filterset_form = forms.ServiceCatalogFilterForm


class ServiceCatalogEditView(generic.ObjectEditView):
    queryset: Any = models.ServiceCatalog.objects.all()
    form = forms.ServiceCatalogForm


class ServiceCatalogDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.ServiceCatalog.objects.all()


class ServiceCatalogBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.ServiceCatalog.objects.all()
    table = tables.ServiceCatalogTable


class CatalogCredentialView(GenericDetailView):
    queryset: Any = models.CatalogCredential.objects.all()


class CatalogCredentialListView(generic.ObjectListView):
    queryset: Any = models.CatalogCredential.objects.all()
    table = tables.CatalogCredentialTable
    filterset = filtersets.CatalogCredentialFilterSet
    filterset_form = forms.CatalogCredentialFilterForm


class CatalogCredentialEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogCredential.objects.all()
    form = forms.CatalogCredentialForm


class CatalogCredentialDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogCredential.objects.all()


class CatalogCredentialBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogCredential.objects.all()
    table = tables.CatalogCredentialTable


class CatalogTokenView(GenericDetailView):
    queryset: Any = models.CatalogToken.objects.all()


class CatalogTokenListView(generic.ObjectListView):
    queryset: Any = models.CatalogToken.objects.all()
    table = tables.CatalogTokenTable
    filterset = filtersets.CatalogTokenFilterSet
    filterset_form = forms.CatalogTokenFilterForm


class CatalogTokenEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogToken.objects.all()
    form = forms.CatalogTokenForm


class CatalogTokenDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogToken.objects.all()


class CatalogTokenBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogToken.objects.all()
    table = tables.CatalogTokenTable


class CatalogSecondaryPortView(GenericDetailView):
    queryset: Any = models.CatalogSecondaryPort.objects.all()


class CatalogSecondaryPortListView(generic.ObjectListView):
    queryset: Any = models.CatalogSecondaryPort.objects.all()
    table = tables.CatalogSecondaryPortTable
    filterset = filtersets.CatalogSecondaryPortFilterSet
    filterset_form = forms.CatalogSecondaryPortFilterForm


class CatalogSecondaryPortEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogSecondaryPort.objects.all()
    form = forms.CatalogSecondaryPortForm


class CatalogSecondaryPortDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogSecondaryPort.objects.all()


class CatalogSecondaryPortBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogSecondaryPort.objects.all()
    table = tables.CatalogSecondaryPortTable


class IntegrationCatalogView(GenericDetailView):
    queryset: Any = models.IntegrationCatalog.objects.all()


class IntegrationCatalogListView(generic.ObjectListView):
    queryset: Any = models.IntegrationCatalog.objects.all()
    table = tables.IntegrationCatalogTable
    filterset = filtersets.IntegrationCatalogFilterSet
    filterset_form = forms.IntegrationCatalogFilterForm


class IntegrationCatalogEditView(generic.ObjectEditView):
    queryset: Any = models.IntegrationCatalog.objects.all()
    form = forms.IntegrationCatalogForm


class IntegrationCatalogDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.IntegrationCatalog.objects.all()


class IntegrationCatalogBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.IntegrationCatalog.objects.all()
    table = tables.IntegrationCatalogTable


class IntegrationCatalogParamView(GenericDetailView):
    queryset: Any = models.IntegrationCatalogParam.objects.all()


class IntegrationCatalogParamListView(generic.ObjectListView):
    queryset: Any = models.IntegrationCatalogParam.objects.all()
    table = tables.IntegrationCatalogParamTable
    filterset = filtersets.IntegrationCatalogParamFilterSet
    filterset_form = forms.IntegrationCatalogParamFilterForm


class IntegrationCatalogParamEditView(generic.ObjectEditView):
    queryset: Any = models.IntegrationCatalogParam.objects.all()
    form = forms.IntegrationCatalogParamForm


class IntegrationCatalogParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.IntegrationCatalogParam.objects.all()


class IntegrationCatalogParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.IntegrationCatalogParam.objects.all()
    table = tables.IntegrationCatalogParamTable


class CatalogConfigParamView(GenericDetailView):
    queryset: Any = models.CatalogConfigParam.objects.all()


class CatalogConfigParamListView(generic.ObjectListView):
    queryset: Any = models.CatalogConfigParam.objects.all()
    table = tables.CatalogConfigParamTable
    filterset = filtersets.CatalogConfigParamFilterSet
    filterset_form = forms.CatalogConfigParamFilterForm


class CatalogConfigParamEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogConfigParam.objects.all()
    form = forms.CatalogConfigParamForm


class CatalogConfigParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogConfigParam.objects.all()


class CatalogConfigParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogConfigParam.objects.all()
    table = tables.CatalogConfigParamTable


class CatalogExtensionView(GenericDetailView):
    queryset: Any = models.CatalogExtension.objects.all()


class CatalogExtensionListView(generic.ObjectListView):
    queryset: Any = models.CatalogExtension.objects.all()
    table = tables.CatalogExtensionTable
    filterset = filtersets.CatalogExtensionFilterSet
    filterset_form = forms.CatalogExtensionFilterForm


class CatalogExtensionEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogExtension.objects.all()
    form = forms.CatalogExtensionForm


class CatalogExtensionDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogExtension.objects.all()


class CatalogExtensionBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogExtension.objects.all()
    table = tables.CatalogExtensionTable


class CatalogTestStateView(GenericDetailView):
    queryset: Any = models.CatalogTestState.objects.all()


class CatalogTestStateListView(generic.ObjectListView):
    queryset: Any = models.CatalogTestState.objects.all()
    table = tables.CatalogTestStateTable
    filterset = filtersets.CatalogTestStateFilterSet
    filterset_form = forms.CatalogTestStateFilterForm


class CatalogTestStateEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogTestState.objects.all()
    form = forms.CatalogTestStateForm


class CatalogTestStateDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogTestState.objects.all()


class CatalogTestStateBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogTestState.objects.all()
    table = tables.CatalogTestStateTable


class CatalogTestIntegrationView(GenericDetailView):
    queryset: Any = models.CatalogTestIntegration.objects.all()


class CatalogTestIntegrationListView(generic.ObjectListView):
    queryset: Any = models.CatalogTestIntegration.objects.all()
    table = tables.CatalogTestIntegrationTable
    filterset = filtersets.CatalogTestIntegrationFilterSet
    filterset_form = forms.CatalogTestIntegrationFilterForm


class CatalogTestIntegrationEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogTestIntegration.objects.all()
    form = forms.CatalogTestIntegrationForm


class CatalogTestIntegrationDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogTestIntegration.objects.all()


class CatalogTestIntegrationBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogTestIntegration.objects.all()
    table = tables.CatalogTestIntegrationTable


class ServiceInstanceView(GenericDetailView):
    queryset: Any = models.ServiceInstance.objects.all()


class ServiceInstanceListView(generic.ObjectListView):
    queryset: Any = models.ServiceInstance.objects.all()
    table = tables.ServiceInstanceTable
    filterset = filtersets.ServiceInstanceFilterSet
    filterset_form = forms.ServiceInstanceFilterForm


class ServiceInstanceEditView(generic.ObjectEditView):
    queryset: Any = models.ServiceInstance.objects.all()
    form = forms.ServiceInstanceForm


class ServiceInstanceDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.ServiceInstance.objects.all()


class ServiceInstanceBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.ServiceInstance.objects.all()
    table = tables.ServiceInstanceTable


class InstanceOpenBaoPathView(GenericDetailView):
    queryset: Any = models.InstanceOpenBaoPath.objects.all()


class InstanceOpenBaoPathListView(generic.ObjectListView):
    queryset: Any = models.InstanceOpenBaoPath.objects.all()
    table = tables.InstanceOpenBaoPathTable
    filterset = filtersets.InstanceOpenBaoPathFilterSet
    filterset_form = forms.InstanceOpenBaoPathFilterForm


class InstanceOpenBaoPathEditView(generic.ObjectEditView):
    queryset: Any = models.InstanceOpenBaoPath.objects.all()
    form = forms.InstanceOpenBaoPathForm


class InstanceOpenBaoPathDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.InstanceOpenBaoPath.objects.all()


class InstanceOpenBaoPathBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.InstanceOpenBaoPath.objects.all()
    table = tables.InstanceOpenBaoPathTable


class ServiceInstanceConfigValueView(GenericDetailView):
    queryset: Any = models.ServiceInstanceConfigValue.objects.all()


class ServiceInstanceConfigValueListView(generic.ObjectListView):
    queryset: Any = models.ServiceInstanceConfigValue.objects.all()
    table = tables.ServiceInstanceConfigValueTable
    filterset = filtersets.ServiceInstanceConfigValueFilterSet
    filterset_form = forms.ServiceInstanceConfigValueFilterForm


class ServiceInstanceConfigValueEditView(generic.ObjectEditView):
    queryset: Any = models.ServiceInstanceConfigValue.objects.all()
    form = forms.ServiceInstanceConfigValueForm


class ServiceInstanceConfigValueDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.ServiceInstanceConfigValue.objects.all()


class ServiceInstanceConfigValueBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.ServiceInstanceConfigValue.objects.all()
    table = tables.ServiceInstanceConfigValueTable


class ServiceInstanceExtensionView(GenericDetailView):
    queryset: Any = models.ServiceInstanceExtension.objects.all()


class ServiceInstanceExtensionListView(generic.ObjectListView):
    queryset: Any = models.ServiceInstanceExtension.objects.all()
    table = tables.ServiceInstanceExtensionTable
    filterset = filtersets.ServiceInstanceExtensionFilterSet
    filterset_form = forms.ServiceInstanceExtensionFilterForm


class ServiceInstanceExtensionEditView(generic.ObjectEditView):
    queryset: Any = models.ServiceInstanceExtension.objects.all()
    form = forms.ServiceInstanceExtensionForm


class ServiceInstanceExtensionDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.ServiceInstanceExtension.objects.all()


class ServiceInstanceExtensionBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.ServiceInstanceExtension.objects.all()
    table = tables.ServiceInstanceExtensionTable


class IntegrationView(GenericDetailView):
    queryset: Any = models.Integration.objects.all()


class IntegrationListView(generic.ObjectListView):
    queryset: Any = models.Integration.objects.all()
    table = tables.IntegrationTable
    filterset = filtersets.IntegrationFilterSet
    filterset_form = forms.IntegrationFilterForm


class IntegrationEditView(generic.ObjectEditView):
    queryset: Any = models.Integration.objects.all()
    form = forms.IntegrationForm


class IntegrationDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.Integration.objects.all()


class IntegrationBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.Integration.objects.all()
    table = tables.IntegrationTable


class IntegrationParamView(GenericDetailView):
    queryset: Any = models.IntegrationParam.objects.all()


class IntegrationParamListView(generic.ObjectListView):
    queryset: Any = models.IntegrationParam.objects.all()
    table = tables.IntegrationParamTable
    filterset = filtersets.IntegrationParamFilterSet
    filterset_form = forms.IntegrationParamFilterForm


class IntegrationParamEditView(generic.ObjectEditView):
    queryset: Any = models.IntegrationParam.objects.all()
    form = forms.IntegrationParamForm


class IntegrationParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.IntegrationParam.objects.all()


class IntegrationParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.IntegrationParam.objects.all()
    table = tables.IntegrationParamTable


class HAMirrorView(GenericDetailView):
    queryset: Any = models.HAMirror.objects.all()


class HAMirrorListView(generic.ObjectListView):
    queryset: Any = models.HAMirror.objects.all()
    table = tables.HAMirrorTable
    filterset = filtersets.HAMirrorFilterSet
    filterset_form = forms.HAMirrorFilterForm


class HAMirrorEditView(generic.ObjectEditView):
    queryset: Any = models.HAMirror.objects.all()
    form = forms.HAMirrorForm


class HAMirrorDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HAMirror.objects.all()


class HAMirrorBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HAMirror.objects.all()
    table = tables.HAMirrorTable


class HAMirrorPolicyView(GenericDetailView):
    queryset: Any = models.HAMirrorPolicy.objects.all()


class HAMirrorPolicyListView(generic.ObjectListView):
    queryset: Any = models.HAMirrorPolicy.objects.all()
    table = tables.HAMirrorPolicyTable
    filterset = filtersets.HAMirrorPolicyFilterSet
    filterset_form = forms.HAMirrorPolicyFilterForm


class HAMirrorPolicyEditView(generic.ObjectEditView):
    queryset: Any = models.HAMirrorPolicy.objects.all()
    form = forms.HAMirrorPolicyForm


class HAMirrorPolicyDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HAMirrorPolicy.objects.all()


class HAMirrorPolicyBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HAMirrorPolicy.objects.all()
    table = tables.HAMirrorPolicyTable


class HostRoleView(GenericDetailView):
    queryset: Any = models.HostRole.objects.all()


class HostRoleListView(generic.ObjectListView):
    queryset: Any = models.HostRole.objects.all()
    table = tables.HostRoleTable
    filterset = filtersets.HostRoleFilterSet
    filterset_form = forms.HostRoleFilterForm


class HostRoleEditView(generic.ObjectEditView):
    queryset: Any = models.HostRole.objects.all()
    form = forms.HostRoleForm


class HostRoleDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HostRole.objects.all()


class HostRoleBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HostRole.objects.all()
    table = tables.HostRoleTable


class RotationPolicyView(GenericDetailView):
    queryset: Any = models.RotationPolicy.objects.all()


class RotationPolicyListView(generic.ObjectListView):
    queryset: Any = models.RotationPolicy.objects.all()
    table = tables.RotationPolicyTable
    filterset = filtersets.RotationPolicyFilterSet
    filterset_form = forms.RotationPolicyFilterForm


class RotationPolicyEditView(generic.ObjectEditView):
    queryset: Any = models.RotationPolicy.objects.all()
    form = forms.RotationPolicyForm


class RotationPolicyDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.RotationPolicy.objects.all()


class RotationPolicyBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.RotationPolicy.objects.all()
    table = tables.RotationPolicyTable


class HostRoleParamView(GenericDetailView):
    queryset: Any = models.HostRoleParam.objects.all()


class HostRoleParamListView(generic.ObjectListView):
    queryset: Any = models.HostRoleParam.objects.all()
    table = tables.HostRoleParamTable
    filterset = filtersets.HostRoleParamFilterSet
    filterset_form = forms.HostRoleParamFilterForm


class HostRoleParamEditView(generic.ObjectEditView):
    queryset: Any = models.HostRoleParam.objects.all()
    form = forms.HostRoleParamForm


class HostRoleParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HostRoleParam.objects.all()


class HostRoleParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HostRoleParam.objects.all()
    table = tables.HostRoleParamTable


class HostRoleAssignmentView(GenericDetailView):
    queryset: Any = models.HostRoleAssignment.objects.all()


class HostRoleAssignmentListView(generic.ObjectListView):
    queryset: Any = models.HostRoleAssignment.objects.all()
    table = tables.HostRoleAssignmentTable
    filterset = filtersets.HostRoleAssignmentFilterSet
    filterset_form = forms.HostRoleAssignmentFilterForm


class HostRoleAssignmentEditView(generic.ObjectEditView):
    queryset: Any = models.HostRoleAssignment.objects.all()
    form = forms.HostRoleAssignmentForm


class HostRoleAssignmentDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HostRoleAssignment.objects.all()


class HostRoleAssignmentBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HostRoleAssignment.objects.all()
    table = tables.HostRoleAssignmentTable


class HostRoleAssignmentVarView(GenericDetailView):
    queryset: Any = models.HostRoleAssignmentVar.objects.all()


class HostRoleAssignmentVarListView(generic.ObjectListView):
    queryset: Any = models.HostRoleAssignmentVar.objects.all()
    table = tables.HostRoleAssignmentVarTable
    filterset = filtersets.HostRoleAssignmentVarFilterSet
    filterset_form = forms.HostRoleAssignmentVarFilterForm


class HostRoleAssignmentVarEditView(generic.ObjectEditView):
    queryset: Any = models.HostRoleAssignmentVar.objects.all()
    form = forms.HostRoleAssignmentVarForm


class HostRoleAssignmentVarDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.HostRoleAssignmentVar.objects.all()


class HostRoleAssignmentVarBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.HostRoleAssignmentVar.objects.all()
    table = tables.HostRoleAssignmentVarTable


class CatalogMcpServerView(GenericDetailView):
    queryset: Any = models.CatalogMcpServer.objects.all()


class CatalogMcpServerListView(generic.ObjectListView):
    queryset: Any = models.CatalogMcpServer.objects.all()
    table = tables.CatalogMcpServerTable
    filterset = filtersets.CatalogMcpServerFilterSet
    filterset_form = forms.CatalogMcpServerFilterForm


class CatalogMcpServerEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogMcpServer.objects.all()
    form = forms.CatalogMcpServerForm


class CatalogMcpServerDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogMcpServer.objects.all()


class CatalogMcpServerBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogMcpServer.objects.all()
    table = tables.CatalogMcpServerTable


class CatalogMcpServerParamView(GenericDetailView):
    queryset: Any = models.CatalogMcpServerParam.objects.all()


class CatalogMcpServerParamListView(generic.ObjectListView):
    queryset: Any = models.CatalogMcpServerParam.objects.all()
    table = tables.CatalogMcpServerParamTable
    filterset = filtersets.CatalogMcpServerParamFilterSet
    filterset_form = forms.CatalogMcpServerParamFilterForm


class CatalogMcpServerParamEditView(generic.ObjectEditView):
    queryset: Any = models.CatalogMcpServerParam.objects.all()
    form = forms.CatalogMcpServerParamForm


class CatalogMcpServerParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.CatalogMcpServerParam.objects.all()


class CatalogMcpServerParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.CatalogMcpServerParam.objects.all()
    table = tables.CatalogMcpServerParamTable


class McpServerView(GenericDetailView):
    queryset: Any = models.McpServer.objects.all()


class McpServerListView(generic.ObjectListView):
    queryset: Any = models.McpServer.objects.all()
    table = tables.McpServerTable
    filterset = filtersets.McpServerFilterSet
    filterset_form = forms.McpServerFilterForm


class McpServerEditView(generic.ObjectEditView):
    queryset: Any = models.McpServer.objects.all()
    form = forms.McpServerForm


class McpServerDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.McpServer.objects.all()


class McpServerBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.McpServer.objects.all()
    table = tables.McpServerTable


class McpServerParamView(GenericDetailView):
    queryset: Any = models.McpServerParam.objects.all()


class McpServerParamListView(generic.ObjectListView):
    queryset: Any = models.McpServerParam.objects.all()
    table = tables.McpServerParamTable
    filterset = filtersets.McpServerParamFilterSet
    filterset_form = forms.McpServerParamFilterForm


class McpServerParamEditView(generic.ObjectEditView):
    queryset: Any = models.McpServerParam.objects.all()
    form = forms.McpServerParamForm


class McpServerParamDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.McpServerParam.objects.all()


class McpServerParamBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.McpServerParam.objects.all()
    table = tables.McpServerParamTable


class SecretReferenceView(GenericDetailView):
    queryset: Any = models.SecretReference.objects.all()


class SecretReferenceListView(generic.ObjectListView):
    queryset: Any = models.SecretReference.objects.all()
    table = tables.SecretReferenceTable
    filterset = filtersets.SecretReferenceFilterSet
    filterset_form = forms.SecretReferenceFilterForm


class SecretReferenceEditView(generic.ObjectEditView):
    queryset: Any = models.SecretReference.objects.all()
    form = forms.SecretReferenceForm


class SecretReferenceDeleteView(generic.ObjectDeleteView):
    queryset: Any = models.SecretReference.objects.all()


class SecretReferenceBulkDeleteView(generic.BulkDeleteView):
    queryset: Any = models.SecretReference.objects.all()
    table = tables.SecretReferenceTable
