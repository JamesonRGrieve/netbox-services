# netbox-services — Agent Operating Guide

Adapted from the sibling `../netbox-system-services` / `../netbox-guests` plugins (same
engineering + test discipline), re-targeted to the **application / service layer**.

`netbox-services` is an **AGPL-3.0** NetBox 4.6 plugin: the **native source of truth for
application install-data + service integrations**. NetBox is the catalog SoT and `about.json`
is generated *from* it; the plugin models deployed app **instances**, their instance-to-instance
**integration edges** (with cardinality), and **HA mirror** pairings — the data the renamed
`tofu-services` provider reads and the Semaphore HA reconciler acts on. See **DESIGN.md** for the
full decision record (§0), data model, critical path, and risks.

**Secret policy (load-bearing):** secret *values* never live here. `InstanceOpenBaoPath.path`
keys an OpenBao location; `CatalogCredential.deploy_var` names the ansible var the generated
value is passed as. NetBox holds the structure; OpenBao holds the secret.

**No config_context, no CustomField data-blob.** Every attribute is a real typed column or a
child row — the `config_context` / JSON-blob approach the lab retires is forbidden (DESIGN §3).
The plugin owns its own models, so nativeness here means flat typed fields + child models for
repeating records (credentials, tokens, ports, openbao paths, test results), never a JSON blob.

---

## Key Directives / Rules

### DO, ALWAYS:
- If functionality won't work without a parameter, make it a **required positional** parameter.
- Any time you modify a source file, ensure its accompanying test under `netbox_services/tests/`
  contains **comprehensive tests for the change WITHOUT MOCKS**, so `manage.py test
  netbox_services` discovers them, and update any `.md` in the same directory.
- Write concise code (avoid obvious comments; one-liners where possible).
- **SPDX header on every source file**: `# SPDX-License-Identifier: AGPL-3.0-or-later`.

### DO NOT, EVER:
- Store a secret value in a model field. Only OpenBao path/var references.
- Re-introduce a `config_context` blob or a CustomField/JSONField used as a data-blob.
- Use frame-local / thread-local state instead of parameters.
- Skip a failing test; keep a broken path as a fallback; or re-implement a function in a second
  place to bypass the original.
- **Mock the database, the ORM, the NetBox API test client, or any integration path.** Tests run
  against a **real test database**; build real `ServiceCatalog` / `ServiceInstance` / core
  `dcim.Device` / `virtualization.VirtualMachine` / `ipam.Service` rows.

### Python / Django Guidelines:
- Import children of `datetime`: `from datetime import date` — never `import datetime`.
- Package-relative imports inside `netbox_services` (`from .models import ServiceInstance`); core
  uses the real path (`from ipam.models import Service`).
- Models inherit `netbox.models.NetBoxModel` (custom fields, tags, journaling, GraphQL — free).

---

## Architecture (NetBox 4.6 plugin)

| File | Responsibility |
|------|----------------|
| `__init__.py` | `PluginConfig` — name `netbox_services`, `base_url='services'`, min/max 4.6; `ready()` wires `signals` |
| `choices.py` | `ChoiceSet`s: instance status, provider scope, HA strategy, distro, database type (port protocol reuses core `ipam.choices`) |
| `models.py` | typed catalog/instance/rotation models + validation helpers |
| `signals.py` | `pre_save` backstop calling `validate_integration_cardinality` (catches ORM/seeder writes that bypass `clean()`); post-commit HA mirror hooks (VM, netbox-guests GuestProfile, ServiceInstance, config value, OpenBao pointer) calling `ha_derive.derive_for_vm` |
| `ha_derive.py` | derives a primary guest's HA mirror intent from `HAMirrorPolicy` (guest, profile, NIC + gateway + IP, instances, config values, HAMirror rows, netbox-database server/replication/nodes, a not-yet-built (staged) mirror guest's instances get the primary's OpenBao pointers they lack); journals a warning on a primary whose MariaDB instance has no database server; create + sync, never deletes a mirror |
| `migrations/0001_initial.py` | hand-authored (NetBox disables makemigrations in prod); verify with `makemigrations --check --dry-run` |
| `api/serializers.py`, `api/views.py`, `api/urls.py` | REST (`NetBoxModelViewSet`) — the contract the provider + seeder read |
| `filtersets.py` | `NetBoxModelFilterSet` per model |
| `tables.py`, `forms.py`, `navigation.py`, `views.py`, `urls.py` | UI (generic NetBox views) |
| `hostscope.py` | **The one host-scope base** (N3, card 593): abstract `HostScopedModel` (exactly one of `device` / `virtual_machine`, `host`, `clean()`, `get_absolute_url()` by the subclass's app) and `host_constraints(prefix, label, *fields)` (the one-host check plus per-host unique constraints). Host-scoped models in other plugins (netbox-host, meshcore, reticulum) subclass it; a service-backed model takes its host from `ServiceInstance.parent` instead, and its `clean()` calls `check_service_host(self)` (reads the row's `service_instance`, `device_id`, `virtual_machine_id`), which runs `check_host_ids(instance, device_id, vm_id)`: a ValidationError when the named host is not the instance's parent. Django has no type stubs here, so runtime attributes (`*_id`, `_meta`) are read through `getattr` with named constants. Imports no concrete model. |
| `orm.py` | Typed ORM reach for `basedpyright --strict` (card 593): `manager(model)` (`model.objects`) and `all_of(model)` (`model.objects.all()`), both `Any`. NetBox ships no Django stubs, so a direct `Model.objects` call counts three type errors; every plugin that requires netbox_services uses these for form/filter querysets and in tests. No Django import, so the module costs no missing-stub errors. |
| `detail.py`, `templates/netbox_services/object_detail.html` | every detail view subclasses `GenericDetailView`: the model's own `<model>.html` if one exists, else the generic page listing every field. **Reference copy** for every netbox-* plugin (byte-identical, with `tests/test_detail_pages.py`, which fails any view whose template does not resolve); templates ship in the wheel through `[tool.setuptools.package-data]` |
| `bulk.py`, `tests/bulk_check.py` | Import from a file and Edit Selected (card 593 batch 2): `urlpatterns += bulk_for_lists(urlpatterns)` (the last line of `urls.py`) gives every `<name>_list` route NetBox's import and bulk-edit views, built from the model's own fields (`bulk_urls`). A link in a file is the linked record's name, slug, or number when it has neither; an `id` column updates. Edit Selected leaves out names, slugs, unique fields, secret references, generic links, JSON and lists. **Reference copy** for every netbox-* plugin with models (byte-identical, with `tests/test_bulk_pages.py`, which checks every list's pages and every branch on stand-alone fields, and `tests/bulk_check.py`, whose `check_bulk_pages` exports a record and imports it back unchanged) |
| `graphql/__init__.py` | placeholder (auto GraphQL via `NetBoxModel`) |
| `search.py` | global search indexes (card 593 batch 1); `tests/test_global_search.py` lists the unindexed models |
| `notices.py` | expiry notices for every plugin (card 593 batch 1): `notify_once(obj, event_type, since)` notifies the members of the NetBox notification group named by the `notice_group` setting (default "Operations") once per stage; a newer event replaces the older one, unread. No group, no notice. NetBox calls nobody (alerts to people are GoAlert's) |
| `dashboard.py`, `templates/netbox_services/inc/waiting_widget.html` | The "Waiting for me" dashboard tile (G5, `netbox_services.WaitingWidget`, registered in `ready()`): every installed plugin's `PluginConfig.waiting` entries `(label, "app.model", {list filter: value})`, each counted through that model's own list filterset, limited to what the person may view, and linked to the same filtered list. Ours: rotations `overdue` (here), pki `renewal_due`, pf `review_overdue`, surveillance door codes `expired` + `enabled` |
| `jobs.py` | daily system job `RotationNoticeJob`: event `netbox_services.rotation_overdue` for each enabled `RotationPolicy` whose `next_due_at` has passed. Event types are registered in `ready()` |

### Model — catalog + instance SoT
**Catalog layer** (`about.json` is generated from it):
- **ServiceCatalog** (the type): identity + resources (flat `install_*`/`runtime_*`/`disk`) +
  lifecycle playbooks + `verification` (health_endpoint, health_status_codes[], requires_database,
  database_type, requires_cache) + `ha_strategy` + `ingress_haproxy_backup`.
- **CatalogCredential** (FK): `cred_id`, `length`, `deploy_var` (credentials[]).
- **CatalogToken** (FK): `name`, `output_var` (provides_tokens).
- **CatalogSecondaryPort** (FK): `port`, `protocol`, `name` (verification.secondary_ports[]).
- **IntegrationCatalog** (FK): `type`, `requires_service`, `requires_tokens[]`, `playbook`,
  `description`, `provider_scope` (shared|dedicated), `consumer_max` (cardinality source).
- **IntegrationCatalogParam** (FK IntegrationCatalog): `key`, `value_type`
  (string|int|bool|url|list|map|float|secret; legacy secret_ref accepted), `required`, `default`, `secret`, `description` — the typed
  schema for the per-edge integration config params (SSO redirect URIs/scopes, cache db-index, S3
  bucket/prefix, SMTP from-address, …) that today live inline in each `integrate_*.yml`. Catalog
  side of the catalog-declares / instance-values split (sibling of `CatalogToken`).
- **CatalogTestState** (FK): `(catalog, distro)` stages (install/init/customize/unlock) + telemetry
  — the home of about.json `state{}`, written back by the harness (a Semaphore job).
  - **CatalogTestIntegration** (FK test_state): per-provider `integrate` result.

**Instance layer** (what the provider reads):
- **ServiceInstance**: FK catalog; `parent` GFK → `virtualization.virtualmachine | dcim.device`
  (limited via `parent_object_type.limit_choices_to`); `hostname`; `status`; actual resources;
  `listeners` M2M → `ipam.Service` (ports live in IPAM — no port column here).
  `tenant` FK → `tenancy.Tenant` (G4: the client it belongs to; an object permission constrained on `tenant__slug`,
  or `instance__tenant__slug` for rows hung off an instance, limits a client to theirs), NetBox's own `owner`
  (`users.Owner`, declared as 4.7's `OwnerMixin` does, no reverse accessor) and contacts (`ContactsMixin`, the
  Contacts tab) (G3). Filters `tenant`, `tenant_id`, `owner_id`, `contact`, `contact_role`, `contact_group`.
  `maintenance_window` (bool, default no, migration 0023): the instance's maintenance window is open. Only an `erpnext`
  instance may set it (`clean()`, a 400 over the API; every instance serves it, false by default); the
  Frappe stack (card 393) turns it into the site's `maintenance_mode` and `allow_reads_during_maintenance`. Filter and
  column of the same name.
- **ServiceInstanceExtension** (FK instance): one installed plugin / theme / app / module: `kind`, `name`, `version`,
  `source_url`, `branch`, `module`, `position`, `install_tier`, `enabled`, `managed`, and for an `app` only
  (`clean()`, migration 0023, card 393): `moves_together` (default no: the app's commit moves with the instance's other
  such apps as one `frappe_app_set`, not by its own `frappe_app`) and `required_asset_keys` (list of text, default
  empty, each once and none blank: the asset keys the build must produce). Filter `moves_together`.
- **SecretReference** (N8, card 593): where a credential for **any** NetBox object lives in OpenBao.
  GFK `assigned_object` (`assigned_object_type` + `assigned_object_id`, any content type; `clean()` rejects a
  missing object) + `key` + `path` (`validators.validate_openbao_ref`) + optional `field` (blank = `key`) +
  `description`; unique (object, key). API `secret-references/`, filters `device_id`, `virtual_machine_id`,
  `tenant_id`, `assigned_object_type`, `key`, `q`. The form takes exactly one of device / VM / tenant /
  service instance. Typed home of the retired `bao_secret_path` device and tenant custom field.
  `validators.validate_openbao_ref` is the one shared OpenBao-reference rule other plugins import
  (it replaces the copies in database, meshcore, surveillance and telephony as they move to it).
- **InstanceOpenBaoPath** (FK): `key`, `path` (credential/token references → OpenBao), optional `field`
  (the key inside that secret when it differs from `key`, so a pointer can follow the OpenBao grammar's
  purpose leaves, e.g. `admin_password` → `…/svc/<service>/admin` field `password`; blank = `key`).
  `generator` (`InstanceOpenBaoPathGeneratorChoices`: blank = supplied, `alnum32`, `policy32`, `fernet32`,
  `ed25519`, `ed25519_public`, `bcrypt32` (a bcrypt hash, cost 10, of a 32-alnum password),
  `bcrypt32_password` (that hash's password), `tk_lower29` (`tk_` + 29 lowercase letters and digits, an
  ntfy access token), or `config` = a copy of the instance's `<catalog>_<key>` config value) says
  whether the pipeline generates the value at `path` + `effective_field`, and to which shape; filter
  `?generator=`. `clean()` rejects two *different* non-blank generators at one path + effective field;
  blank beside a generator is allowed (rows are marked one at a time; the tofu consumer enforces
  whole-leaf marking). An `ed25519_public` pointer needs an `ed25519` pointer at the same path, and a `bcrypt32_password`
  pointer a `bcrypt32` one (`PAIRED_GENERATORS` in `models.py`; seed the
  private half first); a `config` pointer needs the instance's `<catalog>_<key>` ServiceInstanceConfigValue.
  Optional `vault` FK → an `openbao`-catalog ServiceInstance (PROTECT), set only for a cross-OU read;
  the read-only `effective_vault` (API, table) is `vault`, else the single **active** openbao instance
  whose host has the same tenant as the pointer's host, else the active one on an untenanted host
  (the operator's vault); None when ambiguous. A client vault takes over its tenant's pointers when
  its instance goes active (card 407).
- **Integration** (edge): `consumer`/`provider` FK → ServiceInstance, `type`, `requires_tokens[]`,
  `description`; `unique_together(consumer, type, provider)`; cardinality via
  `validate_integration_cardinality` (clean() + pre_save signal). `consumer_max` is a count check,
  so validation-only (cannot be a DB constraint) and can race under concurrent writes.
- **IntegrationParam** (FK Integration): `key`, `value` — the per-edge config value a `tofu-*`
  consumer reads from the REST API. **Store-on-override**: a row exists only when the edge sets a
  value differing from the `IntegrationCatalogParam.default` (or a required param with no default);
  effective config = catalog defaults overlaid with these rows. `unique(integration, key)`;
  `value` rendered per the matched catalog param's `value_type` (`list` = newline-delimited, order
  preserved; `map` = newline-delimited `key=value`; `secret` = OpenBao path). `clean()` rejects an undeclared key, a value that fails
  its `value_type` parse, and an **inline value on a secret param** (must be an OpenBao path — secret
  values never live here); the edge's `clean()` rejects a missing required param without a default.
- **HAMirror** (edge): `mirror`/`primary` FK → ServiceInstance; `unique(mirror, primary)`; both
  must be the same catalog type; the reconciler reads `mirror.catalog.ha_strategy`. `active_node`,
  `cloudflare_lb`, and `seeded` (the mirror holds the primary's data; the hub root starts
  replication both ways only then).
- **HAMirrorPolicy** (rule, card 404): a guest in `source_cluster` named `source_name_prefix…` gets
  a mirror `mirror_name_prefix…` in `target_cluster` (host `target_device`): VMID + `vmid_offset`,
  interface `interface_name` on `vlan` with `gateway`, address = the primary's host offset inside
  `prefix`; one instance per primary instance of a `catalogs` type, config values per
  `CatalogConfigParam.mirror_mode` (`copy` | `omit` | `fixed` → `mirror_value`), an HAMirror row per
  catalog whose `ha_strategy` is not none, and for MariaDB master-master the netbox-database server +
  group `replication_name_prefix<key>-replication` + nodes (server ids = VMIDs); while the mirror
  guest is staged, each mirror instance gets each primary OpenBao pointer it lacks (key, path, field, vault; no generator), and a
  primary MariaDB instance without a database server gets a journal warning. `ha_derive` creates
  and syncs (sizing, guest shape, config); a mirror's status, swap, journald management, LXC
  features (`["nesting"]` at create), node/pool/storage and credentials stay its own. Required legacy
  VM custom fields (netbox-guests' `guest_type`) are copied at create. Policy saves trigger nothing;
  a change to a matching primary does, after commit. netbox-guests and netbox-database are optional
  (`apps.is_installed`); without netbox-guests nothing is derived.
- **RotationPolicy**: service instance + secret kind + OpenBao path reference + cadence/on-demand
  trigger metadata + atomic HostRole + consumer M2M fan-out + optional Semaphore schedule ref.
  Secret values never enter NetBox.

**MCP-companion layer** (the bolt-on pattern — an agent-facing MCP server installed *alongside* a
service, as its own resource):
- **CatalogMcpServer** (FK catalog): what a companion *is* for a service **type** — `name`,
  `source_type` + `source` (a *reference*: git/pypi/oci/distro, never vendored content),
  `default_version`, `transport` (`stdio`|`http`), advisory `default_port`, `upstream_url`, and
  **`capability`** (`read_only`|`read_write`). Unique `(catalog, name)`.
- **CatalogMcpServerParam** (FK): the typed schema for companion env/config knobs
  (`ENABLE_PLUGIN_DISCOVERY`, `LOG_LEVEL`, …) — exact sibling of `IntegrationCatalogParam`, so those
  knobs never become an untyped blob.
- **McpServer** (FK service_instance + FK catalog_mcp): THE bolt-on resource — one companion daemon
  fronting one instance, with `version`/`transport` overrides, `status`, `bind_address`,
  `listeners` M2M → `ipam.Service` (**ports live in IPAM — no port column**), `autostart`,
  `managed`, and `token_key`/`auth_token_key` naming `InstanceOpenBaoPath` keys **on the fronted
  instance** (references, never values — the companion reuses the service's existing credential
  rows rather than duplicating them). Unique `(service_instance, catalog_mcp)`.
  `effective_transport`/`effective_version` are computed fallbacks the provider reads so it never
  re-implements the override logic.
- **McpServerParam** (FK): per-companion store-on-override values, validated against the declared
  catalog param via the shared `validate_integration_param_value`.

> **Why not a `CatalogExtension`.** An extension is an in-process add-on installed *into* an app
> (a WordPress plugin, a NetBox plugin) — kind/name/version and nothing else. A companion is a
> **separate daemon** with its own source, listener, credential, unit lifecycle and trust level.
> Genuinely divergent behaviour, so it gets its own thin pair (DRY ≠ forcing unlike things together).

> **`capability` is deliberately catalog-owned and has no instance-level field.** It is a security
> boundary, not a preference: the harness's Bash-tool deny rules (`tofu apply*`, `pvesh set:*`, …)
> **do not bind MCP tool calls**, so "can this companion mutate?" must be an auditable, queryable
> attribute of declared intent — and an instance must not be able to quietly widen a read-only
> companion into a mutating one. `McpServer.capability` is a read-only property proxying the catalog.

---

## Testing (NO MOCKS — real DB, NetBox test framework)

- Tests live in `netbox_services/tests/` (`test_models.py`, `test_api.py`, `test_filtersets.py`).
  Use `utilities.testing` base classes; build real catalog/instance rows + core
  device/VM/ipam.Service via a `tests/utils.py` helper.
- **Run**: `python /opt/netbox/app/netbox/manage.py test netbox_services --keepdb -v2`.
- **Verification owed (cannot run offline — no NetBox env in the build host):**
  `makemigrations netbox_services --check --dry-run` on an ephemeral NetBox, and a full test run.
  Re-confirm against the pinned NetBox 4.6: the `ServiceInstance.parent` GFK field names +
  `limit_choices_to` Q serialization, and the `ipam.Service` M2M target.
- **Offline substitute for the migration check.** Because `makemigrations --check` needs a NetBox
  env, hand-authored migrations are additionally verified by AST-comparing the migration's per-model
  field set against `models.py` — it catches the failure mode that actually bites a hand-authored
  migration (a field present in one place, absent in the other). `0007_mcp_servers` passes at 31
  fields across 4 models. This is a *supplement*, not a replacement: it cannot catch altered field
  *kwargs*, so the real `--check` is still owed.

---

## Licensing
- **AGPL-3.0-or-later**, SPDX header in every file (SOP → *Code Quality and Testing*).

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_services/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_services --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
