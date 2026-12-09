# Foundry operations

## If the Foundry tools are missing, the MCP server failed at startup

**Symptom:** `build_datasets`, `get_build_status`, `run_sql_query_on_foundry_dataset` and the
rest are simply absent. Searching for them returns nothing.

**This is not an environment limitation and must not be worked around.** `palantir-mcp` is
configured in `.mcp.json` and enabled in `.claude/settings.local.json`
(`enabledMcpjsonServers`). `FOUNDRY_HOST` and `FOUNDRY_TOKEN` are supplied from the `env` block
there and are expanded into `.mcp.json` at load, so a literal `${FOUNDRY_TOKEN}` sitting in
`.mcp.json` is correct authoring, not a bug.

**Cause observed 2026-08-08:** the server is launched with `npx -y palantir-mcp`. On a cold npx
cache that fetch exceeds the MCP startup timeout, the server is marked failed, and Claude Code
does not retry for the rest of the session. Measured: a 10-second window failed on a cold
cache; a 60-second window succeeded and the package landed in
`~/AppData/Local/npm-cache/_npx/`. Once warm, startup is fast.

**Fix:** `/mcp` to inspect status and reconnect, or restart the session. Consider raising
`MCP_TIMEOUT` in the `env` block to make a cold start survivable.

**Verify by hand** without a session restart, piping an initialize plus `tools/list` into the
server over stdio:

```
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"d","version":"1"}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  | npx -y palantir-mcp --foundry-api-url "https://$FOUNDRY_HOST"
```

A healthy server answers with `serverInfo.name = com.palantir.mcp-server` and lists
`build_datasets` first. Redact `FOUNDRY_TOKEN` from any output before pasting it anywhere.

---

## What the MCP tooling cannot do

Checked against the live tool list 2026-08-08. These are not missing because of configuration;
there is no tool surface for them, so plan around them rather than hunting.

| Task | Status |
|---|---|
| **Author or edit a Workshop module** (layout, views) | **No tool exists.** Browser only |
| **Build a Workshop CUSTOM WIDGET** | **Yes.** `get_custom_widget_documentation` plus the OSDK React tooling. A widget embeds *inside* a Workshop module, so the module still has to be assembled in the browser |
| Merge an ontology global proposal | No. `create_global_proposal` opens it, approval is a UI action. `close_global_proposal` closes WITHOUT merging and cannot be undone |
| Create a Dev Console application | No. UI only; it yields the `applicationRid` that `connect_to_dev_console_app` needs |
| Deploy or host a front end | No. Dev Console |

Also fully reachable: publishing an Ontology SDK (`create_or_update_ontology_sdk_version`,
including a `standalone` target needing no Dev Console app), wiring a repo to an existing app
(`connect_to_dev_console_app`), and writing an OSDK React front end (`convert_to_osdk_react`,
`get_osdk_react_components_documentation`).

### AI FDE has the same boundary, so switching tools does not move it

**AI FDE** is Foundry's in-platform agent and is more capable than this MCP in several ways
(native tool use, transform and function previews, Pipeline Builder, governance auditing,
closed-loop self-validation). Its **documented capability list** is: data integration, data
connection, ontology editing, functions editing, exploration, governance, **OSDK React
(React applications or custom widgets)**, and platform Q&A.

**Workshop module authoring is not on that list either.** Its application capability is the
same category: OSDK React apps and custom widgets. It also proposes changes through a Global
Branch proposal or a pull request for human review, exactly like the flow used here.

**Consequence for Phase H:** the Workshop module and its views are assembled by a human in the
browser regardless of which agent is driving. Everything that goes *in* it, including a custom
widget for the cluster graph that `PLAN.md` notes Workshop cannot draw, can be built by an
agent.

#### Confirmed live 2026-08-18: AI FDE denies on Workshop module edits, and the error misleads

Asked to change a table inside the Component tab, AI FDE returned:

```
{"type":"STATUS","status":500,"body":{"errorCode":"INTERNAL","errorName":"Default:Internal",
 "parameters":{"errorName":"Security:PermissionDenied","errorCode":"PERMISSION_DENIED"}}}
```

**AI FDE HAS NO SEPARATE IDENTITY. Do not go looking for an agent principal to grant a role to.**
Per the live security docs: "all operations are executed using your authenticated Foundry
session. There is no separate credential, service account, or escalated privilege involved" and
"permission errors are identical to what you would see if you performed the same operation
manually." So AI FDE's permissions are exactly the operating user's, and the question is only
ever whether **that user** can do the thing.

**Which makes it decisively testable in 30 seconds: try the same edit by hand in the browser.**

| Manual edit works | Manual edit denied |
|---|---|
| You hold Editor, AI FDE did too, so this is a **capability** gap | You lack **Editor on the module**, which is the real fix |

**Workshop roles are held on the module, not inherited from the project.** Viewer opens a module,
Editor edits it. The **Check access** panel in the Workshop sidebar answers this directly.

**Second local check:** AI FDE's tools are listed in the **Tools** menu under the input field. No
Workshop tool there means no Workshop surface to call, and no role grant creates one. If it never
raised an approval prompt before failing, that also points at a missing tool, since mutating
operations require per-action approval.

**Capability list re-read live 2026-08-18**, because these lists move: modes are data integration,
data connection, ontology editing, functions editing, exploration, governance, **machine
learning** (new since 2026-08-08), OSDK React, platform Q&A. Domain capabilities are filesystem,
notepad, solution design, execute actions. **Workshop is in neither**, though the capability list
says "including but not limited to", so treat it as strong evidence rather than proof.

Ruled out at the time, so do not re-check them: the MCP token read every dataset fine, every
resource sits in one project (`/H1b-fraud-detection-b2eba4/H1b Fraud`), and proposal
`c1459639` was already DEPLOYED rather than holding a lock.

---

## Token expiry hits TWO places, and refreshing one does not fix the other

Confirmed live 2026-08-11, the documented expiry date.

1. **The MCP server** reads `FOUNDRY_TOKEN` from the `env` block of
   `.claude/settings.local.json` **at startup**. Editing the file is not enough; run `/mcp` to
   reconnect. A cold reconnect may time out once and succeed on a second attempt, which is the
   npx-cache behaviour described at the top of this file.
2. **Git** authenticates separately, with the credential **embedded in the remote URL** in
   `foundry-repo/.git/config`. A refreshed MCP token leaves git still presenting the old one,
   and the failure is `fatal: Authentication failed` on fetch or push while MCP calls succeed.

Fix git without printing the secret:

```
cd foundry-repo
python -c "
import json, subprocess
tok = json.load(open('../.claude/settings.local.json', encoding='utf-8'))['env']['FOUNDRY_TOKEN']
url = subprocess.check_output(['git','remote','get-url','origin'], text=True).strip()
tail = url.split('@', 1)[1]
subprocess.check_call(['git','remote','set-url','origin', f'https://:{tok}@{tail}'])
"
```

**A commit made before the push fails is still committed locally.** Do not redo the work; fix
the remote and push. `.git/config` is not tracked, so the token is not at risk of being
committed, but never echo the remote URL unredacted.

---

## Code repositories are git repositories

`ri.stemma.main.repository.*` is Foundry's own git service. **`build_datasets` takes a commit
hash, not a working directory**, so uncommitted local edits are invisible to it. This is where
the lineage guarantee comes from: every dataset traces to exact code.

```
cd foundry-repo
git add -A && git commit -m "..."
git fetch origin && git rebase origin/master      # not optional, see below
git push origin master
git rev-parse HEAD                                # feed this to build_datasets
```

**Foundry pushes to the repo by itself.** It commits things like "Update Conda dependencies
[skip ci]" without warning, so a push that worked a minute ago gets rejected as
non-fast-forward. Always fetch and rebase before pushing.

**Set git identity locally in the clone.** There is no global identity on this machine, and a
rebase fails halfway through with `unable to auto-detect email address`, leaving the branch
mid-rebase.

```
git config user.email "..." && git config user.name "..."
```

New files in `transforms-python/src/ghost_employer/datasets/` are auto-discovered by
`pipeline.discover_transforms`, so adding a transform needs no registration edit. Package
`ghost_employer` must be in `setup.py` so `from ghost_employer.shared import ...` resolves on
executors.

---

## Building

```
build_datasets(repositoryRid, branchName="master", commitHash=<sha>, datasetIdentifiers)
```

Use `filePaths` (repo-relative, e.g.
`transforms-python/src/ghost_employer/datasets/x.py`) when output RIDs are not known, and
`datasetRids` to rebuild specific datasets.

**CI checks and the dataset build are separate layers, and CI passing does not mean the build
passed.** Check both. For failure detail, `search_dataset_builds` on the
`ri.foundry.main.build.*` RID, then `get_job_status` on the failed job for the full stack
trace.

Typical timing: CI about 1 minute, the eight-transform build about 7 minutes, a
single-transform rebuild about 70 seconds per layer.

### Polling

**Every poller has been observed stale. There is no reliable one.**

- 2026-08-09: `get_build_status` scoped by `buildRid` reported CI as RUNNING for 13 to 15
  minutes after both layers had finished in about 70 seconds each. A `branch` ref was fresh.
  `search_dataset_builds` was also stale in that incident.
- 2026-08-08: **the reverse.** `get_build_status` on a `branch` ref reported RUNNING five
  minutes after `search_dataset_builds` correctly showed the build SUCCEEDED at 04:53:21.

**Query the output dataset. It is the only ground truth.** Run a cheap
`run_sql_query_on_foundry_dataset` that returns a number the change should move, and treat the
pollers as hints. `search_dataset_builds` carries `finishedTime`, which is the most useful
single field when a poller and the data disagree.

Do not resubmit a build that merely looks stuck. A duplicate build wastes the full cycle and
confuses the lineage.

---

## Re-uploading an existing dataset

**`create_and_write_to_foundry_dataset` only creates.** On a dataset that already exists it
fails with `Catalog:DuplicateDatasetName`, and deleting to recreate mints a new RID, which
breaks every reference in the transforms repo and in `project-map.md`.

Use the Datasets v2 endpoint against the existing RID:

```
POST /api/v2/datasets/{rid}/files/{filePath}/upload?branchName=master&transactionType=SNAPSHOT
```

**A SNAPSHOT upload clears the branch schema.** The dataset reads back as `schemaNotFound`
and every downstream transform fails on it. Re-apply the schema after each upload:

```
PUT /api/v1/datasets/{rid}/schema?branchId=master&preview=true
```

The body needs the CSV parser envelope (`TextDataFrameReader`, `CSV_PARSER`, `skipLines: 1`,
comma delimiter, `jaggedRowBehavior: THROW_EXCEPTION`) with every column declared `STRING`.
Copy the envelope from a dataset whose schema is still intact.

**Derive column order from the local CSV header**, not the previously registered schema.
Order drifts between regenerations even when names are identical: `lca_fy2025.csv` moved
`LAWFIRM_BUSINESS_FEIN` from position 34 to 59 that way.

---

## Updating an object type replaces its datasource wholesale

Confirmed live 2026-08-16 adding six properties to `Employer`.

`create_or_update_foundry_object_type` documents that on UPDATE, **properties** omitted from
`propertyTypes` are retained. **The datasource mapping does not behave that way.** Both of the
obvious minimal edits fail:

| What you send | What happens |
|---|---|
| 6 new properties, 6 new mappings | `ObjectTypeDatasourceWithoutPrimaryKeyColumn`. The new mapping IS the mapping, and it has no primary key |
| 6 new properties, all 62 mappings | Mismatch between object-type properties and datasource property mappings |

So adding one property means **restating every property definition and every mapping**,
including the primary key and every `editOnly` entry. The blast radius of a one-property change
is the whole object type.

**Read the current definition first and diff the branch before opening a proposal.** These are
what a transcription slip silently drops, and none of them fail loudly:

- `isNullable: false` on the primary key and any required field
- `editOnly` mappings, which become column mappings if you forget them and then a rebuild
  overwrites reviewer edits
- `isLongText` / `supportsExactMatching` on long text fields
- property descriptions, which are the only place several load-bearing caveats live

A cheap check on the branch: count `apiName` occurrences (properties plus link traversals plus
the object itself), count `editOnly`, count `isNullable": false`, and confirm the primary key
column is mapped. **The UI does this change safely in a couple of minutes**, and for a small
addition that is the lower-risk route.

## Schema gotchas

**Declare every column `{"type": "string"}` explicitly.** Foundry schema inference eats
leading zeros on `NAICS_CODE`, `SOC_CODE`, ZIP and FEIN.

**Foundry schema field names are case-insensitive.** A derived column may not differ from its
raw source by case alone: `received_date` alongside `RECEIVED_DATE` fails the write with
`Schema:CollidingFieldSchemaNames`.

Derived names in `clean_lca` are therefore `filing_date`, `decided_date`,
`employment_start_date`, `positions_total`, `n_new_employment`, `n_change_employer`,
`n_worksite_locations`, `n_worksite_workers`. For the same reason `clean_bls` emits
`bls_soc_title`, not `soc_title`.

When adding a feature transform that joins alongside `employer_base`, prefix its columns
(`beh_`, `dup_`) to guarantee no collision.

---

## Verifying

`run_sql_query_on_foundry_dataset` with backticked dataset RIDs. Use it after every upload to
check row counts against local, and to read `qa_checks`.

**Row count alone is not enough.** Employer names routinely contain commas and embedded
commas produce off-by-thousands parse failures. Also confirm string typing survived:
`SOC_CODE` must retain the dotted O\*NET form, `NAICS_CODE` its 6-character width,
`EMPLOYER_FEIN` its dashes, and ZIPs their leading zeros.

---

## Ontology

`Employer` (PK `employer_id`), `LCA_Filing` (PK `CASE_NUMBER`, FK to employer), stretch
`Officer` and `Preparer`. Links give the platform a semantic identity to address by name.
Without it the scored table is a CSV nothing can query dynamically.

**Ontology object creation needs a `globalBranchRid`**, and the default is an ontology
branch, not a global branch.

Consumers: Workshop for the investigator UI, AIP Logic for the risk explanation written back
as an editable property, optional OSDK React app for the cluster graph Workshop cannot draw.
