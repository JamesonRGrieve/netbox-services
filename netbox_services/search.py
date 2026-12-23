# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: NetBox's search box finds these records by name first, then by their other text."""

from __future__ import annotations

from netbox.search import SearchIndex

from .models import (
    CatalogConfigParam,
    CatalogExtension,
    CatalogMcpServer,
    CatalogMcpServerParam,
    CatalogToken,
    HAMirrorPolicy,
    HostRole,
    HostRoleParam,
    InstanceOpenBaoPath,
    Integration,
    IntegrationCatalog,
    IntegrationCatalogParam,
    RotationPolicy,
    SecretReference,
    ServiceCatalog,
    ServiceInstance,
    ServiceInstanceExtension,
)


class CatalogConfigParamIndex(SearchIndex):
    model = CatalogConfigParam
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class CatalogExtensionIndex(SearchIndex):
    model = CatalogExtension
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class CatalogMcpServerIndex(SearchIndex):
    model = CatalogMcpServer
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class CatalogMcpServerParamIndex(SearchIndex):
    model = CatalogMcpServerParam
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class CatalogTokenIndex(SearchIndex):
    model = CatalogToken
    fields: tuple[tuple[str, int], ...] = (("name", 100),)
    display_attrs: tuple[str, ...] = ()


class HAMirrorPolicyIndex(SearchIndex):
    model = HAMirrorPolicy
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class HostRoleIndex(SearchIndex):
    model = HostRole
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("display_name", 150), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class HostRoleParamIndex(SearchIndex):
    model = HostRoleParam
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class InstanceOpenBaoPathIndex(SearchIndex):
    model = InstanceOpenBaoPath
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("path", 150))
    display_attrs: tuple[str, ...] = ()


class IntegrationIndex(SearchIndex):
    model = Integration
    fields: tuple[tuple[str, int], ...] = (("type", 300), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class IntegrationCatalogIndex(SearchIndex):
    model = IntegrationCatalog
    fields: tuple[tuple[str, int], ...] = (("type", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class IntegrationCatalogParamIndex(SearchIndex):
    model = IntegrationCatalogParam
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class RotationPolicyIndex(SearchIndex):
    model = RotationPolicy
    fields: tuple[tuple[str, int], ...] = (("name", 100),)
    display_attrs: tuple[str, ...] = ()


class SecretReferenceIndex(SearchIndex):
    model = SecretReference
    fields: tuple[tuple[str, int], ...] = (("key", 100), ("path", 150), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class ServiceCatalogIndex(SearchIndex):
    model = ServiceCatalog
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("display_name", 150), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class ServiceInstanceIndex(SearchIndex):
    model = ServiceInstance
    fields: tuple[tuple[str, int], ...] = (("hostname", 100),)
    display_attrs: tuple[str, ...] = ()


class ServiceInstanceExtensionIndex(SearchIndex):
    model = ServiceInstanceExtension
    fields: tuple[tuple[str, int], ...] = (("name", 100),)
    display_attrs: tuple[str, ...] = ()


indexes: tuple[type[SearchIndex], ...] = (
    CatalogConfigParamIndex,
    CatalogExtensionIndex,
    CatalogMcpServerIndex,
    CatalogMcpServerParamIndex,
    CatalogTokenIndex,
    HAMirrorPolicyIndex,
    HostRoleIndex,
    HostRoleParamIndex,
    InstanceOpenBaoPathIndex,
    IntegrationIndex,
    IntegrationCatalogIndex,
    IntegrationCatalogParamIndex,
    RotationPolicyIndex,
    SecretReferenceIndex,
    ServiceCatalogIndex,
    ServiceInstanceIndex,
    ServiceInstanceExtensionIndex,
)
