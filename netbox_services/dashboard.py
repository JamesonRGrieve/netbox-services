# SPDX-License-Identifier: AGPL-3.0-or-later
"""The "Waiting for me" dashboard tile (G5, operator 2026-12-24 qq #762: "Tiles, and a new default page").

Every installed plugin may list what falls due in it as a ``waiting`` attribute on its ``PluginConfig``: a tuple of
``(label, "app_label.model", {list filter: value})``. The tile counts each with the model's own list filter, limited to
what the person may see, and links to that same filtered list, so the count and the list never disagree. A model the
person cannot view is left out. No plugin imports another for this: the tile reads the attribute.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from django.apps import apps
from django.template.loader import render_to_string
from django.urls import resolve
from django.utils.translation import gettext_lazy as _
from extras.dashboard.utils import register_widget
from extras.dashboard.widgets import DashboardWidget
from utilities.permissions import get_permission_for_model
from utilities.querydict import dict_to_querydict
from utilities.views import get_action_url

if TYPE_CHECKING:
    from collections.abc import Iterator

    from django.http import HttpRequest

WAITING_WIDGET = "netbox_services.WaitingWidget"


def waiting_items() -> Iterator[tuple[object, str, dict[str, str]]]:
    """Every installed app's ``waiting`` entries, in INSTALLED_APPS (PLUGINS) order."""
    for config in apps.get_app_configs():
        yield from getattr(config, "waiting", ())


def waiting_rows(request: HttpRequest) -> list[tuple[str, int, str]]:
    """``(label, count, url)`` for each entry whose model the person may view."""
    rows: list[tuple[str, int, str]] = []
    user: Any = request.user
    for label, model_label, params in waiting_items():
        model: Any = apps.get_model(model_label)
        if not user.has_perm(get_permission_for_model(model, "view")):
            continue
        url = get_action_url(model, action="list")
        query = dict_to_querydict(params)
        view: Any = resolve(url).func
        filterset: Any = view.view_class.filterset
        count = filterset(query, model.objects.restrict(user, "view")).qs.count()
        rows.append((str(label), count, f"{url}?{query.urlencode()}"))
    return rows


class WaitingWidget(DashboardWidget):
    default_title: ClassVar[object] = _("Waiting for me")
    description: ClassVar[object] = _(
        "What falls due across the plugins: renewals, reviews, rotations and ended door codes."
    )
    template_name = "netbox_services/inc/waiting_widget.html"
    width = 12
    height = 3

    def render(self, request: HttpRequest) -> str:
        return render_to_string(self.template_name, {"rows": waiting_rows(request)})


def register() -> None:
    """Called from ``ready()``: puts the tile in NetBox's widget list."""
    register_widget(WaitingWidget)
