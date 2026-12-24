# SPDX-License-Identifier: AGPL-3.0-or-later
"""G4 (operator 2026-12-24, qq #761 "Via tenancy"): an object permission constrained on a service instance's
tenant shows a client only their own instances, and the records hung off an instance follow through
``instance__tenant``."""

from __future__ import annotations

from core.models import ObjectType
from django.contrib.auth import get_user_model
from django.test import TestCase
from tenancy.models import Tenant
from users.models import ObjectPermission

from ..choices import IntegrationParamValueTypeChoices
from ..models import CatalogConfigParam, ServiceInstance, ServiceInstanceConfigValue
from .utils import make_catalog, make_instance


def grant(user: object, model: type, constraints: dict[str, str]) -> None:
    perm = ObjectPermission.objects.create(name=f"client {model.__name__}", actions=["view"], constraints=constraints)
    perm.object_types.add(ObjectType.objects.get_for_model(model))
    perm.users.add(user)


class ClientScopeTest(TestCase):
    def test_a_client_sees_only_their_own(self) -> None:
        cat = make_catalog("wordpress")
        param = CatalogConfigParam.objects.create(
            catalog=cat, key="theme", value_type=IntegrationParamValueTypeChoices.STRING
        )
        ours = Tenant.objects.create(name="Client A", slug="client-a")
        theirs = Tenant.objects.create(name="Client B", slug="client-b")
        mine = make_instance(cat, hostname="a-site", tenant=ours)
        other = make_instance(cat, hostname="b-site", tenant=theirs)
        unowned = make_instance(cat, hostname="ours")
        for inst in (mine, other, unowned):
            ServiceInstanceConfigValue.objects.create(instance=inst, param=param, value=inst.hostname)
        user = get_user_model().objects.create_user(username="client-a")
        grant(user, ServiceInstance, {"tenant__slug": "client-a"})
        grant(user, ServiceInstanceConfigValue, {"instance__tenant__slug": "client-a"})
        self.assertEqual(list(ServiceInstance.objects.restrict(user, "view")), [mine])
        self.assertEqual(
            [v.value for v in ServiceInstanceConfigValue.objects.restrict(user, "view")], ["a-site"]
        )
