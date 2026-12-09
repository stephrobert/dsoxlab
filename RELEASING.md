# Releasing dsoxlab

**Language:** [English](./RELEASING.md) · [Français](./RELEASING.fr.md)

Releases are published to [PyPI](https://pypi.org/project/dsoxlab/) by the
`release.yml` workflow using **Trusted Publishing** (OIDC) — no API token is
ever stored in the repository.

## One-time setup

1. **PyPI trusted publisher.** On PyPI, add a *pending* trusted publisher for the
   `dsoxlab` project (Account → Publishing, or the project's *Publishing*
   settings):
   - Owner: `stephrobert`
   - Repository: `dsoxlab`
   - Workflow: `release.yml`
   - Environment: `pypi`

2. **GitHub environment.** Create an environment named `pypi` in the repository
   settings (Settings → Environments). Optionally add required reviewers and
   restrict it to tags matching `v*` so every publish is gated by an approval.

## Cutting a release

1. Bump the version in `pyproject.toml`, then refresh the lockfile with
   `uv lock`. There is **nothing to bump** in `src/dsoxlab/__init__.py`:
   `__version__` is read from the installed package metadata precisely so it
   cannot drift from `pyproject.toml`.
2. Move the `Unreleased` entries under a new `## [X.Y.Z]` heading in **both**
   [CHANGELOG.md](./CHANGELOG.md) and [CHANGELOG.fr.md](./CHANGELOG.fr.md), and
   update the comparison links at the bottom of each file. The project is
   bilingual: an English-only entry is an incomplete entry.
3. Commit through a pull request and merge to `main`.
4. **Wait for CI to be green on `main`.** The tag builds from that commit, and
   PyPI is final: a version number can never be republished.
5. **Run the delivery test, then the local check**, on an up-to-date `main`:

   ```bash
   python3 scripts/e2e-livraison.py
   python3 scripts/check-release.py
   ```

   The delivery test runs on a machine with KVM, Incus and Docker, and takes
   30 to 60 minutes. It installs the wheel the way a learner does, in a fresh
   HOME with no Ansible on the PATH, then runs **every** dsoxlab command on a
   test catalogue (`tests_livraison/`): provisioning, `vm` and `shell` labs
   from `run` to `clean`, optional host, snapshot, Docker service, throwaway
   VM, destruction. A command that no step runs makes it fail. CI cannot do
   this: it provisions no machine.

   The local check then replays the steps above: clean tree, `main` up to
   date, tag consistent with `pyproject.toml`, CHANGELOG section present in
   both languages, `uv.lock` aligned, version still free on PyPI, CI green,
   and a green delivery test on this exact commit. It
   prints the exact command to run once everything passes.

   Two locks prevent skipping the delivery test:

   - **on GitHub**: a green verdict sets the `dsoxlab/livraison` status on the
     commit (so the commit must already be pushed). The first job of
     `release.yml` reads it, and without it nothing is built or published to
     PyPI. `git push --no-verify` does not get around it;
   - **on the workstation**: a pre-push guard refuses a `vX.Y.Z` tag whose
     commit has no green local verdict, and prints the command to run.
     Install it once per clone:

     ```bash
     python3 scripts/garde-tag.py --installer
     ```

     It goes to `.git/hooks/pre-push.legacy`, which pre-commit runs before
     its own hooks. A hook declared in `.pre-commit-config.yaml` would never
     see the tag: pre-commit runs nothing when the pushed commit is already
     on the remote, which is the case for a tag on `main`.

   Without the local guard, the mistake only shows once the tag is pushed,
   and the tag then has to be deleted on both sides.

6. Tag the release and push the tag:

   ```bash
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```

Pushing the tag triggers `release.yml`, which:

- builds the sdist and wheel with `uv build` and checks them with `twine`,
- records **SLSA build provenance** for both artifacts
  (`actions/attest-build-provenance`),
- publishes to PyPI via OIDC, attaching PEP 740 build attestations,
- creates the **GitHub Release** with the CHANGELOG section for the tag, the
  distributions, and `provenance.intoto.jsonl`.

Two details of that pipeline are deliberate. The `publish` job runs no project
code and holds `id-token: write` only; and `github_release` runs after PyPI
succeeds, so no Release ever advertises a version that failed to upload.

7. **Confirm the release actually landed**, once the workflow is done:

   ```bash
   python3 scripts/check-release.py --publiee
   ```

   A green workflow is not proof that the version is installable. When 0.1.42
   was published, the upload had received two `200 OK` from PyPI and the
   project page answered, yet `https://pypi.org/simple/dsoxlab/` — the only
   index pip and uv read to resolve a version — did not list it yet. During
   those minutes, `uv tool install dsoxlab` silently installed the *previous*
   version.

   This check looks at the tag on `origin`, at the Release assets (wheel,
   sdist, provenance), and at the simple index. It distinguishes "published but
   not served yet", which is a matter of waiting, from "absent from PyPI",
   which means the upload never happened despite a green job.

   One last trap it prints as a reminder: uv caches the index, so verifying by
   installing needs `uv tool install --force --refresh dsoxlab`. Without
   `--refresh`, uv happily reinstalls the version it already knows.

`provenance.intoto.jsonl` is attached as a release asset on purpose: it is a
*distinct* artifact from the attestation recorded on GitHub's API, and it is the
one OpenSSF Scorecard's Signed-Releases control looks for. That control scores
the **five most recent** releases, so it only reaches its maximum once five
consecutive releases carry the asset.

## The Zellij plugin in the package

The wheel carries the Zellij plugin (`src/dsoxlab/plugins/dsoxlab-ui.wasm`), used
by `--immersive`. It is never committed and never downloaded: the CI and the
release workflow compile it from `plugins/zellij-dsoxlab` and its `Cargo.lock`
(`cargo build --locked`, target `wasm32-wasip1`) by running
`python3 scripts/embarquer-plugin.py` before `uv build`. Then
`python3 scripts/embarquer-plugin.py --verifier dist` fails the job when a wheel
or the sdist lacks the plugin, carries another binary, or drags the `target/`
build folder (PyPI refuses files over 100 MB).

To test a complete wheel locally, you need Rust and `rustup target add wasm32-wasip1`:

```bash
python3 scripts/embarquer-plugin.py
uv build
python3 scripts/embarquer-plugin.py --verifier dist
```

A change in `plugins/zellij-dsoxlab/Cargo.toml` must come with its updated
`Cargo.lock`, committed in the same change.

## Verifying a release

Anyone can verify that a published artifact really came from this repository's
workflow, and from which commit:

```bash
gh release download vX.Y.Z --repo stephrobert/dsoxlab --pattern '*.whl'
gh attestation verify dsoxlab-X.Y.Z-py3-none-any.whl --repo stephrobert/dsoxlab
```

## Versioning

dsoxlab follows [Semantic Versioning](https://semver.org/). Breaking changes to
the declarative contract (`meta.yml` / `lab.yaml`) or the CLI bump the major
version once the project reaches 1.0.
