# The declarative contract, version 1

**Audience:** catalog authors. The workflow around this reference is
[For the catalog author](./catalog-author.md).

**Language:** [English](./contract-v1.md) · [Français](./contract-v1.fr.md)

`meta.yml` and `lab.yaml` are the public interface of dsoxlab. They are what a
catalog author writes, and the only thing that ties their repository to the
tool. This page freezes what version 1 of that interface guarantees.

Two JSON Schemas describe the same contract for your editor and your CI:
[`schemas/meta.schema.json`](../schemas/meta.schema.json) and
[`schemas/lab.schema.json`](../schemas/lab.schema.json). They are checked
against the parser by a test, so they cannot quietly drift from the code.

---

## `schema_version`

Both files accept a `schema_version` integer at their root.

```yaml
schema_version: 1
repo:
  id: my-training
  category: my-domain
```

| Situation | What dsoxlab does |
| --- | --- |
| Field absent (every existing catalog) | Read as version **1**. Nothing to change. |
| `schema_version: 1` | Read as version 1. |
| `schema_version:` left blank | Read as version 1: an empty value is an absence. |
| A version newer than the tool understands, in `lab.yaml` | The lab is **left out**, and a message names the file, the version and the fix. The rest of the catalog is served normally. |
| A version newer than the tool understands, in `meta.yml` | The command **stops**. `meta.yml` describes the whole catalog: reading it wrong would make everything downstream untrustworthy. |
| Anything that is not a YAML integer ≥ 1 | Refused, and `dsoxlab validate-structure` names the file and the value. |

The read is deliberately strict where the rest of the contract is lenient:
`"1"`, `1.0` and `true` are refused. A version number is not a measurement you
round — `1.5` would silently become `1`, and silence is exactly what this field
exists to remove.

`dsoxlab validate-structure` reads `schema_version` **straight from disk**,
before discovery. That matters: every other check iterates over labs that were
already loaded, so a file the parser rejects normally slips through validation
without a word. This one sees it.

> **Not to be confused with the JSON output version.** `dsoxlab list-labs
> --json` emits a document carrying its own `schema` field. That one versions
> what dsoxlab **writes** for other programs; `schema_version` versions what
> dsoxlab **reads** from a catalog. Two contracts, two audiences, two rhythms.
> They are never bumped together out of reflex.

---

## `meta.yml` — repository root

Only `repo.id` is required. `repo.category` became optional in 0.1.88, and
`validate-structure` asks for it as soon as one `lab.yaml` exists. A repository whose labs are all
`shell` has no `infra:` block at all, and that is a supported case, not an
omission.

### `repo` (required)

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `id` | **yes** | string | Slug of the repository. Namespaces the state directory and the service containers. |
| `category` | no | string | Free-form. Becomes the default `section` of every lab. dsoxlab knows no list of domains. Optional since 0.1.88: a repository that only provisions infrastructure has no lab to place. `validate-structure` asks for it as soon as one `lab.yaml` exists, because a lab that sets no `section` of its own would inherit an empty one and stay out of reach of `list-labs --section`. See [infrastructure without labs](./infra-only.md). |
| `title` | no | string | Human-readable name. |
| `blog_url` | no | string | Home page of the online course. |
| `description` | no | string | One paragraph. |
| `issues_url` | no | string | Where to file an issue about **this catalogue** rather than about the engine. Read by `dsoxlab support --issue`. Without it, the tool falls back to the repository's `origin` remote, which assumes a remote by that name and a host whose issues live under `<repo>/issues`. Like `doc_url`, it goes through [the URL policy](./security.md): `http`/`https` only, a hostname, no `user:password@`. A rejected value falls back to the remote. |

### `learning` (optional)

Where this catalogue expects a proof of practice to be handed in. A root block
rather than one more `repo.*` field: handing in is not the repository's identity,
and what comes next — a resume page, an expected format — will fit here without
spreading `repo.*` any further.

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `portal_url` | no | string | Hand-in URL, in `https`. See [the portal policy](./security.md). |
| `sync` | no | mapping | The synchronisation API used by `dsoxlab login` and `dsoxlab push`. See below. |

```yaml
learning:
  portal_url: https://formation.example.org/my-learning/
  sync:
    protocol: learner-sync/1
    api: https://api.example.org
    issuer: https://issuer.example.org
    oauth_domain: https://login.example.org
    client_id: 0123456789abcdefghijkl
    callback_url: https://formation.example.org/auth/cli/
```

**`learning.sync`** declares where `dsoxlab push` hands proofs over without a
browser. Absent by default: then `dsoxlab login` and `dsoxlab push` say this
catalogue declares no synchronisation, and nothing leaves the machine. A sending
needs three things to coincide, and two are missing by default: this block, a
`dsoxlab login`, and a `dsoxlab push` typed by the learner.

| Field | Notes |
| --- | --- |
| `protocol` | The contract spoken by the portal. Only `learner-sync/1` is implemented; any other value makes `push` refuse while naming what is expected. |
| `api` | Root of the API, in `https`. Paths come from the protocol. |
| `issuer` | The OIDC issuer, in `https`. It identifies the portal and names the local session file. Distinct from `oauth_domain`. |
| `oauth_domain` | Root of the OAuth endpoints (`/oauth2/authorize`, `/oauth2/token`), in `https`. |
| `client_id` | Id of the **public** OAuth client dedicated to the CLI (PKCE, no secret). Not the site's own client. |
| `callback_url` | The `https` page where authorization returns when no loopback is possible; the learner pastes the code it shows. |
| `callback_port` | Fixed port of the loopback return address, when the provider allows one. |

Four public addresses and a public client id: that is why this block may live
in a versioned repository. The complete descriptions are in
[`schemas/meta.schema.json`](../schemas/meta.schema.json).

**What `portal_url` does not say.** It does not say dsoxlab sends anything: only
`sync`, a `login` and a `push` together do. It does not say the portal is reachable from the machine running dsoxlab,
nor that the browser runs there too: a learner in WSL, in a VM or behind SSH
reads a link and decides. And it does not say the portal is approved by anyone —
it is *declared by this catalogue*, which is how the CLI presents it.

A catalogue without the block keeps working, and nothing is displayed. Two
catalogues may declare two different portals; the engine carries no default
address and no domain of its own.

`https` only. The exception, for whoever is writing a portal: with
`DSOXLAB_PORTAL_LOCAL=1`, an `http` URL towards `localhost`, `127.0.0.1` or
`[::1]` is accepted — and nothing else, even with the variable set. That
decision belongs to the machine playing the lab, never to the catalogue.

**Nothing else belongs in `learning`**: no token, API key, cookie, authorization
header, client secret, webhook or command. A versioned repository is no place
for a secret, and a catalogue gives the engine no orders.

### `infra` (optional — required by `runtime: vm`)

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `provider` | no | string **or** list of strings | `kvm` | Providers packaged with the tool: `kvm`, `incus`, `outscale`. A list means the learner chooses. |
| `bootstrap` | no | string | | Playbook of the **catalogue's foundation**, played once at the end of `provision`, before any lab. See below. |
| `autostart` | no | boolean | `false` | Start the machines (kvm domains, incus instances) when the host boots. Only the YAML boolean `true` turns it on. Off by default since 0.9.5: before, every VM of every catalogue came back on each reboot of the host. The libvirt network always starts with the host. |
| `network` | no | string | — | Network the VMs join, dedicated to this repository. **Its length is bounded**, see below. |
| `cidr` | no | string | — | Subnet of that network. |
| `hosts` | no | list of mappings | `[]` | The VMs. See below. |
| `optional_hosts` | no | list of mappings | `[]` | VMs started only for the labs that name them. Since 0.9.0. See below. |
| `providers` | no | mapping | `{}` | Per-provider overrides, read by the matching Terraform module. Free-form values: each provider has its own variables. See below for the ones the packaged templates read. |

Provider resolution, first rule wins: `DSOXLAB_PROVIDER`, then the session
context set by `dsoxlab use --provider`, then a bare string or a single-item
list. Unresolved is not an error — only infrastructure commands require one.

#### How long `network` may be

The Linux kernel refuses a network interface name longer than **15 characters**
(`IFNAMSIZ` is 16, terminator included). Both local providers create such an
interface, and each derives its name differently:

| Provider | Bridge name | Room left for `network` |
| --- | --- | --- |
| `kvm` | `virbr-` + `network` with every `lab-` removed | **9 characters** after a `lab-` prefix, 9 in total without one |
| `incus` | `network`, verbatim | 15 characters |
| `outscale` | no interface on this machine | unbounded here |

A `bridge_name` under `infra.providers.<provider>` overrides the derivation, and
the limit then applies to that name instead.

This matters because the bridge name is **computed**: it appears nowhere in your
`meta.yml`. A too-long name used to fail during `terraform apply` — *after* the
base image had been downloaded — on `Numerical result out of range`, which names
neither the bridge, nor the limit, nor the field that produced it. Since 0.1.100,
`dsoxlab provision` refuses before doing any work and `dsoxlab doctor` reports it,
both naming the computed bridge and the length your network name must fit in.

### `infra.bootstrap` — the catalogue's foundation

Some catalogues need an expensive base before any lab means anything: a kubeadm
cluster, a populated database, a directory, an artifact registry. That base
belongs to the **catalogue**, not to any one lab.

```yaml
infra:
  provider: [kvm]
  network: lab-k8s
  cidr: 10.10.50.0/24
  bootstrap: bootstrap.yaml     # played once, at the end of provision
  hosts:
    - name: k8s-cp.lab
      distro: ubuntu24
```

The playbook is played **at the end of `provision`**, once the hosts answer, on
the inventory dsoxlab generates — so it targets `all` or `labenv`, never
`lab_target`, which belongs to a lab.

| Property | What it means for you |
| --- | --- |
| **played once** | the playbook **file**'s content is fingerprinted; while that fingerprint holds, `provision` does not replay it. A role or an `import_playbook` it pulls in changes nothing in the fingerprint, so `provision --bootstrap` is the way to replay after such a change |
| **replayed when it changes** | the only useful thing to do with a foundation that changed |
| **`provision --bootstrap`** | replays it on demand, for after a partial `destroy` |
| **must be idempotent** | it is replayed, so it must constate rather than reinstall |
| **a failure fails `provision`** | exit code `11`. The machines are up and are not usable: the labs assume this base |

**The restore point becomes the right one, for free.** `run` takes it just before
`setup.yaml`, therefore after the foundation. A lab `reset` now returns to a
healthy cluster rather than to a bare machine.

Declared and missing on disk? `validate-structure` says so, and `provision`
refuses to conclude. The path is relative to the repository root; an absolute path
or one containing `..` is refused — the contract describes a catalogue, it does
not name files on the machine.

### `infra.providers.<provider>`

Free-form, and passed to the Terraform module of that provider as-is. One key
is worth naming, because a fresh machine needs it:

| Field | Provider | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- | --- |
| `storage_pool` | `kvm` | no | string | `default` | libvirt pool the volumes are created in. |

The default is what a stock libvirt install does *not* always give you: on a
fresh Ubuntu 24.04, `virsh pool-list --all` is empty, and `provision` stops on a
raw `Pool Not Found` from Terraform. Two ways out, and both are supported:
create the `default` pool (`dsoxlab doctor` prints the four commands), or point
this key at a pool you already own. Never edit the packaged template.

```yaml
infra:
  provider: kvm
  providers:
    kvm:
      storage_pool: labs-pool
```

### `infra.hosts[]`

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `name` | **yes** | string | — | FQDN. Every `runtime.targets[].host` and every `roles` value of a lab must appear here. |
| `distro` | no | string | — | Drives the image and the cloud-init. Packaged today: `alma10`, `alma9`, `ubuntu26`, `ubuntu24`, `ubuntu22`, `debian13`, `debian12`. |
| `role` | no | string | — | Free-form, exposed as an Ansible host_var. |
| `ram_mb` | no | integer | `1024` | |
| `vcpu` | no | integer | `1` | |
| `disk_gb` | no | integer | `10` | |
| `extra_disk_gb` | no | integer | `0` | Second disk, for labs that need a real block device (partitioning, LVM, RAID). |
| `ip` | no | string | — | **Legacy.** Addresses come from the provider and are injected into the generated inventory. Do not declare them. |

### `infra.optional_hosts[]`: hosts a few labs need

Some labs need machines the rest of the catalogue never uses: three control
planes behind a load balancer for a high-availability lab, for example. Adding
them to `hosts` would make every learner run them, and would push the catalogue
past the memory of a modest workstation for the sake of two labs.

`optional_hosts` declares them once, with the **same fields** as `hosts`:

```yaml
infra:
  hosts:
    - name: k8s-cp.lab
      distro: ubuntu24
  optional_hosts:
    - name: k8s-cp2.lab
      distro: ubuntu24
      ram_mb: 2560
      vcpu: 2
    - name: k8s-lb.lab
      distro: ubuntu24
      ram_mb: 512
```

A lab uses one by naming it, as it names any host: in `runtime.targets[].host`
or in `roles`. Nothing else is declared in the `lab.yaml`.

| Moment | What happens to an optional host |
| --- | --- |
| `provision` (no `--host`) | not started; one already running is kept |
| `run` / `start` of a lab that names it | started if it does not answer yet, then the catalogue's foundation is played on it |
| `clean`, `reset` | kept: rebuilding several machines on every try costs minutes |
| `destroy --optional-hosts` | removed, and only it: the common hosts and their foundation stay |
| `destroy` | removed with everything else |
| `doctor` alone | not counted in the catalogue's memory; `start <lab>` counts it when that lab needs it |

**Addresses do not move.** A host's address derives from its position in the
full list, common hosts first, then optional ones. Declaring an optional host
therefore never shifts a common machine, and starting one optional host without
its neighbour never shifts either of them.

`hosts` and `optional_hosts` share one namespace: `validate-structure` refuses
a name declared twice (`hote_en_double`).

### `sections[]` (optional)

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `id` | **yes** | string | Slug of the section. |
| `title` | no | string | Shown as the bloc name. |
| `description` | no | string | One short line. |
| `labs` | no | list of strings | Paths relative to `<repo>/labs/`, in teaching order. |

`sections` orders and names the blocs. It never decides whether a lab exists:
that is settled by the presence of `labs/**/lab.yaml`, and the match is on the
path, never on the lab id.

### `meta.<lang>.yml`

A `meta.fr.yml` next to `meta.yml` overrides `repo.title`, `repo.description`,
`sections[].title` and `sections[].description` for that language, **and
nothing else**. Any other key in it is ignored — including `labs`: the teaching
order lives in `meta.yml` and is never translated.

Sections are matched by **`id`**, never by position: a section inserted at the
top of `meta.yml` would otherwise shift every translation below it, silently.

```yaml
# meta.yml — the base file is English, as everywhere in the contract
sections:
  - id: getting-started
    title: Discover the tool
```

```yaml
# meta.fr.yml
sections:
  - id: getting-started
    title: Découvrir l'outil
```

This is the same per-file convention as `lab.<lang>.yaml` and
`course.<lang>.yaml`. A per-field language suffix (`title_en:`) is **not** part
of the contract and is ignored: `dsoxlab validate-structure` reports it.

---

## `lab.yaml` — one per lab

### Root

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `id` | **yes** | string | — | Unique in the repository. The CLI key. |
| `title` | **yes** | string | — | English title. |
| `level` | **yes** | string | — | Free-form, never validated against a list. |
| `skills` | **yes** | list of strings | — | Must not be empty. |
| `distros` | **yes** | list of strings | — | Must not be empty. |
| `doc_url` | **yes** | string | — | `http(s)` only, and re-checked when displayed: see [the URL policy](./security.md). The English lesson; `lab.<lang>.yaml` may give the same lesson in its language. |
| `section` | no | string | `repo.category` | Declared, it is **always** kept — including when the value happens to name a technical domain. |
| `description` | no | string | `""` | |
| `track` | no | list of strings | `[]` | |
| `difficulty` | no | string | `beginner` | Never validated, only displayed. |
| `estimated_time` | no | string | `30m` | Only displayed. |
| `certification_tags` | no | list of strings | `[]` | Free-form: the tool stays domain-agnostic. |
| `lab_type` | no | enum | `lab` | `lab`, `challenge`, `capstone` or `validation`. The first three assume a learner doing the work; the fourth does not — see below. |
| `exam_passing_score` | no | integer | `0` | Pass mark of a mock exam, as a **percentage** of the lab scale. See below. |
| `prerequisites` | no | list of strings | `[]` | Ids of labs this one assumes already played. Written for capstones. See below. |
| `transfer_of` | no | string | absent | Id of the lab of the same catalog this lab is a transfer variant of. See below. |
| `criteria` | no | list of mappings | `[]` | Names the criteria of the lab: `{id, tests, label}`. See below. |
| `feedback` | no | enum | by `lab_type` | What `check` shows of a failed criterion: `full`, `first-line` or `verdict`. See below. |
| `status` | no | enum | `published` | `published` or `draft`. A draft is pushed but not offered to learners. See below. |
| `bloc` | no | integer | derived | Normally **not written**: derived from `meta.yml` `sections[].labs[]`. |
| `bloc_order` | no | integer | derived | Same remark. |
| `runtime` | no | mapping | shell defaults | See below. |
| `validation` | no | mapping | see below | Purely declarative. |

`id`, `title` and `level` are required by the **parser**: without them the file
is not a lab at all. `skills`, `distros` and `doc_url` are required by
`dsoxlab validate-structure`: the file parses without them, but the lab is not
publishable.

### `criteria` and `feedback`

Without `criteria`, every test function is its own criterion, identified by
its pytest id without the file path (`test_pair[2]`). Declare criteria to give
them a stable name and a label, and to group several tests under one id:

```yaml
criteria:
  - id: ssh-hardened
    label: SSH is hardened            # English; lab.fr.yaml overrides it
    tests: [test_root_login_off, test_password_auth_off]
feedback: first-line
```

`id` matches `[\w.:\[\]-]{1,128}` and is what the evidence export carries.
`tests` lists **test function names** (no path, no parametrized case) of
`challenge/tests/`; a test belongs to at most one criterion. A criterion
grouping several tests is *satisfied* only if all of them are, *unsatisfied* as
soon as one is, *not evaluated* if one was blocked and none failed, and
*skipped* otherwise (all skipped, or satisfied and skipped mixed). A declared
criterion none of whose tests ran does not appear. Labels are matched by `id`
in `lab.<lang>.yaml` (`criteria: [{id, label, lessons}]`), on the model of
`title` and `description`.

`feedback` sets what `check` shows of a failed criterion, and what the export
carries as `criteria[].observation`:

| Value | `check` shows | `observation` |
| --- | --- | --- |
| `full` | the author's full message, exactly as before | first line, 280 characters at most |
| `first-line` | criterion label, verdict, and **only the first line** of the author's message | first line, 280 characters at most |
| `verdict` | criterion label and verdict, no message | `null` |

Default when `feedback` is absent: `lab` = `full`; `challenge` = `first-line`;
`capstone`, and any lab with an `exam_passing_score` = `verdict`. A criterion
that could not be evaluated (fixture error, collection error) is shown as such,
*not evaluated: check impossible*, never as unsatisfied. When the lab is no
longer in the catalog, the export applies `verdict`.

**An exam gives nothing.** On a lab in `verdict`, `dsoxlab -v check` does not
show the raw pytest output either: only the verdict per criterion, and a line
saying the detail is not available for an exam. In `check --json`, `output` is
the empty string and `output_withheld` is `true`; the counters, `failed_checks`
and `criteria` (with an `observation` of `null`) remain. On a lab in `full` or
`first-line`, `-v` and `output` keep carrying the raw output. The only way to
open an exam is for its author to declare `feedback: first-line` explicitly.

**A declared `feedback` follows the lab type.** `validate-structure` refuses
`first-line` or `verdict` on a `lab`, which teaches and shows everything
(`metadata_feedback_lab_guide`), and `full` on a `challenge` or a `capstone`,
which assesses (`metadata_feedback_epreuve_ouverte`). The engine still applies
the declared value: this is a catalog check, not a refusal to load.

**`criteria[].lessons`.** Each declared criterion may carry `lessons`, one to
five URLs of lessons of the site where to review it, in the format of `doc_url`
(`http` or `https`, an `#anchor` is allowed). `lab.yaml` carries the English
URLs, and `lab.<lang>.yaml` may give, per criterion `id`, the URLs of the same
lessons in its language (0.9.3). `validate-structure` checks the form, refuses
duplicates, an empty list and more than five, and makes no network request. The
engine **never shows** them in `check` (an exam gives nothing) and **never
exports** them: the site reads them in the catalog to say, once a result is
sent, which lessons to review.

### `exam_passing_score`

### `lab_type: validation` — a lab that defends a guide

The first three kinds differ in scope; `validation` differs in **nature**. It
is not an exercise: it is a set of assertions that defends the facts published
in a guide. A red test there means the guide needs refreshing, not that a
learner got something wrong.

Everything that measures a person therefore loses its object, and dsoxlab stops
applying it:

| What | On a `validation` lab |
| --- | --- |
| `check` | **unchanged** — running the tests is the whole point |
| the score | not computed into a grade, and **nothing is written** to `<catalog>/.dsoxlab.db` |
| `scores`, `progress`, `next` | ignore it; `next` never proposes it |
| `hint` | says there is nothing to find, instead of charging a hint against a grade that does not exist |
| `validate-structure` | stops requiring the scale to add up, which only makes sense for a graded exercise |
| `run` | **unchanged** — a `vm` lab still needs its machine, a `shell` lab still needs its work directory |

The value is carried by the **lab**, not by the repository, and that is
deliberate: a catalog can perfectly well hold an infrastructure stack and, next
to it, two suites of assertions. A repository-level flag would force one answer
for the whole.
### `prerequisites` — what a capstone assumes, which `doc_url` cannot say

A lab carries a single `doc_url`: the lesson it proves. That is exactly right
for a micro-lab — one skill, one lesson, a pairing you can verify.

A **capstone** does not fit that mould. It crosses several subjects and can
only name one, so the field is honestly filled and still **under-announces what
the lab covers**: a reader concludes the CKA capstone is about troubleshooting,
when it also requires fixing a CPU request, matching a volume and exposing a
Service.

```yaml
lab_type: capstone
prerequisites:
  - cka-node-affinity
  - cka-pv-pvc-storageclass
  - cka-troubleshoot-networking
```

A list of several `doc_url` would answer half the question — "this lab proves
these seven lessons", which is true and not very useful. Prerequisites say the
**order**, which is the real information: a catalog can show a capstone's true
coverage without a human retyping it, and a site consuming the catalog can
offer it at the end of a chapter instead of burying it in a list.

Each id must name a lab of the same catalog, and `validate-structure` checks
it: a prerequisite pointing at nothing breaks no test and fails no run — it
simply shows an order that leads nowhere, which is the kind of mistake an
author never finds. A lab naming itself is reported too.

### `transfer_of`: a variant that tests transfer, with its own results

A learner who succeeds at a lab has shown they can follow it. Showing they can
do the same thing elsewhere takes another exercise: same capability, but the
context, a constraint or the diagnosis changed. `transfer_of` declares that
relation, from the variant to the lab it varies:

```yaml
id: reverse-proxy-variante-tls
title: Publish the service behind TLS, with another backend
lab_type: lab
transfer_of: reverse-proxy-publier-un-service
```

The value is the id of **another lab of the same catalog**. A variant is an
ordinary lab (`lab`, `challenge` or `capstone`): there is no new `lab_type`, and
no free-text note, since the goal reads in the title and the description of the
variant.

`validate-structure` refuses a value that is not an identifier
(`content_transfer_invalid_id`), a target that names no lab of the catalog
(`content_transfer_unknown`), a lab that targets itself
(`content_transfer_self`), a target that is itself a variant
(`content_transfer_chain`: a family is one original lab and its variants, never a
chain), and a `validation` lab on either side (`content_transfer_validation`).

The engine decides nothing else. A variant keeps **its own id and its own
results**: the database, the export, the push and the score are unchanged, and
the relation never turns a guided lab into proof. Reading the relation is for the
site that consumes the catalog: `dsoxlab show <lab> --json` and
`dsoxlab list-labs --json` expose it as `transfer_of` (`null` when absent), and
`show` prints "Transfer variant of: <id>".

A `lab_type: capstone` is a mock exam, and an exam without a pass mark is not
one. Declare the bar, and dsoxlab renders a verdict:

```yaml
lab_type: capstone
exam_passing_score: 70   # per cent of the lab scale
```

| Where | What you get |
| --- | --- |
| `dsoxlab show` | The pass mark, before the learner starts. |
| `dsoxlab submit` | `Exam passed` or `Exam failed`, with the percentage and the bar. |
| `dsoxlab scores` | A **Verdict** column, on catalogs that have at least one exam. |

It is a **percentage**, not a number of points. The scale of a lab is the
`points` of its `challenge/hints.yaml` (100 by default, but free), so an
absolute threshold would mean something different from one lab to the next.

The comparison is exact: `score × 100 ≥ passing_score × scale`. A run worth
69.5 % of the scale fails a 70 % bar. A pass mark is not rounded in the
candidate's favour.

Left out, or set to `0`, the lab is not an exam and no verdict is ever
rendered — which is the case of every lab that is not a capstone or a drill.
`dsoxlab validate-structure` refuses a value outside `1..100`.

### `status`: a draft lab, pushed but not offered (0.9.3)

A lab in progress can live on the default branch without being shown to
learners. Declare it:

```yaml
status: draft     # published (default) | draft
```

Left out, the lab is `published`: no existing catalog changes. What `draft`
changes, command by command:

| Command | On a `draft` lab |
| --- | --- |
| `list-labs` | Not listed. `list-labs --drafts` lists it, marked "draft". `--json` carries `status` for every lab. |
| `next`, `start` without an id | Never suggested, never counted as remaining. |
| `course` | Refused, unless `course <id> --drafts`: its author reads it that way. |
| `progress` | Not counted, in the table or in `--json`. |
| `export`, `push` | Its attempts are left out. `export --lab <id>` refuses it, like a `validation` lab. The attempts stay in the local database. |
| `run`, `check`, `submit`, `show` | Work as usual when the lab is named by its id, with a line saying it is a draft (on stderr under `--json`). |
| `scores` | Unchanged: it is the local history of what was played on this machine, and nothing leaves it. |
| `validate-structure` | Validates it like any other lab. |

An unknown value follows the policy of `feedback`: the parser keeps it,
`validate-structure` flags it (`metadata`), and the lab behaves as
`published`. A typo on `draft` therefore publishes the lab, and the catalog CI
says so.

A **catalog** can be a draft too, in the manifest packaged with dsoxlab
(`src/dsoxlab/templates/catalogues.yml`): an entry with `draft: true` is not
offered by `catalog list` (unless `--drafts`) nor by the welcome screen, and
`catalog add <url>` or `catalog add <id>` still installs it. The README table
leaves it out, and `scripts/gen-catalogues.py` refuses an entry **without**
`draft` that publishes no lab.

### `runtime`

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `type` | no | enum | `shell` | `shell`, `vm`, and the backward-compatible aliases `kvm` and `incus`. Write `vm` in new labs. |
| `targets` | for `vm` | list of mappings | `[]` | Must not be empty for `vm`. |
| `default` | no | string | — | Must match one `targets[].name`. |
| `snapshot_required` | no | boolean | `false` | Binding, not informational. See below. |
| `session` | no | enum | `target` | `target` = SSH session on the host; `local` = local subshell. Only meaningful for `vm`. |
| `workdir` | for `shell` | string | `challenge/work` | Must not be empty for `shell`. Ignored for `vm`. |
| `fixtures` | no | list of strings | `[]` | Paths relative to `<lab>/fixtures/`, preserved under `workdir`. |
| `services` | no | list of mappings | `[]` | Containers the lab needs while it runs. |
| `topology` | no | string | `local` | **Deprecated.** Nothing reads it any more. |

A fixture **not listed** is **not copied**, even if it sits in `fixtures/`. An
absolute path, or one containing `..`, is refused: a fixture never writes
outside the workdir.

#### `runtime.snapshot_required`

This field **binds the tool**. Declaring `true` changes three commands:

| Command | With `snapshot_required: true` |
| --- | --- |
| `run` | Takes a checkpoint **before** `setup.yaml`, and **fails** if it cannot. The lab does not start without the safety net it asks for. |
| `reset` | Rolls the machine back to the checkpoint instead of replaying `cleanup.yaml`, then replays `setup.yaml`. |
| `clean` | Drops the checkpoint, and the overlay file it created with it. |

A lab that can live without a safety net declares `false`, which is the
default and what every lab in every catalogue declares today.

**What a dsoxlab checkpoint captures — and what it does not.** On the `kvm`
provider it is an **external disk snapshot** (`virsh snapshot-create-as
--disk-only --atomic`), never an internal one: the packaged Terraform template
boots its machines in UEFI, and libvirt refuses internal snapshots on pflash
firmware. Three consequences the contract states rather than leaves to be
discovered:

- **the disk is captured, the memory is not.** Rolling back reboots the
  machine from a consistent disk state; it does not put it back in the second
  before. For a lab that is the right trade-off, but a lab whose exercise
  depends on a running process must replay it, not expect it back;
- **a checkpoint creates an overlay file** next to the disk. `clean` and
  `destroy` remove it; nothing else does, so a lab that takes a checkpoint and
  is never cleaned leaves one behind until the infrastructure is destroyed;
- **rolling back is not `virsh snapshot-revert`.** dsoxlab stops the machine,
  empties the overlay and restarts it. The checkpoint survives, so it can be
  used again; but it must still be the disk's top layer, and dsoxlab refuses to
  roll back when it is not, rather than dropping the wrong file.

#### `runtime.targets[]`

| Field | Required | Type | Notes |
| --- | --- | --- | --- |
| `name` | **yes** | string | Short CLI id, passed to `--target`. |
| `host` | **yes** | string | FQDN, must appear in `meta.yml` `infra.hosts[].name`. |
| `label_en` | no | string | |
| `label_fr` | no | string | |
| `roles` | no | mapping | Extra hosts by role. Each role becomes the Ansible group `lab_<role>`. |

#### `runtime.services[]`

Which command does what with these containers — decided by the engine, never by
the lab:

| Command | What it does with the services |
| --- | --- |
| `run`, `check` | **start** them (a container already up is reused), wait for `ready_tcp` **and** `ready_exec`, then replay `post_start` |
| `reset` | **stops then recreates** them, before replaying the setup: a lab reset starts from the same state as a first `run`, services included |
| `clean` | **stops** them |

`reset` left them alone until 0.8.1, although it describes itself as "clean +
start": on a lab with services, you restarted from a database you had populated
on the previous round, and the starting state was not reproducible.

| Field | Required | Type | Default | Notes |
| --- | --- | --- | --- | --- |
| `name` | **yes** | string | — | Unique in the lab. Also the **hostname** other services reach it by. |
| `image` | **yes** | string | — | Image, tag included. dsoxlab launches exactly what you declare. |
| `ports` | no | list of strings | `[]` | Docker `-p` mappings, `host:container`. |
| `run_args` | no | list of strings | `[]` | Raw extra `docker run` flags. |
| `env` | no | mapping | `{}` | `-e NAME=value`. |
| `ready_tcp` | no | integer | `0` | **Host** port to wait on. On a published port this alone lies: Docker's proxy accepts before the service listens. |
| `ready_exec` | no | string or argv | `[]` | Probe run **inside** the container, retried until it succeeds. The only trustworthy readiness signal. |
| `ready_timeout` | no | integer | `90` | Seconds, for both probes. |
| `post_start` | no | list of strings or argv | `[]` | Commands run inside the container once ready. **Replayed on every start**, so they must be idempotent. |
| `spawns` | no | list of strings | `[]` | Name fragments of the containers this service launches **itself**, when it is handed the Docker socket. Each one goes straight to `docker ps --filter name=`, so a substring and not a glob. dsoxlab removes them when it (re)creates the service container and on `clean`, never when it reuses a running one, since what the service has spawned since is then the learner's work in progress. Containers named `dsoxlab-…` are always spared. A name fragment stays a name fragment: two instances of the same product running side by side, on two projects, will step on each other. |

### `validation`

| Field | Required | Type | Default |
| --- | --- | --- | --- |
| `functional` | no | boolean | `true` |
| `security` | no | boolean | `false` |
| `persistence_after_reboot` | no | boolean | `false` |

Purely declarative. dsoxlab never reads this block to decide anything: the tests
are what prove.

### `lab.<lang>.yaml`

A `lab.fr.yaml` next to `lab.yaml` overrides `title`, `description`,
`doc_url`, and the `label` and `lessons` of each criterion (matched by `id`) for
that language, **and nothing else**. Any other key in it is ignored, and
`validate-structure` says so. An `id` is tolerated there without being read: it
names the lab for whoever opens the file.

`lab.yaml` carries the English values, English being the tool's default
language. A lesson exists in each language of the site at a URL that cannot be
derived from the other, hence `doc_url` and `lessons` in the translation
(0.9.3): `guide`, `show` and `list-labs --json` give the URL of the session's
language. `validate-structure` checks the form of every URL a translation
substitutes, and `--check-urls` queries it.

---

## Enumerated values in v1

| Field | Values |
| --- | --- |
| `lab_type` | `lab`, `challenge`, `capstone`, `validation` |
| `status` | `published`, `draft` |
| `runtime.type` | `shell`, `vm`, `kvm`, `incus` |
| `runtime.session` | `target`, `local` |
| `schema_version` | `1` |

Everything else is free-form on purpose: `level`, `difficulty`, `section`,
`skills`, `distros`, `track`, `certification_tags` and `repo.category` belong to
the catalog, not to the engine. A closed list there would make dsoxlab know
about a technical domain, which it must not.

---

## What version 1 guarantees, and what would break it

**Stable.** Every field above keeps its name, its type and its meaning for the
whole life of v1. A file valid under v1 stays readable by every dsoxlab that
claims to support v1.

**Allowed without changing the version:**

- adding an **optional** field. An older dsoxlab ignores it, exactly as it
  already ignores any unknown key;
- adding a value to an enumerated list, when the value is optional to use;
- relaxing a constraint (a field that becomes optional).

**Requires a version 2:**

- removing a field, or renaming one;
- making an optional field required;
- changing the type or the meaning of an existing field;
- removing a value from an enumerated list;
- changing a default.

Unknown keys are **ignored by the parser**, **rejected by the JSON Schemas**
(`additionalProperties: false`), and **reported by `dsoxlab
validate-structure`**. That combination is on purpose, and each part answers a
different need:

- the **engine** stays tolerant, so a v1 tool survives a v1.1 catalog. That
  will not change: it is what makes the version scheme work at all;
- your **editor** underlines `skils:` as you type it;
- `validate-structure` fails on it, because tolerated is not the same as
  intended. Four keys written in good faith lived in the real catalogs and were
  read by nobody, including an `exam_passing_score` in eleven exam labs: their
  author believed they were setting a pass mark, and nothing set one. At the
  root of a `lab.yaml`, an unknown key is a typo or a disappointed expectation,
  almost never a deliberate extension.

The check covers `meta.yml`, `lab.yaml` and their translation files, and it
descends into every block the contract describes. It does **not** descend into
the free-form mappings — `runtime.targets[].roles`,
`runtime.services[].env`, `infra.providers.<provider>` — whose keys belong to
the catalog.

If a schema or `validate-structure` flags a key you believe in, the key is not
in the contract — check this page.

---

## Migration path to a future v2

None exists today: `1` is the only version dsoxlab reads, and no catalog
declares the field. Here is the path it will take, stated now so it is not
improvised later.

1. **A v2 is announced in the CHANGELOG** with the exact list of what changed,
   before any tool enforces it.
2. **The tool learns v2 before catalogs use it.** A dsoxlab that reads v2 keeps
   reading v1 files unchanged. Both versions coexist for at least one minor
   release.
3. **You upgrade the tool first**, then the catalog: `uv tool upgrade dsoxlab`.
   That order is not a preference. A v2 file read by a v1 tool is left out; a v1
   file read by a v2 tool still works.
4. **You migrate file by file.** `schema_version` is per file, not per
   repository: a catalog can hold v1 and v2 labs at once. This is why a lab the
   tool cannot read is skipped rather than fatal — otherwise nobody could ever
   publish the first v2 lab without breaking every learner not yet upgraded.
5. **`dsoxlab validate-structure` is the command that helps.** It reads
   `schema_version` from disk, before discovery, so it reports every file that
   is behind or ahead in one pass — including the ones no other check can see.

---

## Using the schemas

### In your editor

Put this line at the top of the file. The YAML extension of VS Code, and any
editor running `yaml-language-server`, will then complete fields and underline
mistakes as you type.

In `lab.yaml`:

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json
id: my-lab
title: My lab
```

In `meta.yml`:

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/meta.schema.json
repo:
  id: my-training
  category: my-domain
```

The comment is a YAML comment: dsoxlab ignores it, and so does every other
tool that does not look for it.

### In CI, without installing dsoxlab

The URLs are plain files, so any JSON Schema validator can fetch them. This is
the point of publishing them: a catalog repository can check its own YAML
without depending on the Python tool.

### Which URL to use

Two forms, and they answer different questions.

| Form | URL | Use it when |
| --- | --- | --- |
| Moving | `https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json` | You are authoring, and you want the schema to follow the contract as it evolves. This is the `$id` of the schema itself. |
| Pinned | `https://raw.githubusercontent.com/stephrobert/dsoxlab/v0.1.46/schemas/lab.schema.json` | You are in CI, and you want a result that does not change under you. Replace `v0.1.46` with the release you target. |

**Why `raw.githubusercontent.com` and not a domain of our own.** A schema URL
has one job: resolve, forever, to exactly the bytes it resolved to yesterday.
A tag on a public repository does that with no infrastructure to run, no
certificate to renew and no redirect to forget, and it is versioned by the
release itself — the tag that carries the code carries the schema that
describes it. A dedicated domain would add a service to keep alive for a file
that never changes, and a service that dies takes every author's editor with
it. The cost is a URL nobody would call pretty, and a dependency on GitHub
staying up, which the repository already has.

**Why `$id` points at `main` rather than at a tag.** `$id` is the identity of
the schema, not of a release. Re-stamping it on every tag would mean the same
schema had a different identity in each version, which is what `$id` exists to
prevent. Pinning belongs in the line you write in your file, where you can
choose it; identity belongs in the schema, where you cannot.
