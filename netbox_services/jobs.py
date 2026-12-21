# SPDX-License-Identifier: AGPL-3.0-or-later
"""Daily notice: a secret whose rotation is overdue (``RotationPolicy.next_due_at`` has passed)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from core.choices import JobIntervalChoices
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from netbox.events import EVENT_TYPE_KIND_WARNING, EventType
from netbox.jobs import JobRunner, system_job

from .models import RotationPolicy
from .notices import notify_once

if TYPE_CHECKING:
    from datetime import datetime

ROTATION_OVERDUE = "netbox_services.rotation_overdue"


def register_event_types() -> None:
    EventType(ROTATION_OVERDUE, _("Secret rotation overdue"), EVENT_TYPE_KIND_WARNING).register()


def notify_overdue_rotations(now: datetime) -> int:
    """Notify about every enabled policy whose rotation was due by ``now``. Returns the notifications sent."""
    sent = 0
    for policy in RotationPolicy.objects.filter(enabled=True, next_due_at__lte=now):
        sent += notify_once(policy, ROTATION_OVERDUE, policy.next_due_at or now)  # the filter rules out None
    return sent


@system_job(interval=JobIntervalChoices.INTERVAL_DAILY)
class RotationNoticeJob(JobRunner):
    class Meta:
        name = "Secret rotation notices"

    def run(self, *args: Any, **kwargs: Any) -> None:
        del args, kwargs
        self.logger.info("Sent %d notifications", notify_overdue_rotations(timezone.now()))
