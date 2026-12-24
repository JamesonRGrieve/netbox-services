# SPDX-License-Identifier: AGPL-3.0-or-later
"""The "Waiting for me" tile (G5): counts through each model's own list filter, limited to what the person may see."""

from __future__ import annotations

from datetime import timedelta

from core.models import ObjectType
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.utils import timezone
from extras.dashboard.utils import get_widget_class
from users.models import ObjectPermission

from ..choices import SecretKindChoices
from ..dashboard import WAITING_WIDGET, WaitingWidget, waiting_items
from ..models import RotationPolicy
from .utils import make_catalog, make_instance, make_role


class WaitingWidgetTest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        catalog, role = make_catalog("postgres"), make_role("rotate")
        for i, due in enumerate((timezone.now() - timedelta(days=1), timezone.now() + timedelta(days=1))):
            RotationPolicy.objects.create(
                instance=make_instance(catalog, hostname=f"pg-{i}"),
                name=f"role-{i}",
                secret_kind=SecretKindChoices.DB_SERVICE_ACCOUNT,
                openbao_path=f"secret/data/postgres/role-{i}",
                host_role=role,
                cadence_days=30,
                next_due_at=due,
            )

    def render(self, user: object) -> str:
        request = RequestFactory().get("/")
        request.user = user  # pyright: ignore[reportAttributeAccessIssue]
        return WaitingWidget().render(request)

    def test_registered_and_listed(self) -> None:
        self.assertIs(get_widget_class(WAITING_WIDGET), WaitingWidget)
        self.assertIn("netbox_services.rotationpolicy", [model for _, model, _ in waiting_items()])

    def test_counts_what_the_person_may_see(self) -> None:
        user = get_user_model().objects.create_user(username="planner")
        self.assertIn("Nothing here falls due for you.", self.render(user))
        perm = ObjectPermission.objects.create(name="rotations", actions=["view"])
        perm.object_types.add(ObjectType.objects.get_for_model(RotationPolicy))
        perm.users.add(user)
        user = get_user_model().objects.get(pk=user.pk)  # a fresh object: permissions are cached per user object
        html = self.render(user)
        self.assertIn("Secret rotations overdue", html)
        self.assertIn('<span class="badge text-bg-warning">1</span>', html)
        self.assertIn("/plugins/services/rotation-policies/?overdue=true", html)
