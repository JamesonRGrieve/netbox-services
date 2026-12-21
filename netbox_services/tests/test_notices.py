# SPDX-License-Identifier: AGPL-3.0-or-later
"""Expiry notices against a real database (no mocks): the notice group, once per stage, and overdue rotations."""

from __future__ import annotations

from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from extras.models import Notification, NotificationGroup
from netbox.events import get_event_type
from users.models import Group, User

from ..choices import SecretKindChoices
from ..jobs import ROTATION_OVERDUE, RotationNoticeJob, notify_overdue_rotations
from ..models import RotationPolicy
from ..notices import DEFAULT_GROUP, notice_group_name, notify_once
from .utils import make_catalog, make_instance


class NoticeTest(TestCase):
    policy: RotationPolicy
    alice: User
    bob: User

    @classmethod
    def setUpTestData(cls) -> None:
        cls.alice = User.objects.create_user(username="alice")
        cls.bob = User.objects.create_user(username="bob")
        team = Group.objects.create(name="on-call")
        cls.bob.groups.add(team)
        group = NotificationGroup.objects.create(name=DEFAULT_GROUP)
        group.users.add(cls.alice)
        group.groups.add(team)
        cls.policy = RotationPolicy.objects.create(
            instance=make_instance(make_catalog("postgres"), hostname="db"),
            name="db-admin",
            secret_kind=SecretKindChoices.ADMIN_PASSWORD,
            openbao_path="secret/data/postgres/admin",
        )

    def held(self, user: User) -> list[str]:
        return list(Notification.objects.filter(user=user).values_list("event_type", flat=True))

    def test_group_name_defaults_to_operations(self) -> None:
        self.assertEqual(notice_group_name(), "Operations")

    @override_settings(PLUGINS_CONFIG={"netbox_services": {"notice_group": "Night shift"}})
    def test_no_group_means_no_notice(self) -> None:
        self.assertEqual(notice_group_name(), "Night shift")
        self.assertEqual(notify_once(self.policy, ROTATION_OVERDUE, timezone.now()), 0)
        self.assertFalse(Notification.objects.exists())

    def test_members_by_user_and_by_group_are_told_once_per_stage(self) -> None:
        since = timezone.now() - timedelta(days=1)
        self.assertEqual(notify_once(self.policy, ROTATION_OVERDUE, since), 2)
        self.assertEqual(self.held(self.alice), [ROTATION_OVERDUE])
        self.assertEqual(self.held(self.bob), [ROTATION_OVERDUE])
        self.assertEqual(notify_once(self.policy, ROTATION_OVERDUE, since), 0)
        notice = Notification.objects.get(user=self.alice)
        self.assertEqual(notice.object_repr, str(self.policy))

    def test_a_new_stage_replaces_the_old_notice_unread(self) -> None:
        notify_once(self.policy, "netbox_services.earlier_stage", timezone.now() - timedelta(days=3))
        Notification.objects.update(read=timezone.now())
        self.assertEqual(notify_once(self.policy, ROTATION_OVERDUE, timezone.now() - timedelta(days=1)), 2)
        self.assertEqual(self.held(self.alice), [ROTATION_OVERDUE])
        self.assertFalse(Notification.objects.filter(read__isnull=False).exists())

    def test_a_notice_older_than_the_stage_is_sent_again(self) -> None:
        notify_once(self.policy, ROTATION_OVERDUE, timezone.now() - timedelta(days=1))
        self.assertEqual(notify_once(self.policy, ROTATION_OVERDUE, timezone.now() + timedelta(seconds=1)), 2)

    def test_overdue_rotations(self) -> None:
        now = timezone.now()
        self.assertEqual(notify_overdue_rotations(now), 0)
        RotationPolicy.objects.filter(pk=self.policy.pk).update(next_due_at=now + timedelta(days=1))
        self.assertEqual(notify_overdue_rotations(now), 0)
        RotationPolicy.objects.filter(pk=self.policy.pk).update(next_due_at=now - timedelta(hours=1))
        self.assertEqual(notify_overdue_rotations(now), 2)
        self.assertEqual(notify_overdue_rotations(now), 0)
        RotationPolicy.objects.filter(pk=self.policy.pk).update(enabled=False, next_due_at=now)
        Notification.objects.all().delete()
        self.assertEqual(notify_overdue_rotations(now), 0)

    def test_event_type_and_daily_job_are_registered(self) -> None:
        event = get_event_type(ROTATION_OVERDUE)
        assert event is not None
        self.assertEqual(str(event.text), "Secret rotation overdue")
        self.assertEqual(event.kind, "warning")
        self.assertEqual(RotationNoticeJob.name, "Secret rotation notices")

    def test_job_run_sends_the_notices(self) -> None:
        RotationPolicy.objects.filter(pk=self.policy.pk).update(next_due_at=timezone.now() - timedelta(hours=1))
        job = RotationNoticeJob.enqueue(immediate=True)
        job.refresh_from_db()
        self.assertEqual(job.status, "completed")
        self.assertEqual(len(self.held(self.alice)), 1)
