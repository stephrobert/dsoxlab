# ADR-0015: Protected validation, server-side evaluation of local observations

**Status:** proposed (POC, not implemented yet)
**Date:** 2026-12-04 (0.11.7, issue #424)

**Language:** [English](./0015-protected-validation.md) · [Français](./0015-protected-validation.fr.md)

## Context

`check` runs the catalog's pytest tests on the learner's machine. The
`feedback: verdict` mode hides messages on screen, but the test code stays
readable in the public repository. For an exam, this means the scoring and part
of the answers can be read before starting. Issue #424 asks for an optional
protected mode: environments and collection stay local, but rules and expected
values never leave the server.

This mode **will be built**, and it will live in **a dedicated catalog**,
designed for it and unrelated to the existing training catalogs. Both are the
project owner's decisions. This record says how, and what the mode does not
protect.

The measurements below cover the existing catalogs. They do not say what to
change there: nothing changes there. They show what leaks when an exam was not
designed to be protected, hence what the dedicated catalog must avoid from the
start.

Measurements of 2026-12-04, on the catalogs present on the reference machine
(working copies excluded):

- **119 exams** (`challenge`: 79, `capstone`: 40) out of 812 labs. All of them
  have a `setup.yaml` or fixtures; 100 have a `setup.yaml`.
- **The `setup.yaml` often gives the fault away.** In `l3-service-diagnose`, it
  removes the service's configuration directory; in
  `cka-troubleshoot-networking`, it removes the worker's CNI file. This file has
  to run on the learner's machine: rules hidden on a server do not make it
  unreadable.
- **Random draws already exist** in 34 exams, and 14 have tests that read the
  drawn value back. But that value is written on the lab machine, where the
  learner can read it.
- **Resolution commands are rare** in exam messages: 5 out of 119 (pattern
  count, so a lower bound).
- **The three cases named by the issue are guided labs** (`lab_type: lab`):
  `l1-permissions-ugo`, `l3-service-diagnose`, `cka-troubleshoot-networking`.
  They serve as models: the POC writes three new exams from them in the
  dedicated catalog, without changing the original labs.
- **The portal is a Node.js 22 Lambda function**, arm64, 256 MB, 10-second
  timeout.
- **Evaluation bench** on these three cases, 5 states each (initial, partial,
  passed, valid alternative, failed collection), 16 criteria: no disagreement on
  the 15 states between a declarative evaluation, OPA and CEL.

| Evaluator | Measured version | Time per evaluation | Footprint |
| --- | --- | --- | --- |
| Declarative rules (Python) | Python 3.12 | 5 µs per case | about twenty lines |
| CEL | cel-go v0.30.0 (latest: v0.32.0) | 13 µs per case | 15 MB binary, no official JavaScript implementation |
| OPA as a server | 1.21.1 (latest: 1.23.0) | 0.5 ms, p99 1.6 ms | 64 MB binary, 49 MB of memory |
| OPA, one process per call | 1.21.1 | 11 to 15 ms | same |

## Decision

**0. A dedicated catalog, `challenge-devops`.** Protected exams live in their
own repository, designed for this mode: tasks written as intents, parameterized `setup.yaml`,
declared collectors. The mode is declared at catalog level (`meta.yml`), not lab
by lab. The existing training catalogs are neither converted nor modified, and
their labs stay validated locally as they are today.

**1. A mode requested explicitly.** `check`, `submit` and `push` do not change
and send nothing more. Protected validation
goes through an explicit request (command or option, to be set at the next
step). It requires a `dsoxlab login` session. Before sending anything, it shows
the list of collected data and asks for consent. It never silently falls back
to a local validation presented as equivalent. Consenting to evaluation is not
consenting to the public ranking.

**2. The server draws the variant, the `setup.yaml` applies it.** When an
attempt opens, the server returns an `attempt_id`, a variant and its values. It
keeps the expected answer. The `setup.yaml` receives these values as variables:
the public repository only holds the list of possible variants, not the one
being played. What is drawn reaches the lab machine in clear: the pilot's
`setup.yaml` writes it to `MISSION.txt`, it is the brief. Only the expected
answer stays on the server.

**3. The task gives the intent, not the value.** For example "this file must
stay private to its owner" instead of "mode 0600". The server draws which file
gets which rule.

**4. Generic, broad and bounded collectors.** Four families for the POC: file
tree (type, owner, group, mode, bounded content), systemd unit (all its state
properties), Kubernetes objects of a namespace, key-value answer files. A
collector never names more than the task names: it reads the whole working
directory, or all the properties of a named unit, rather than the single path
that would be the answer. Values fixed by the catalog (a cluster address range,
for example) stay on the server and are not collected. No collector reads the
environment, secrets, tokens or an arbitrary file of the machine. The server
never sends a command to run.

**5. The observation contract.** It reuses what `src/dsoxlab/sync/` already
carries: the PKCE session bound to the portal, the bounded transport without
redirects, the `operationId` that can be replayed without a double effect, and
the identifiers of an attempt (`attempt_id`, `lab_digest`, `catalog_revision`).

| Field | Role |
| --- | --- |
| `schema`, `version` | `dsoxlab-observations`, `1` |
| `catalog`, `lab`, `lab_digest`, `catalog_revision` | rejected if the server's rules do not match this version of the lab |
| `attempt_id` | issued by the server when the attempt opens, single use |
| `operationId` | replay after a network cut, without a second evaluation |
| `collected_at`, `engine_version` | diagnostics |
| `observations.<id>` | `kind`, then typed fields, or `error` if collection failed |

The server's answer carries `verdict`, `score`, `criteria[{id, state}]` and a
signed receipt (account, lab, `lab_digest`, `attempt_id`). Criterion states are
the ones dsoxlab already knows: `satisfied`, `unsatisfied`, `not_evaluated`,
`skipped`. **A missing observation, or one in `error`, yields `not_evaluated`,
never `unsatisfied`**: a failed collection is not a learner failure.

**6. A declarative evaluation.** Each criterion is a list of conditions on the
observations, with six operators: equals, belongs to a list, equals a drawn
value, belongs to a drawn list, equals another observation, starts with. They
were enough for the three cases. These rules translate mechanically into Rego: OPA remains a way out if a
case requires it.

Rejected:

- **OPA right away**: in a Node.js Lambda, it needs a second process or a WASM
  build, for rules that are only equalities. No measured gain on the three
  cases.
- **CEL**: no official JavaScript implementation for the current portal.
- **Native compilation, encrypting tests with the key shipped to the client,
  DRM**: the machine's owner keeps control of the process and the keys. Out of
  the issue's scope.

**7. Minimal feedback, and nothing on a failure.** A passed exam returns its
score and criteria. A failed exam returns only the verdict and the pass mark:
no score, no criterion. A score or a per-criterion state would turn every
failure into a probe. Never an expected value, never an author message. An
incomplete collection (`error`, `truncated`) returns a 422 naming the missing
observation, not a criterion, and leaves the attempt open.

**8. Against guessing by trial: a variant that changes the answer, and a cap on
attempts.** The server generates the variant for each attempt: it draws the
requirements (who reads, who writes, who runs) and the names, and keeps the
answer that follows from them. An answer learned on one attempt does not carry
over to the next. Attempts are capped per account and per exam over a sliding
window (10 per hour in the POC); beyond that a 429 gives the wait. Every
opening counts, abandoned ones included. Only one
attempt is open at a time: opening one abandons the previous one, and an
attempt lives 30 minutes. Otherwise one opens several attempts and plays the
easiest variant. Changing only the names is not enough: that is what the
challenger broke.

**9. The result lives on the server, and only there.** For a protected
exam, `evaluate` writes nothing to the local `.dsoxlab.db` database: the server
computed the result and keeps it (attempt, verdict, receipt). A local row would
be a forgeable copy (the first challenger wrote one by hand that `scores`
displayed as genuine), and sending it back to the portal through `push` would be
circular, since the portal already has it. The receipt is still shown at the end
of `evaluate`, and the server keeps a route that checks a receipt against its
database. Ordinary catalogues do not change: `check` and `submit` write to
`.dsoxlab.db` as before. The only local trace, outside SQLite, is the open
attempt's identifier (`tentative-protegee.json`), removed after evaluation.

**10. Every result states where it comes from: "declared" or "replayed".**
"Declared": the server graded the observations the CLI sent, without running
anything. That is the case for every exam in the POC. "Replayed": the server ran
the submitted file itself (point 12). The mention is carried by the evaluation
response and by the signed receipt (`evidence: declared | replayed`), and the
site shows it next to each pass. A response without a readable mention counts as
"declared": we never promise more than what was checked. The leaderboard ignores
speed and number of tries, which multiple accounts skew by construction, and it
is frozen when the solution is published. No prizes.

**11. A ranked exam delivers a file.** To count on the leaderboard, an exam
has the learner produce a file: `compose.yaml`, Dockerfile, manifest, playbook,
Terraform configuration. The engine sends it as a file declared in `collect:`,
bounded content, shown before consent: it does not know what Compose is.
Sending the file the learner wrote for the exam is not over-collection; sending
their logs or shell history would be. Exams whose result is a machine state
remain possible, but cap at "declared" and are not ranked.

**12. Replay: manual first, then automatic.** The server runs the submitted
file in a fresh environment, with no secrets, a time limit and values the
learner never saw, and performs the checks itself. Before any replay, the file
goes through an allow-list (permitted images; `privileged`, host path mounts and
`network_mode: host` refused): allow by list, never deny by list. At first, the
site owner replays by hand the files of the top ten of each challenge before
publishing the leaderboard, and says so: "any ranked result may be replayed".
Automatic replay (one throwaway machine per evaluation, for example AWS
CodeBuild) only comes once the volume justifies it and the runner has been
tested against a hostile file. The version of the replayed tool is pinned and
written in the task. A file that passed on the learner's machine but failed on
replay is shown as "to review", never as "cheating".

**Measured by a challenger on 2026-12-04**, on the local POC and without access
to the server. The first pass recovered every rule in 126 s by brute force
(2,712 attempts per minute, per-criterion state returned, three variants that
only changed names) and scored 100/100 without doing the work. It also wrote by
hand a "server" score that `scores` displayed as genuine. What held: replay,
concurrent submissions (1 accepted out of 20), tokens, version refusal, bounds,
collection that does not follow links. Points 7 to 9 are the fix.

The second pass, on the fixed version, confirmed brute force blocked, the cap
holding (20 simultaneous openings: 5 accepted, 15 refused), strict validation
and tampered receipts refused. **With a modified CLI it scored 100/100 twice in
two tries without doing anything**: the CLI displayed the variant it received,
then built the observations from a 7-line table (requirement → mode) written
from memory. That is the "authentic observed state: not guaranteed" limit,
measured. For an exam whose answer fits in a small table, protected mode proves
the person knew the answer, not that they did the work.

**The chosen counter** (study by Fable, then decision of the site owner,
2026-12-04): points 10 to 12. Only a server replay of a working file makes a
modified CLI useless. It does not address copying a solution.

## Consequences

- **What the mode guarantees, and what it does not** (decision of the site
  owner, 2026-12-04):
  - **confidential rules: yes.** They stay on the server, as versioned data in
    private storage, never in the catalogue;
  - **authentic verdict: yes.** The receipt is signed by the server and carries
    the server timestamp of the evaluation;
  - **replayed file: yes**, for exams that deliver a file and whose result is
    marked "replayed": the server ran that file itself, in a fresh environment.
    Neither that the person wrote it themselves (a copied solution passes the
    replay) nor a fair leaderboard (multiple accounts and sharing remain
    possible): the leaderboard is a table of passes, not a contest;
  - **authentic observed state: not guaranteed** for a "declared" result. The
    learner controls their
    machine and can modify the CLI. The receipt proves that the server evaluated
    the observations it received, **not that the challenge is solved**. A secret
    injected into the environment is not presented as a guarantee.
- **What the mode does not protect**, to be written in the help and on the
  receipt:
  - the drawn variant stays readable to anyone who intercepts the values the
    `setup.yaml` receives: the cost goes from "reading a file" to
    "instrumenting the tool";
  - the fault itself stays on the lab machine: that is the exercise;
  - observations can be forged by the machine's owner: the receipt proves the
    server evaluated, not that the work was done;
  - when the task gives the answer away (the case of `l1-permissions-ugo` in
    the Linux catalog), the mode only hides the scoring: this is why the
    dedicated catalog's tasks are written as intents.
  It is neither a certification nor an anti-cheat guarantee. The day a
  challenge carries a stake, it must run entirely server-side, with a verified
  identity.
- **Double maintenance**: private rules on one side, public tests on the other.
  It shrinks by generating the rules from a single source, and with a blocking
  CI that replays each state in both engines. The bench already found a drift:
  testinfra's `is_enabled` accepts more states than the single value `enabled`.
- **On the dsoxlab side**: a collector package, a mode declaration in
  `meta.yml` and collectors in `lab.yaml` (to be designed without breaking
  contract v1: an existing catalog that does not declare them behaves exactly
  as it does today), two portal calls (open an attempt, evaluate), no write to
  the local database, and passing the drawn values to the `setup.yaml`.
- **On the catalog side**: a new repository, with its exams written for this
  mode from the start. No existing catalog is touched.
- **On the portal side**: two routes, an attempts table, receipt signing,
  quotas, and the rules in a private repository whose CI compares criterion
  identifiers and `lab_digest` with the public catalog.
- **The replay runner** is specific to a family of exams (Compose,
  Terraform…), not to one exam: an accepted departure from "no code per
  challenge". Still to measure before automating it: the real duration and
  price of a replay, its resistance to a hostile file, the false-failure rate
  (architecture, tool version), and whether the six operators are enough for
  rules on the content of a `compose.yaml`.
- **Offline mode stays whole.** Classic labs require no connection.

## What would reverse it

- **The six operators are not enough** for a real exam: move to OPA, compiled
  to WASM for the portal, from the rules already written.
- **Double maintenance costs more than it protects** once measured on the
  POC's three cases: go back to local draws only and the minimal feedback of
  `feedback: verdict`.
- **Over-collection becomes necessary** (beyond the delivered file, point 11)
  so that a collector does not point at
  the answer: the mode is then no longer compatible with data minimization, and
  it must be restricted to `vm` runtimes.
