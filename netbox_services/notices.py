# SPDX-License-Identifier: AGPL-3.0-or-later
"""Expiry notices: tell the members of one NetBox notification group when something is due.

The group is named by this plugin's ``notice_group`` setting ("Operations" unless set). NetBox keeps one notification
per user and object, so a newer event for an object replaces the older one and shows as unread. A notice is sent
once per stage: ``since`` is when the stage began, and a member who already has that event from then on is skipped.
NetBox calls and texts nobody; alerts to people belong to GoAlert (SOP: NetBox Plugin Map and Conventions).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.contrib.contenttypes.models import ContentType
from extras.models import Notification, NotificationGroup
from netbox.plugins import get_plugin_config

if TYPE_CHECKING:
    from datetime import datetime

    from django.db.models import Model

DEFAULT_GROUP = "Operations"


def notice_group_name() -> str:
    """The notification group that receives notices."""
    return str(get_plugin_config("netbox_services", "notice_group", DEFAULT_GROUP))


def notify_once(obj: Model, event_type: str, since: datetime) -> int:
    """Notify each member of the notice group about ``obj``, unless they already hold ``event_type`` for it from
    ``since`` on. Returns how many members were notified; 0 when the group doesn't exist."""
    group = NotificationGroup.objects.filter(name=notice_group_name()).first()
    if group is None:
        return 0
    object_type = ContentType.objects.get_for_model(obj)
    sent = 0
    for user in group.members:
        held = Notification.objects.filter(object_type=object_type, object_id=obj.pk, user=user)
        if held.filter(event_type=event_type, created__gte=since).exists():
            continue
        held.delete()
        Notification.objects.create(object_type=object_type, object_id=obj.pk, user=user, event_type=event_type)
        sent += 1
    return sent
