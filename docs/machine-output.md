# The machine output

**Audience:** you are writing something that *reads* dsoxlab — an editor
extension, a dashboard, a CI step, a grading script. This page is the contract
you may build on, and the only part of the output that is meant to be parsed.

**Language:** [English](./machine-output.md) · [Français](./machine-output.fr.md)

Everything else dsoxlab prints is for eyes: Rich tables whose width follows the
terminal, colours, progress bars. It is *made* to move. `--json` gives you a
document instead, and this page says what is in it.

---

## Three rules

**1. Standard output carries the document, and nothing else.** In `--json` mode
the context banner, the tips and the update notice all go to standard error. So
`json.loads(stdout)` works without stripping anything, and that is exactly how
the test suite asserts it — a message slipped in front of the document, or a
progress bar left behind it, makes it raise.

**2. Every document carries a `schema`.** It is the first field, and it tells a
consumer whether it speaks the same language before reading the rest. The
current value is **1**.

**3. A verdict is read from a key and a state, never from a label.** Checks and
issues carry a stable identifier (`key`) and, where there is a verdict, a state
token (`ok`, `failed`, `choice_required`). The translated label sits *beside*
them, for display. No integration should ever have to parse English or French
to know whether something is green or red.

And one consequence worth stating on its own: **`--json` changes the shape of
the output, never the verdict nor the exit code.** `check` on a failing lab
exits 1 with or without it; `validate-structure` exits 1 as soon as one lab
fails; `doctor` exits 0 either way and puts its verdict in `ok`
(it is `--strict`, not `--json`, that turns it into an exit code). On a *hard*
error — an unknown lab id, an unreadable `meta.yml` — standard output stays
empty, the reason goes to standard error, and the exit code is unchanged. Read
the exit code first.

Which is why the codes have a page of their own: **[exit codes](./exit-codes.md)**
gives the whole table, with what each one means *and* the gesture it calls for —
`7` gets retried, `9` gets repaired, `10` gets measured again.

---

## The commands that take `--json`

| Command | Document | Exit codes |
| --- | --- | --- |
| `dsoxlab list-labs` | the catalog | 0 |
| `dsoxlab show <id>` | one lab and its runtime status | 0, or 1 if the id is unknown (no document) |
| `dsoxlab progress` | the catalog plus a progression summary | 0 |
| `dsoxlab next` | the suggested lab and what remains | 0, or 1 with no active context (no document) |
| `dsoxlab scores` | the score history and exam verdicts | 0 |
| `dsoxlab check <id>` | the test result and the score | 0, or 1 when the lab fails (document still printed) |
| `dsoxlab status [<id>]` | the state of the active or named lab | 0, or 1 if the id is unknown (no document) |
| `dsoxlab infra status` | SSH reachability of the declared hosts | 0, or 1 when a declared host does not answer (document still printed) |
| `dsoxlab doctor` | the environment diagnosis | 0, always — the verdict is in `ok`. With `--strict`, 9 (a required check fails) or 10 (a required check could not be measured) |
| `dsoxlab validate-structure` | every contract issue found | 0, or 1 as soon as one lab fails (document still printed) |
| `dsoxlab push` | portal receipt (or offline dry-run summary) | 0, or 1 on error (no document) |
| `dsoxlab support` | the anonymised diagnostic report | 0 |

`doctor --json --fix` is refused, and says so on standard error: the remediation
commands write to standard output, which would leave the document unreadable.
Read the diagnosis first, act on it second.

---

## `push --json`

Only an explicit push sends the selected catalog's evidence. The response is
a receipt, not a local import of remote progress. On success, schema 1
contains `dry_run: false`, `added`, `duplicates`, `excluded` (reason to
count), `revision`, `replayed`, `total`, `degraded`, and `written`.
`written: false` means the remote store already contained the merged evidence.
`total` is the remote store total, not the number of local labs passed.
`push --dry-run --json` instead returns `dry_run: true`, `eligible` and
`excluded`. It performs no portal request and requires no session.
`push --history --json` returns `schema: 1` and `syncs`, the latest sends kept
in `~/.local/state/dsoxlab/<repo-id>/envois.jsonl` (counters, date, portal host and
error code only), newest first. It reads that file and contacts no portal.
Neither format contains a token, evidence payload or identity. On error read
the exit code and stderr; never assume delivery was confirmed.

## The lab object

Five documents (`list-labs`, `show`, `progress`, `next` and `check`) embed the
same lab object. It is described once here.

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | the lab identifier, unique in the catalog, and the key every command takes |
| `title` | string | display title, in the catalog language |
| `section` | string | the section it belongs to, defaulting to `repo.category` |
| `bloc` | int or null | the teaching block, derived from the position in `meta.yml` |
| `bloc_order` | int or null | the rank inside that block — `next` follows this order |
| `level` | string | free-form level (`l1`, `rhcsa`, …) |
| `type` | string | `lab`, `challenge`, `capstone` or `validation` |
| `status` | string | `published` or `draft` (0.9.3), as the `lab.yaml` declares it. A draft only appears under `list-labs --drafts`, or when named (`show`, `check`); `progress` and `next` never carry one. An unknown value is passed through, like `type` |
| `exam_passing_score` | int or null | pass mark, as a percentage of the scale. `null` on an ordinary lab |
| `difficulty` | string or null | free-form, never validated |
| `estimated_time` | string or null | free-form, e.g. `"30m"` |
| `skills` | array of strings | never empty; the validator requires it |
| `distros` | array of strings | never empty; same |
| `prerequisites` | array of strings | lab ids this one assumes already played — empty for most labs, meaningful on a capstone, which crosses several lessons and can only name one in `doc_url` |
| `transfer_of` | string or null | the id of the lab this one is a transfer variant of, `null` on every other lab. A variant keeps its own id and its own results; the relation changes nothing in scores or export |
| `doc_url` | string | the online guide, `http` or `https` |
| `path` | string | **absolute** path of the lab directory, so an editor can open its files |
| `runtime.type` | string | `shell` or `vm` |
| `runtime.session` | string | `target` or `local` |
| `runtime.target` | string or null | the resolved target host, `null` on a `shell` lab |
| `runtime.workdir` | string | working directory, relative to `path` |
| `best_score` | object or null | `{"points": int, "max": int}`, or `null` when the lab was **never attempted** |

`best_score: null` is not a zero. A lab that has never been played and a lab
played and failed are different states, and an interface that merges them tells
the learner something false.

---

## `list-labs`

```json
{
  "schema": 1,
  "labs": [ { "id": "l1-first-terminal", "…": "…" } ],
  "count": 20
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `labs` | array of lab objects | filtered by the options and by the active context |
| `count` | int | the size of `labs`, so a consumer need not compute it |

## `show`

```json
{
  "schema": 1,
  "lab": { "id": "l1-first-terminal", "…": "…" },
  "status": "ready"
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `lab` | lab object | including its `best_score` |
| `status` | string or null | `ready`, `stopped`, or `null` when the runtime cannot answer |

`status` is a token, not a sentence: it does not follow the display language.

## `progress`

```json
{
  "schema": 1,
  "labs": [ { "…": "…" } ],
  "summary": { "total": 84, "attempted": 12, "points": 940, "max_points": 1200 }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `labs` | array of lab objects | sorted by `bloc`, then `bloc_order`, then `id` |
| `summary.total` | int | labs in scope |
| `summary.attempted` | int | labs with at least one recorded result |
| `summary.points` | int | points obtained, summed over the attempted labs only |
| `summary.max_points` | int | the scale of those same labs |

## `next`

```json
{
  "schema": 1,
  "context": { "section": "l1", "level": null },
  "next": { "id": "l1-first-terminal", "…": "…" },
  "all_done": false,
  "remaining": 12
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `context.section` | string | the active section — `next` needs one, and exits 1 without |
| `context.level` | string or null | the active level, when one is set |
| `next` | lab object or null | the first lab with no recorded result, in teaching order |
| `all_done` | bool | true only when the section holds labs and every one has a result |
| `remaining` | int | labs with no recorded result at all |

`all_done` and `next: null` are not the same statement: an empty section also
yields `next: null`, and a consumer that congratulated the learner on it would
be celebrating a course that never started.

## `scores`

```json
{
  "schema": 1,
  "results": [
    {
      "lab_id": "aws-provider-aws-first-ec2",
      "section": "aws",
      "score": 100,
      "max_score": 100,
      "passed_tests": 11,
      "total_tests": 11,
      "hints_used": 0,
      "validated_at": "2026-08-13T13:30:12.831759+00:00",
      "exam": null
    }
  ],
  "count": 1
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `results` | array | most recent first, capped by `--top` |
| `results[].score` / `max_score` | int | the recorded mark and its scale |
| `results[].passed_tests` / `total_tests` | int | what pytest reported |
| `results[].hints_used` | int | hints taken, which is what lowered the score |
| `results[].validated_at` | string | ISO 8601, UTC |
| `results[].exam` | object or null | `null` on an ordinary lab; otherwise `{"passing_score", "percentage", "passed"}` |

`exam: null` means *not an exam*, and it is deliberately not `false`: an
ordinary lab is not a failed exam. The comparison behind `passed` is done in
integers, never on a rounded percentage — a pass mark does not round in the
candidate's favour.

## `export`

`scores` is a **display**: it shows the most recent results, capped by `--top`
and by the database at fifty. `export` is a **document**: everything, in
chronological order, with nothing left for the reader to work out.

```json
{
  "schema": "dsoxlab-evidence-v1",
  "generated_at": "2026-09-28T09:03:07.929397+00:00",
  "producer": { "name": "dsoxlab", "version": "0.2.5" },
  "catalog": {
    "id": "linux-dsoxlab-training",
    "version": "ed1ee568c866f38a4ccee04b356902e32c38de6b"
  },
  "results": [
    {
      "catalog": "linux-dsoxlab-training",
      "lab_id": "l2-swap-management",
      "lab_type": "lab",
      "section": "l2",
      "validated": true,
      "score": 100,
      "max_score": 100,
      "passed_tests": 5,
      "total_tests": 5,
      "hints_used": 0,
      "attempted_at": "2026-09-14T08:12:44.102931+00:00",
      "exam": null
    }
  ],
  "count": 1
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `generated_at` | string | when the document was produced, ISO 8601, UTC |
| `producer.version` | string | the dsoxlab that produced it |
| `catalog.id` | string | the catalog's `repo.id`, or the directory name if `meta.yml` cannot be read |
| `catalog.version` | string or null | the catalog's revision — its git commit today, `null` outside a git repository. With it, a score earned on an earlier version of a lab can be told apart |
| `results[].catalog` | string | repeated on every line, so lines from several catalogs can be merged |
| `results[].lab_type` | string or null | `lab`, `challenge` or `capstone` — never `validation`, which the export excludes; `null` when the lab no longer exists in the catalog |
| `results[].validated` | bool | **the verdict, stated** — see below |
| `results[].attempted_at` | string | when the learner attempted the lab, ISO 8601, UTC |
| `results[].exam` | object or null | as in `scores` |
| `results[].failed_checks` / `blocking_failed` | array of strings | the checks that failed, and the subset that refuses an exam; empty on a line written before 0.7.0 |
| `results[].attempt_id` | string or null | a uuid4 generated for each recorded attempt, so that the same result received twice (by file, then by push) is recognised |
| `results[].lab_digest` | string or null | 16 hexadecimal characters: a SHA-256 of `lab.yaml`, `challenge/tests/**` (sorted, caches excluded) and `challenge/hints.yaml` when present. It does not depend on git |
| `results[].catalog_revision` | string or null | the catalog revision **at the time of the check**. `catalog.version` keeps its meaning: the revision when the document was produced |
| `results[].not_evaluated` | array of strings or null | the names of the **blocked** checks (a fixture error, phase `setup`, or a collection error), in the same format as `failed_checks`, of which it is a subset (a collection error, which has no test name, keeps its identifier): the score counts them as failures. A skipped test is not listed. At most 20 names |
| `results[].hints_seen` | array or null | the hints taken for this lab at that moment, as `{"index", "id", "criterion"}`: `index` is the 0-based position, `id` is the `id` read in `hints.yaml` (`null` if absent), `criterion` is `null` until a hint is tied to a criterion. `[]` means none were taken. At most 20 entries |
| `results[].criteria` | array or null | one entry per criterion: `{"id", "state", "phase", "mention", "observation"}` |
| `count` | int | the number of lines, which always equals `results.length` |

**Added in 0.8.0, by compatible extension.** `attempt_id`, `lab_digest`,
`catalog_revision`, `not_evaluated`, `hints_seen` and `criteria` were added to
each line. The schema name stays `dsoxlab-evidence-v1`, and no existing field
changes meaning. On a line written before 0.8.0, all six are `null`: **`null`
means unknown, never none**, while `[]` says that there really was nothing.

In `criteria`, `id` is the pytest test id **without its file path**, restricted
to letters, digits and `_ . : [ ] -` (at most 128 characters), so two failing
cases of the same parametrized test are two distinct criteria. `state` is
`satisfied`, `unsatisfied`, `not_evaluated` or `skipped`. A fixture error or a
collection error is *not evaluated*: the check was blocked, which is not a
failure of the learner. A skipped test (`skip`, `xfail`) is *skipped*: nothing
was blocked, it simply does not apply. `phase` is `setup`, `call`, `teardown` or `collect`. `mention` is
`teardown_error` when a test passed but its clean-up failed. `observation` is
the message **the lab's author wrote** in the assertion, or `null`: the text of
a technical exception, a test id with a path or a raw pytest output never
appears.

**`observation` carries only the FIRST line of that message, capped at 280
characters, and that holds on a `full` lab too.** The screen and the export do
not say the same thing: a guided lab shows the whole message, this document
keeps only its first line. That is deliberate, for two reasons. A proof states
*what was measured*; it is not course material, and a portal displaying a
hundred of them only needs the gist of each complaint. And an assertion message
can run twenty lines, command blocks included, which would inflate every row of
history without proving anything more. Only the `verdict` policy (an exam) sets
`observation` to `null`.

`criteria` is not truncated, since
cutting it would silently drop evidence; it is bounded by the number of tests
of the lab.

Four things this document says that `scores --json` left the reader to guess:

**`validated` is explicit.** A measured but failed attempt is recorded too —
that is deliberate, a failure is part of the history — and the database column
is nevertheless called `validated_at`. Consumers had to derive validation from
`passed_tests == total_tests`, a rule written nowhere. It is written once, in
the engine: all tests passed **and at least one test ran**. Without that second
half, a lab where nothing could run would be "validated" at 0 of 0.

**The catalog is named, on every line.** Lab ids are distinct across catalogs
today, but no contract guarantees it, and a consumer merging several cannot
rely on that.

**`lab_type` is joined in.** It decides whether a line reads as practice
(`lab`) or as proof (`challenge`, `capstone`). Joining it from the consumer's
own copy of the catalog works only while the versions match.

**Nothing is truncated.** A document that stops without saying so is worse than
a missing one, because whoever reads it believes they have everything.

**The schema is a name, not a number.** `"dsoxlab-evidence-v1"` rather than
`1`, and it is the only place in this project where that is so: this document
**leaves** dsoxlab. It lands in a browser, an LMS, a tracking tool, a file
someone opens three months later — places where `{"schema": 1}` does not say
what it is the first schema *of*. A portable document names itself.

**And it names no portal.** No domain, no site, no URL of any kind appears in
it. dsoxlab produces a proof; it does not decide who consumes it. That is the
condition for a trainer other than this catalog's author to use it at all — and
a test asserts it, rather than trusting us to remember.

Labs of `lab_type: validation` are excluded: they defend a published guide and
grade nobody, so they have no place among someone's proofs of practice. Since
0.3.0 they record nothing at all, but a database written earlier may hold some.

### One lab, one proof — `--lab`, `--out`

The link to a portal is the most direct way to hand a result over, and it is not
enough: a terminal that does not make URLs clickable, a browser on another
machine, an isolated environment, a trainer collecting proofs their own way, a
learner archiving their own. Three transports, then — link, file, copy-paste —
and **one format**, so that no consumer has to handle two of them to read the
same thing.

```bash
dsoxlab export --lab lvm-extend-persist              # the document, on stdout
dsoxlab export --lab lvm-extend-persist -o proof.json
dsoxlab export -o history.json                       # or the whole history
```

`--lab` yields the **last recorded attempt** for that lab — what happened, not
the best-looking result — in the same document, with `count: 1`. The envelope is
identical, and a test asserts it: whoever can read one can read the other.

| Situation | What happens |
| --- | --- |
| the lab is unknown | exit 1, the message says the lab, stdout stays empty |
| the lab was never attempted | exit 1, a **different** message: an unknown lab is looked up, a missing proof is earned |
| the lab is `lab_type: validation` | exit 1: it defends a guide and grades nobody, so it attests nothing |

`--out` writes the document to a file and leaves **standard output empty**, so a
caller that redirects it gets JSON and nothing else; the confirmation goes to
stderr. Three precautions, each for an accident seen elsewhere: nothing is
overwritten without `--force` (a proof replaced in silence is a proof lost), a
symbolic link is never followed (writing "into" a link writes somewhere you did
not name), and the write is atomic (a Ctrl-C leaves no JSON cut mid-brace, which
reads as a valid file until you parse it).

### If you consume these proofs

It is a **local result**, not a certificate. It attests that a test suite passed
on a machine at a moment; it says nothing about who was at the keyboard, about
the integrity of that machine, or about the file not having been edited
afterwards. A portal that treats it as an identity claim is building on sand.

So, on your side:

- **validate the schema** before reading anything, starting with the `schema`
  string;
- **impose a maximum size** before decoding — 32 KB is what one portal settled
  on for a URL fragment, 1 MB for a file;
- **reject unknown fields** if your policy calls for it (new fields are additive
  here, so this is a choice, not a requirement);
- **never interpret a value as HTML or as a command**: `catalog.id`, `lab_id`
  and `section` come from an untrusted catalog. Render them as text;
- **confirm with the user** rather than importing silently.

### Handing a result over — the link after `submit`

When a catalogue declares [a portal](./contract-v1.md#learning-optional), a
`submit` that was actually recorded ends with a link:

```text
✔ Submission recorded: 100/100 pts. All tests passed.

Portal declared by this catalog:
  formation.example.org

Nothing has been sent by dsoxlab. Open or copy this link to add the result:
https://formation.example.org/my-learning/#dsoxlab=eyJzY2hlbWEiOiJkc294…
```

**Nothing is sent by dsoxlab.** No browser is opened, no request is made, no name is
resolved — a test asserts each of those. That matters beyond principle: dsoxlab
runs in WSL, in VirtualBox, on a remote VM over SSH, on a cloud instance. The
browser is often not on the same machine, and the portal is often not reachable
from where the tool runs. A link that the learner carries works in every one of
those cases; a `localhost` bridge works in none of them.

| Choice | Why |
| --- | --- |
| a **fragment**, `#dsoxlab=…`, never `?dsoxlab=…` | a fragment stays in the browser: it is not sent in the HTTP request, so it appears in no server log, no reverse proxy, no CDN |
| **base64url without padding** | `+`, `/` and `=` do not survive a URL fragment unscathed |
| **no compression** | the proof is under a kilobyte (measured: 434 characters of JSON, 579 encoded). A decompressor at the far end would be an attack surface — a pathological payload expands to gigabytes — for nothing |
| the **same** Evidence v1 document, `count: 1` | one format; a consumer that reads the file reads the link |
| the **host printed separately** | what the eye reads of a 600-character URL is its beginning. Naming the host in the clear is what lets a learner see *where* the proof would go |

**After a failed attempt too.** The link is shown whether the lab passed or not:
a proof states what happened, and a portal can turn failures into a revision
queue. Showing only successes would manufacture a flattering history, and the
full export already carries failures.

If the declared portal does not pass [the portal policy](./security.md), **no
link is shown** — the reason is, without echoing the offending string — and
`dsoxlab export --lab <id> --out proof.json` remains the universal path. Same if
the payload ever exceeded 32 KB.

### If you receive that link

The fragment is yours to read, and the choice does not make you trusted: your
own JavaScript reads it. So the payload carries teaching data only, and on your
side:

1. read the fragment **before** anything that reports a page view, and clean the
   URL with `history.replaceState` — otherwise the full URL, proof included,
   leaves with your analytics;
2. check the encoded length **before decoding** (32 KB is a sane ceiling);
3. validate the schema, then ask the user to confirm. Nothing should be imported
   in silence;
4. render every value with `textContent`, never as HTML: `catalog.id`, `lab_id`
   and `section` come from a catalogue you do not control;
5. treat it as a **local result**, not a certificate: it says nothing about who
   was at the keyboard, nor that the payload was not edited on the way.

### What this document must never carry

A catalog is **untrusted input**: `dsoxlab catalog add <url>` clones an
arbitrary git repository — the rule and its consequences are stated once, in
[the security model](./security.md). And this document is made to leave the
machine. Those
two facts together set one rule: the proof carries teaching data only, built
from a **positive allowlist** — never by serialising an internal object and
removing a few keys afterwards, because the next field added to that object
would ship silently.

Never present, and pinned by tests that fail if they ever appear:

| Excluded | Why |
| --- | --- |
| absolute paths, `$HOME` | a path publishes a username, sometimes a surname, and a machine's layout |
| hostname, IP, MAC | the proof describes work, not a workstation |
| environment variables | an environment is a reservoir of secrets |
| raw pytest output | it contains paths, names, occasionally secrets. The document carries counters, never the text that produced them |
| provider, target, inventory, SSH | the fields that name machines and access to them |
| any learner identity | no name, no email, no account id — linking a proof to a person belongs to the portal, not to dsoxlab |

`catalog.path` was in an early draft of this document and was removed for this
reason: `id` and `version` identify the catalog, and the recipient has no use
for where it sits on disk.

**The catalog can describe its labs. It can never decide what dsoxlab
exports.** No template, no extra field, no callback, no header, no command.

One thing this puts on the consumer: `catalog.id`, `lab_id` and `section` come
**from that untrusted catalog**. They are teaching data, and they are still
attacker-controlled strings. Escape them before display, as you would any
external input.

### What `push` sends of an attempt

`dsoxlab push` does not send the export document: it reduces each line to the
model the portal keeps, and it never emits a line the portal would discard (a
single discarded line empties the whole store on reading). Since 0.8.0 a pushed
proof also carries, all additive and all `null` when unknown:

| Field | Meaning |
| --- | --- |
| `attempt_id` | the uuid4 of the attempt |
| `lab_digest` | the 16-hexadecimal digest of the lab as it was |
| `not_evaluated` | the blocked checks, 20 names at most |
| `hints_seen` | `{index, id, criterion}` per hint taken; `null` beyond 20 |
| `criteria` | **only `{id, state}`** per criterion (no observation, phase or mention); `null` beyond 40 criteria |

A malformed field becomes `null` and never causes a line to be refused. A list
that is too long is `null` rather than truncated, since a truncated list would
claim to be complete. When merging with the account, the key stays the triplet
catalog, lab, attempt date: a local line that carries an `attempt_id`
**replaces** the same attempt held without one (it is enriched, not added), never
the other way round, and two lines with the same `attempt_id` but different dates
remain two lines.

The portal keeps at most 1,500,000 raw bytes and 350,000 compressed bytes for the
proofs, measured on the payload where the store is an escaped string. Measured
that way: a typical line weighed about 630 bytes before 0.8.0 (about 2,380
attempts fit) and about 1,560 bytes with twelve criteria (about 960 attempts
fit); a line with every list at its maximum weighs about 7,700 bytes (about 190
attempts).

**Before refusing, `push` lightens what it sends**, from the oldest attempts to
the most recent and only as much as needed: `criteria` of the oldest line
becomes `null`, then if that is not enough its `hints_seen`, then its
`not_evaluated`, then the next line, until both limits hold. It never truncates a
list, never removes a line, never touches a v1 field (counters, `validated`,
`failed_checks`, `blocking_failed`), and never modifies the local database.
`push` says how many old attempts were sent without their detail. When merging,
the richest line wins for a given `attempt_id`: a lightened line never overwrites
a detail the account already holds, and a local line that has more detail
restores it. Pushing again therefore writes nothing. The floor is the v1 format
itself: about 2,380 attempts at 630 bytes. Beyond that, even fully lightened, `push`
refuses before sending and says which limit it is.

## `check`

```json
{
  "schema": 1,
  "lab": { "id": "premiers-pas", "…": "…" },
  "check": {
    "ok": true,
    "passed": 3,
    "total": 3,
    "score": 100,
    "max_score": 100,
    "output": "=== test session starts ===\n…"
  }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `check.ok` | bool | every test passed |
| `check.passed` / `total` | int | tests passed, tests run |
| `check.score` / `max_score` | int | the mark recorded in the catalog database |
| `check.recorded` | bool | whether a mark was actually measured and written: `false` when no test could run (`total` is 0), which is an absence of measurement and not a zero |
| `check.output` | string | pytest's raw output, where the detail of a failure lives. **Empty for a lab in `verdict`** (an exam): see `output_withheld` |
| `check.output_withheld` | bool | `true` when `output` was withheld because the lab's `feedback` policy is `verdict`; an empty `output` alone would read as "pytest wrote nothing" |
| `check.failed_checks` | array of strings | the names of the checks that failed, as in `export` |
| `check.criteria` | array or null | one entry per criterion, `{id, label, state, phase, mention, observation}`; `label` (0.13.9) is the author's label in the interface language, or the test's name when none is declared, and `export` does not carry it; `observation` follows the lab's `feedback` policy (`null` in `verdict`); `null` when unknown |

The command exits 1 when `ok` is false, and still prints the document.

## `status`

The state of the active lab, or of the one you name.

```json
{
  "schema": 1,
  "lab": "l2-swap-management",
  "state": "in_progress",
  "label": "in progress",
  "detail": "Work started in /path/challenge/work",
  "best_score": null,
  "max_score": null
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `lab` | string or null | the lab id; `null` when no lab is active |
| `state` | string or null | a **stable token**, see the table below |
| `label` | string | the same state, translated, for eyes |
| `detail` | string | what was observed, and the gesture that follows |
| `best_score` / `max_score` | integer or null | the best score obtained, if any |

| `state` | What it means |
| --- | --- |
| `not_started` | nothing is prepared for this lab |
| `ready` | the environment is prepared, and untouched |
| `in_progress` | work has started |
| `validated` | a score has been obtained |
| `degraded` | a declared service no longer runs: the lab cannot be played as is |

`state` and `label` are separate on purpose. An integration filtering on
"validated" must not depend on the language of whoever ran the command: the
token does not move, the label follows `DSOXLAB_LANG`.

`ready` and `in_progress` differ only by the contents of the working directory,
compared with the fingerprint `run` recorded when preparing it. On a `vm` lab
that work happens on the machine, where no local fingerprint would see it: the
state is `in_progress` from preparation onward, and `detail` says so rather than
implying a measurement that did not happen.

## `infra status`

Was named `status` until 0.1.67.


```json
{
  "schema": 1,
  "provider": "kvm",
  "hypervisor": { "queryable": true, "error": null },
  "hosts": [
    {
      "fqdn": "alma-rhcsa-1.lab",
      "ip": "10.10.10.11",
      "reachable": false,
      "reason": "Connection timed out",
      "domain": "alma-rhcsa-1",
      "domain_state": "shut off",
      "cause": "domain_not_running"
    }
  ],
  "summary": { "reachable": 0, "total": 1 }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `provider` | string or null | the active infra provider; `null` on a catalog with no hosts |
| `hypervisor.queryable` | bool | whether machine state could be asked of the backend |
| `hypervisor.error` | string or null | why it could not, when it could not |
| `hosts[].reachable` | bool | SSH answered |
| `hosts[].reason` | string or null | the last line of the SSH failure, when it failed |
| `hosts[].domain` / `domain_state` | string or null | what the hypervisor says, when it can be asked |
| `hosts[].cause` | string | a **stable token** naming the diagnosis, not a sentence |
| `summary.reachable` / `total` | int | hosts that answered, hosts declared |

The command exits 1 as soon as one declared host does not answer, and prints
the document anyway: that document is precisely what says which one, and why.

A catalog with no `infra:` block is a normal case, not an error: it yields
`provider: null`, `hosts: []` and a zeroed summary, and exits 0.

## `doctor`

```json
{
  "schema": 1,
  "ok": true,
  "required": [
    {
      "key": "pytest",
      "state": "ok",
      "ok": true,
      "label": "pytest",
      "detail": "bundled with dsoxlab (used by 'check')",
      "fix": null,
      "fix_kind": null,
      "hint": null,
      "commands": [],
      "after": null,
      "warning": null
    }
  ],
  "informational": [
    {
      "key": "kvm",
      "state": "failed",
      "ok": false,
      "label": "virsh/KVM",
      "detail": "virsh not found",
      "fix": null,
      "fix_kind": null,
      "hint": null,
      "commands": ["sudo apt install libvirt-clients libvirt-daemon-system qemu-system-x86"],
      "after": null,
      "warning": null
    }
  ],
  "notes": ["No lab in this catalog uses a VM: the hypervisors above are informational."]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `ok` | bool | **the verdict**, and it covers `required` only |
| `required` | array of checks | what blocks *this* catalog |
| `informational` | array of checks | components this catalog does not need, never an error |
| `notes` | array of strings | translated sentences explaining *why* a component is informational here |

Each check:

| Field | Type | Meaning |
| --- | --- | --- |
| `key` | string | **the stable identity**: `python`, `pytest`, `shell`, `git`, `docker`, `egress`, `labs`, `lab_home`, and, on a catalog with `vm` labs, `provider`, `kvm`, `incus`, `terraform`, `tf_providers`, `ansible`, `collections`, `libvirt_pool`, `groupes`, `efi`, `cle_ssh`, `ssh_include`, `hw_virt`, `cpu_arch`, `resources`, `bridge_name` |
| `state` | string | `ok`, `failed`, `choice_required`, or `unknown` |
| `ok` | bool | the same thing as `state == "ok"`, kept for a plain green/red reading |
| `label` | string | the component's name, translated — for display only |
| `detail` | string | what was measured: a version, an error line, a count |
| `fix` | string or null | the remediation in its readable form; `dsoxlab doctor --fix` plays the same commands token by token, without a shell |
| `fix_kind` | string or null | the remediation category: `automatic`, `manual` (shown, never run), `needs_relogin` or `needs_reboot` (run, but the check stays red until the session or the machine restarts) |
| `hint` | string or null | a step only a human should take — an install page, a decision |
| `commands` | array of strings | the commands `doctor` prints for this check, one per line, ready to paste, `sudo` included; empty when there is nothing to run. On the RHEL family they use `dnf`, on Debian and Ubuntu `apt` (read from `/etc/os-release`) |
| `after` | string or null | the `key` of the check to repair first: this one could not be measured without it (the pool without libvirt), so its `state` is `unknown` |
| `warning` | string or null | a remark on a green check (a Terraform older than the latest release); never a failure |

Since 0.9.5, `resources` sits in `informational` when the machine is too small
for the **whole** catalog: a lab often brings up a single machine, and
`provision --host` does that. `start <lab>` still blocks on the memory its own
lab needs.

`state: choice_required` exists because a decision is not a failure: a catalog
that declares several providers and has none selected blocks provisioning, but
nothing is broken, and painting it red treats a choice like an outage.

`state: unknown` exists because an impossible probe proves nothing, in either
direction: a check whose measurement failed (an unreadable `/proc/meminfo`, a
libvirt pool that does not answer) is neither the reassuring green of an
unearned `ok` nor the accusing red of an unproven failure. Its `ok` field is
`false` — nothing was verified — but it does not count toward the top-level
verdict.

`ok` covers `required` only, deliberately. A hypervisor this catalog will never
use must not turn a perfectly healthy machine red.

`fix` and `hint` are kept apart on purpose: one is a command, the other is a
sentence. Merging them would have an automation run a documentation URL.

`fix_kind` is what an automation must read before acting on `fix`: a `manual`
remediation is never run by `--fix`, and a `needs_relogin` or `needs_reboot`
one succeeds while its check keeps reporting `failed` until the session or
the machine restarts — that is a delayed effect, not a failure.

### The exit code, and the two modes

By default `doctor` exits **0 whatever happens**: the verdict lives in `ok`.
That is the right call for a human — a diagnosis is not a failure — but it made
the command useless as a gate, since a script had to read the document to learn
whether anything was missing.

`--strict` turns the diagnosis into an exit code. It changes **nothing** else:
the table and the document are still rendered identically, before the code
lands.

| Mode | Code | When |
| --- | --- | --- |
| `doctor` | `0` | always, including when a required check fails |
| `doctor --strict` | `0` | every required check is `ok` |
| `doctor --strict` | `9` | at least one required check is `failed` or `choice_required` |
| `doctor --strict` | `10` | no failure, but at least one required check is `unknown` |

Two codes rather than one, because the two situations call for different
gestures: `9` gets repaired, `10` gets measured again. An environment whose
probe did not complete is not validated for all that — which is exactly what an
image build must not mistake for a success.

`9` wins when both coexist: a certainty outweighs an ignorance.

`--strict` combines with `--json`, and the order matters: the document goes to
standard output **before** the code is returned, exactly like
`validate-structure`. A caller receiving a non-zero code can still read what
went wrong.

## `validate-structure`

```json
{
  "schema": 1,
  "ok": false,
  "labs_checked": 87,
  "doc_urls_checked": false,
  "doc_urls_unreachable": [],
  "issues": [
    {
      "kind": "structure",
      "key": "struct_missing_file",
      "params": { "name": "test_functional.py" },
      "message": "Missing file: test_functional.py",
      "lab": "labo-tordu",
      "path": "/home/…/labs/domaine/labo-tordu/challenge/tests/test_functional.py",
      "field": null
    }
  ],
  "counts": {
    "contract": 0, "catalog": 0, "unknown_key": 1, "structure": 1,
    "content": 1, "doc_url": 0, "metadata": 3, "stale_doc": 0
  }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `ok` | bool | the verdict, matching the exit code: `false` means exit 1 |
| `labs_checked` | int | labs actually discovered and validated |
| `doc_urls_checked` | bool | whether `--check-urls` was passed — without it, `doc_url: 0` means *not looked at*, not *all alive* |
| `doc_urls_unreachable` | array | guides the network did not answer for, after three attempts. **Not anomalies**, and they do not affect `ok` — see below |
| `issues` | array | every anomaly, in the order the checks run |
| `counts` | object | one entry per family, **always all of them**, zero included |

**`doc_urls_unreachable` is separate from `issues`, and that separation is the
point.** A guide answering 404 is a defect of the lab: it lands in `issues`,
counts in `doc_url`, and fails the command. A guide the network never answered
for is neither a defect nor a success — it is a check that could not look. It
is reported, because a lasting outage must not be indistinguishable from a
healthy catalog, but it does not fail the command: a lab's structure is not
wrong because a third-party site reset the connection. Each entry carries
`lab`, `url` and `key`.

The distinction was paid for. A catalog's CI failed on four guides declared
unreachable; all four answered 200 from a workstation, and a plain rerun of the
same commit went green. A red build nobody believes teaches people to rerun
without reading, which is how a real 404 eventually slips through.

Each issue:

| Field | Type | Meaning |
| --- | --- | --- |
| `kind` | string | the family: `contract`, `catalog`, `unknown_key`, `structure`, `content`, `doc_url`, `metadata`, `stale_doc` |
| `key` | string | **the stable identity of the rule that fired** — filter, count and compare on this |
| `params` | object | the facts of that rule, values reduced to strings and numbers |
| `message` | string | the same thing said to a human, translated |
| `lab` | string or null | the lab id; `null` for issues found before discovery (`contract`, `catalog`, `unknown_key`) |
| `path` | string or null | absolute path of the file at fault |
| `field` | string or null | the metadata field at fault, on `metadata` issues only |

`counts` always carries all eight families. Omitting the empty ones would leave a
dashboard unable to tell a healthy family from one this version of the tool does
not know about.

When `meta.yml` itself cannot be read, validation stops there: the document has
the same shape, `labs_checked` is 0, and the exit code is 1. The file describes
the whole catalog, so every later check would be guesswork.

## `support`

The anonymised report `dsoxlab support` prints as Markdown, as a document. Its
top-level keys are `dsoxlab`, `python`, `systeme`, `distribution`,
`architecture`, `shell`, `outils`, `catalogue`, `etat` and `journal`. It is a
diagnostic bundle meant for an issue, not a state to build a dashboard on:
personal paths and public addresses are replaced before it is printed.

**Those keys are stable, and they are not translated.** Some of them are French
(`systeme`, `catalogue`, `etat`, `labs_decouverts`, `hotes_declares`…) because
that is how they were first published, and renaming them to please the eye would
break every consumer for no benefit. They do not follow `DSOXLAB_LANG`, and they
never will: a key is an identifier, like `key` and `state` elsewhere on this page.

The **Markdown rendering** is a different thing, and since 0.1.98 it is written in
English whatever `DSOXLAB_LANG` says — section titles, row labels, and the words
dsoxlab itself supplies as values (`none` for an absent value, `present, version
unreadable` for a tool that answers badly). The report is *published*: it gets
searched word for word, compared between machines with different locales, it
already carries an English log, and `--issue` drops it into a form whose labels
are English. What is published does not follow the locale of whoever produced it —
the same reasoning that put the log in English in 0.1.83.

---

## The evolution rule

**Adding a field keeps `schema` where it is.** A consumer that ignores unknown
fields keeps working, which is why one should. New optional data lands this way.

**Changing what a field means, renaming it, or removing it increments
`schema`.** So does changing the meaning of a `state` or `kind` token, or the
shape of a nested object. A consumer that reads `schema` first can refuse to
guess.

Two things are explicitly **not** part of the contract, and must not be parsed:

- **translated text** — `label`, `message`, `detail`, `notes`. They follow
  `DSOXLAB_LANG` and are rewritten whenever the wording improves;
- **the raw output of another tool** — `check.output` is pytest's, verbatim.

Two things that *are* part of it, and are easy to overlook:

- the **stable tokens**: `key`, `state`, `kind`, `status`, `cause`, and the
  runtime `type` and `session`. New values may appear — treat an unknown one as
  unknown, not as an error;
- the **exit codes**, which `--json` never changes.

The rules live next to the code, in `src/dsoxlab/reporting/machine.py`, and the
tests that hold them in `tests/test_json_output.py` and
`tests_e2e/test_parcours.py`. The end-to-end ones run the installed binary in a
subprocess and parse its standard output without stripping it: that is the only
way to catch a stray message printed by something other than the CLI itself.
