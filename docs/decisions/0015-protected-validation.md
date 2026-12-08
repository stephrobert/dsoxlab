# ADR-0015: Protected validation, server-side evaluation of local observations

**Status:** accepted on 2026-12-08, implementation in progress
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

Revised on 2026-12-08 by the site owner: no submission is replayed on virtual
machines; the machine sends plain measurements that a Lambda function can grade.

**1. A dedicated catalogue.** Challenges live in their own repository, which
declares `learning.protected: {protocol: dsoxlab-challenge/1}`. Existing training
catalogues do not change.

**2. `check` measures, `evaluate` sends.** The lab tests write `mesures.json` in
the working directory: raw values, no verdict. `check` runs them and records
nothing. `evaluate` shows the file, asks for consent, then sends it. `submit` is
refused in a protected catalogue. `run` talks to no server.

**3. A bounded collection.** The lab names what leaves (`collect:`). The
`content` collector sends one named file of the working directory, never through
a symbolic link, 64 KB at most. The server never sends a command to run.

**4. A single address.** The submission goes to
`POST {learning.sync.api}/v1/challenges/{lab}/envois`, with the `dsoxlab login`
session. The existing check, which binds the session to that address, applies
unchanged.

**5. The contract.** The envelope carries `schema`, `version`, `catalog`, `lab`,
`lab_digest`, `catalog_revision`, `operationId`, `collected_at`,
`engine_version` and `observations`. After a network failure, the same
measurements are sent again with the same `operationId`. The answer carries
`score`, `criteria[{id, label, passed}]`, `conditions`, `tier`, `points`, `best`
and `rank`. An incomplete collection returns a 422 and does not count.

**6. The server grades, and the result lives there.** The marking grid, the
expected values, the reception time and the points are on the server. dsoxlab
computes no score and writes nothing to `.dsoxlab.db`. The partial score and
every criterion are returned immediately. The quota is 6 submissions per hour.

**Dropped** from the 2026-12-04 version: the attempt opened by `run`, the variant
drawn by the server, the verdict without detail on failure, the signed receipt,
the "declared" and "replayed" labels, and the replay of delivered files.

## Consequences

- **Cheating is possible and accepted.** The learner controls the machine and can
  write `mesures.json` by hand. The server grades what is reported. The CLI says
  so after every result. There is no prize.
- **Measured by a challenger on 2026-12-04**, on the first POC: with a modified
  CLI, 100/100 twice out of two tries without doing anything. That limit remains.
- The marking rules are not in the public catalogue. The lab tests do show what
  is measured.
- A challenge lab is only published when it opens.
- Regular labs require no connection.

## What would reverse it

A challenge with something at stake (a prize, a certification): it would then
have to run on the server, with a verified identity.
