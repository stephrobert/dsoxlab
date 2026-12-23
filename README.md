<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/dsoxlab-lockup-dark.svg">
  <img src="docs/assets/brand/dsoxlab-lockup-light.svg" alt="dsoxlab" width="240">
</picture>

# dsoxlab — DevSecOps XL Labs CLI

[![CI](https://github.com/stephrobert/dsoxlab/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/dsoxlab/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/dsoxlab?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/dsoxlab)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/dsoxlab.svg)](https://score.getplumber.io/github.com/stephrobert/dsoxlab)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Code style: ruff](https://img.shields.io/badge/lint-ruff-orange.svg)](https://github.com/astral-sh/ruff)

**Read this in another language:** [Français](./README.fr.md)

`dsoxlab` turns **declarative exercises into reproducible, runnable and
verifiable environments**. A catalog states what it offers through a root
`meta.yml` and one `lab.yaml` per lab; the engine provisions what each lab
asks for, opens it, and proves the result with tests that read the **state of
the system** rather than the commands typed into it.

Nothing about a specific domain lives in the engine: it serves Linux, Ansible,
Kubernetes or Terraform labs equally well, and any other catalog that honors
the declarative contract. It also scores progress and keeps the history
locally, per catalog.

> Originally built for the tutorials on
> [www.stephane-robert.info](https://www.stephane-robert.info), and usable
> without them.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/demo.gif" alt="dsoxlab tui: open the help, pick a lab, start it, split the terminal, read the challenge, run the check, then clean the lab" width="820">
</p>

<p align="center">
  <em>One minute in the learning workspace: pick a lab, read the course,
  run the check, clean up. The course sits on the left, your terminal on
  the right.</em>
</p>

---

## Two ways in

| | **Install the tool** | **Download the appliance** |
| --- | --- | --- |
| For | Linux, and Windows 11 under WSL2 (`vm` labs included) | Windows, or anyone who prefers a throwaway machine |
| You need | Python 3.11+ and `uv` or `pipx` | VirtualBox or VMware, and 8 GB of RAM to spare |
| You get | one command, a few megabytes | a Debian 13 VM with desktop, Ansible and Terraform, ~450 MB to download |
| Read | the section right below | **[The appliance](docs/appliance.md)** |

dsoxlab does not work on macOS for now: neither the tool nor the appliance.

On Linux, installing the tool is the right answer: downloading half a gigabyte
to avoid one command makes no sense, and this README says so rather than
selling both equally.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/appliance-bureau.png" alt="dsoxlab doctor in a terminal on the appliance's desktop, under VirtualBox" width="820">
</p>

<p align="center">
  <em>The appliance a few minutes after import: the desktop, 86 labs
  discovered, and the only choice left named with the command that settles
  it.</em>
</p>

---

## Install and play, in five minutes

Requires **Python 3.11+** and either [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
or `pipx` to install it with. Nothing to clone, nothing to build.

```bash
uv tool install dsoxlab      # or: pipx install dsoxlab
dsoxlab demo                 # installs a one-lab demonstration catalog
cd ~/.local/share/dsoxlab/demo

dsoxlab course premiers-pas     # the lesson
dsoxlab run premiers-pas        # drops you into the lab's work directory
dsoxlab challenge premiers-pas  # the mission
dsoxlab check premiers-pas      # the tests, and the score
```

The demonstration lab is about dsoxlab itself, and needs no VM, no container
and no Docker: it runs anywhere dsoxlab runs.

---

## The learning workspace

`dsoxlab tui` opens the same catalogs and labs in a full-screen interface,
built on [Zellij](https://zellij.dev/). It is optional: every screen below
has a command-line equivalent, and the commands above keep working without it.

```bash
dsoxlab doctor --fix --clients   # installs Zellij 0.46.1 in ~/.local/bin, no sudo
dsoxlab tui                      # catalogs, labs and account
```

Pick a catalog, then a lab, and start it. The lab opens in its own tab: the
course, the challenge and your results on the left, a terminal in the lab's
work directory (or on the lab's machine, over SSH) on the right.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/tui/catalogs-en.png" alt="The Catalogs screen: the installed catalog, the ones available to install, and the actions on the selected one" width="820">
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/tui/labs-en.png" alt="The Labs screen: every lab of the active catalog with its score, level and duration, and the details of the selected lab" width="820">
</p>

The same keys work on every screen:

| Key | Effect |
| --- | --- |
| `1` to `5` | Catalogs, Labs, Search, Settings, Logs |
| `↑` `↓`, Enter | choose, open |
| `s` | start the selected lab |
| `1` `2` `3` in a lab | Course, Challenge, Results |
| `4` in a lab | check the lab and show the score |
| `h` in a lab | ask for a hint, after showing what it costs |
| Alt+q | from a lab, back to the learning workspace; the lab stays open |
| Esc | back one step |
| `q` or F10 | quit |

A lab can also be opened directly, without the learning workspace:
`dsoxlab start <lab> --immersive`. Everything about this mode (mouse,
clipboard, WSL, a second terminal) is in the
[learner guide](docs/learner.md#experimental-immersive-mode).

---

## Or: the appliance, in four steps

For Windows, where `uv tool install` is not an option. No knowledge of
virtualization required.

1. **Install VirtualBox** from <https://www.virtualbox.org/wiki/Downloads>. The
   *Extension Pack* it offers is not needed.
2. **Download the `.ova`** from the latest
   [release](https://github.com/stephrobert/dsoxlab/releases) that carries one,
   and check its digest against the `SHA256SUMS` published next to it.
3. **Import and start**: in VirtualBox, *File → Import Appliance*, pick the
   `.ova`, *Finish*, then *Start*. The first boot installs dsoxlab, the
   hypervisors and the desktop, then **reboots on its own**: count five to
   fifteen minutes, with nothing to type.
4. **Log in** with `student` / `dsoxlab` — the machine requires you to change
   that password, which is public — then, in the desktop's terminal:

   ```bash
   dsoxlab demo && cd ~/.local/share/dsoxlab/demo
   dsoxlab course premiers-pas
   ```

`vm` labs need one more step, **nested virtualization**, which is enabled on
your computer and not inside the machine: *Settings → System → Processor →
Enable Nested VT-x/AMD-V*, appliance powered off. `dsoxlab doctor` says so when
it is missing.

Every step in detail, the actual requirements and a troubleshooting table are
on **[the appliance page](docs/appliance.md)**.

---

## The catalogues

Twelve catalogs are played by this engine, and dsoxlab knows none of their
subjects: each one declares everything in its own `meta.yml` and its
`lab.yaml` files. The table below is **measured on disk**, never written by
hand, because a written list of six once hid six others.

<!-- CATALOGUES:START -->

| Catalog | Labs | What it teaches |
|---|---:|---|
| [`kubernetes-dsoxlab-training`](https://github.com/stephrobert/kubernetes-dsoxlab-training) | 171 | Kubernetes on a kubeadm cluster, for CKA, CKAD and CKS |
| [`ansible-training`](https://github.com/stephrobert/ansible-training) | 114 | Ansible, from first playbook to collections |
| [`terraform-dsoxlab-training`](https://github.com/stephrobert/terraform-dsoxlab-training) | 105 | Terraform and infrastructure as code |
| [`containers-dsoxlab-training`](https://github.com/stephrobert/containers-dsoxlab-training) | 102 | Containers, Docker, Compose and Swarm |
| [`linux-dsoxlab-training`](https://github.com/stephrobert/linux-dsoxlab-training) | 89 | Linux administration, RHCSA and LFCS |
| [`publier-service-dsoxlab-training`](https://github.com/stephrobert/publier-service-dsoxlab-training) | 63 | Publish a web service behind a reverse proxy, with automatic certificates |
| [`gitlab-ci-dsoxlab-training`](https://github.com/stephrobert/gitlab-ci-dsoxlab-training) | 29 | GitLab CI/CD, on a self-hosted forge |
| [`rudder-dsoxlab-training`](https://github.com/stephrobert/rudder-dsoxlab-training) | 22 | Rudder: continuous configuration and compliance of a fleet |
| [`bdd-dsoxlab-training`](https://github.com/stephrobert/bdd-dsoxlab-training) | 17 | Relational databases: install, secure, protect and replicate PostgreSQL and MySQL |
| [`iam-dsoxlab-training`](https://github.com/stephrobert/iam-dsoxlab-training) | 16 | Identity and access management, with Keycloak and a directory |
| [`applications-ia-dsoxlab-training`](https://github.com/stephrobert/applications-ia-dsoxlab-training) | 14 | Governing and securing AI-generated applications: classify, frame, vibe code with a method |
| [`dev-pour-ops-dsoxlab-training`](https://github.com/stephrobert/dev-pour-ops-dsoxlab-training) | 14 | Development for ops engineers, around one inherited tool |
| [`cloud-dsoxlab-training`](https://github.com/stephrobert/cloud-dsoxlab-training) | 13 | The cloud, practised against a local emulator |
| [`devsecops-dsoxlab-training`](https://github.com/stephrobert/devsecops-dsoxlab-training) | 13 | DevSecOps, one application hardened version after version |
| [`artefacts-dsoxlab-training`](https://github.com/stephrobert/artefacts-dsoxlab-training) | 11 | Artifact repositories: host, secure, sign and serve packages and images |
| [`mlops-dsoxlab-training`](https://github.com/stephrobert/mlops-dsoxlab-training) | 7 | MLOps: reproduce, ship and operate a model |
| [`python-dsoxlab-training`](https://github.com/stephrobert/python-dsoxlab-training) | 7 | Python, building a security tool step by step |
| [`proxmox-dsoxlab-training`](https://github.com/stephrobert/proxmox-dsoxlab-training) | 6 | Proxmox VE: install, operate, secure and automate a hypervisor |
| [`cicd-dsoxlab-training`](https://github.com/stephrobert/cicd-dsoxlab-training) | 5 | CI/CD pipelines, on a local forge and no online account |
| [`github-actions-training`](https://github.com/stephrobert/github-actions-training) | 1 | GitHub Actions, workflows replayed locally |

_819 labs across 20 catalogs, counted on the published repositories (`labs/**/lab.yaml` on their default branch). This table is generated by `scripts/gen-catalogues.py` from `src/dsoxlab/templates/catalogues.yml`, the manifest `dsoxlab catalog list` reads; no figure in it is written by hand._

<!-- CATALOGUES:END -->

---

## Handing your result over

A proof of what you did exists in three shapes, and **not one of them leaves on
its own**: no `check`, no `submit` ever sends anything.

```bash
dsoxlab submit <id>             # prints a link that carries the result
dsoxlab export -o proof.json    # the same proof as a file, portal or no portal
```

When a catalog declares an account to synchronize with, three commands appear:

```bash
dsoxlab login     # sign in to the portal the catalog declares
dsoxlab push      # send your recorded attempts, merged with what the account holds
dsoxlab logout    # forget the local session
```

`push` is the only command that ever writes to your account, and it writes
nothing when the account already holds exactly your attempts. Signing in is a
standard OAuth flow with PKCE, and the session is bound to the portal that
issued it: a catalog cannot name an account that is not its own.

Those three need a `learning.sync` block in the catalog's `meta.yml`. **No
public catalog declares one today**, so they say there is nothing to sign in to
and name `dsoxlab export` instead, rather than failing obscurely.

---

## Docker and Incus on the same machine

**Symptom.** An Incus VM gets an address but cannot reach the Internet over
IPv4: `apt` or a download from GitHub times out, while a site that answers over
IPv6, such as PyPI, still works. `dsoxlab doctor --fix --zellij` then stops on
`urlopen error timed out`, because GitHub has no IPv6 address.

**Cause.** When Docker is the one that turns IP forwarding on at boot, it sets
the policy of the iptables `FORWARD` chain to `DROP` (Docker 28 and later). The
traffic of the Incus bridge is then dropped. It depends on the boot order: a
machine where something else, such as a libvirt network, turns forwarding on
before Docker starts keeps `ACCEPT` and is not affected.

**Check.**

```bash
sudo iptables -S FORWARD | head -1   # -P FORWARD DROP: this machine is affected
incus network list                   # the name of the bridge, incusbr0 by default
```

**Fix it now** (lost at the next reboot):

```bash
sudo iptables -I DOCKER-USER -i incusbr0 -j ACCEPT
sudo iptables -I DOCKER-USER -o incusbr0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
```

**Fix it for good:** tell Docker not to change the policy. Add
`"ip-forward-no-drop": true` to `/etc/docker/daemon.json` (keep the keys already
there), then restart Docker and put the policy back once:

```bash
sudo systemctl restart docker
sudo iptables -P FORWARD ACCEPT
```

The machine then forwards between its interfaces the way it did before
Docker 28. If you would rather keep `DROP` for everything else, keep the two
`DOCKER-USER` rules instead and make them persistent with your distribution's
firewall tooling.

---

## Documentation

Every page names its audience in its first lines, and
[the index](docs/README.md) lists them all.

| I want to… | Read |
| --- | --- |
| Install dsoxlab, play labs, understand my score | **[For the learner](docs/learner.md)** |
| Hand a result over: a link, a file, or an account to `push` to | [For the learner](docs/learner.md#handing-your-result-over) |
| Play labs on Windows, without installing anything | **[The appliance](docs/appliance.md)**, a ready-to-play VM |
| Write my own catalog of labs | **[For the catalog author](docs/catalog-author.md)**, then [the v1 contract](docs/contract-v1.md) field by field |
| Run the machines the labs need | **[For the trainer](docs/trainer.md)** |
| Get throwaway VMs, with no exercise to write | [Infrastructure without labs](docs/infra-only.md) |
| Call dsoxlab from a script or a CI, and branch on the result | [Exit codes](docs/exit-codes.md), then [the machine output](docs/machine-output.md) for `--json` |
| Know where dsoxlab writes on my disk | [Where dsoxlab writes](docs/files.md) |
| See every command | [Command reference](docs/commands.md), generated from the CLI |

In the terminal, `dsoxlab fullhelp` prints the whole platform guide, in English
or in French.

---

## Why dsoxlab

- **One engine, many catalogs.** A single CLI drives every training
  repository. Add a new domain by writing a `meta.yml`, not by patching the
  tool.
- **Validation proves, it does not trust.** Labs are graded on the actual
  **state of the system** (`pytest-testinfra`) and, when it matters, on
  **persistence after reboot** — the trap that fails RHCSA/LFCS candidates.
- **Two runtimes.** A lab runs either in a **shell** on your own machine, or in
  a **vm** provisioned for you. Which backend serves that VM (KVM/libvirt,
  Incus, Outscale) is the catalog's decision, not the lab's.
- **Progress that sticks, per catalog.** Scores, hint costs and history are
  persisted inside the catalog itself, so two catalogs never mix their
  histories.
- **Bilingual UX.** Every user-facing string ships in English and French
  (`DSOXLAB_LANG=en|fr`).

---

## Contributing

```bash
git clone https://github.com/stephrobert/dsoxlab.git
cd dsoxlab
uv tool install --editable .
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for the development setup, the quality
gates and the non-negotiable rules (the engine stays domain-agnostic, every
user-facing string goes through `_()` in both languages).

---

## Security

Security posture is enforced, not aspirational — every workflow is scanned by
its own tooling on each push and pull request:

- **Hardened GitHub Actions.** Every action is pinned to a full commit SHA, the
  default token has no permissions (jobs opt into least privilege), and
  `checkout` never persists credentials.
- **[zizmor](https://github.com/zizmorcore/zizmor)** statically analyzes the
  workflows on every PR (`ci.yml`).
- **[Plumber](https://getplumber.io)** validates the CI/CD against a trust
  policy (`.plumber.yaml`) at a 100% compliance threshold, and publishes the
  score badge (`plumber.yml`).
- **[OpenSSF Scorecard](https://securityscorecards.dev)** tracks the
  supply-chain posture (`scorecard.yml`).
- **PyPI Trusted Publishing (OIDC).** Releases carry no long-lived token and
  ship [PEP 740](https://peps.python.org/pep-0740/) attestations (`release.yml`).
- **Pre-commit secret scanning.** TruffleHog and private-key detection run
  locally before every commit (see [CONTRIBUTING.md](./CONTRIBUTING.md)).

To report a vulnerability, follow [SECURITY.md](./SECURITY.md).

The mark and its files are documented in [docs/brand.md](./docs/brand.md);
**the name and the logo are not covered by the Apache 2.0 licence**.

## Thanks

Several people outside the project have made dsoxlab better by reporting what
they hit, with the diagnosis and often the fix. Naming what each report changed
seems more useful than a list of handles.

**[@cedric-ribier](https://github.com/cedric-ribier)** has been the most
persistent, and four releases come from his reports:

- `doctor` no longer fails a healthy install over nominal disk sizes (0.1.94). He
  pointed out the information was *confusing*, which was exactly the defect: the
  check compared declared maximums against a measurement;
- KVM provisioning works again on **libvirt 8** (0.1.92). He reproduced the
  `os.firmware` defect of the libvirt provider, documented the workaround
  upstream, and that is what made a fix possible on three libvirt versions;
- the Incus agent is installed on AlmaLinux, whose RHEL kernel lacks the 9p
  driver, and the host-ready wait became configurable (0.1.41). Both from a
  single report, tested on three hosts;
- `doctor` names missing nested virtualization instead of pointing at a BIOS a
  virtual machine does not have (0.1.95). That came out of his work on a
  ready-to-use appliance, discussed in
  [#91](https://github.com/stephrobert/dsoxlab/issues/91).

**And the appliance itself is his idea.** He did not ask for it: he had already
**built one end to end**, then documented it in
[#91](https://github.com/stephrobert/dsoxlab/issues/91). The one dsoxlab ships
today is directly inspired by his — the idea and the approach both. It is the
contribution a changelog shows least and the product owes most: without it,
there would be nothing to offer anyone working on Windows.

**[@Gedd18](https://github.com/Gedd18)** found that the lab catalog's
`conftest.py` failed to load whenever no infrastructure provider was resolved,
which silently blocked **every `shell` lab** — the very first ones a learner
plays. His traceback is what made it a five-minute fix instead of a hunt.

**[@VictorVare](https://github.com/VictorVare)** diagnosed two labs whose starting
state was unusable: a closed port 80 on a backend, and a closed LDAP port. In both
cases he distinguished `No route to host` from `Connection refused` and from a
timeout, which named the cause instead of leaving us to guess between HAProxy,
SELinux and the firewall.

If you hit something, the report is worth more than the workaround: `dsoxlab
support --issue` fills in the diagnosis for you.

## License & attribution

Licensed under the **Apache License 2.0** — see [LICENSE](./LICENSE) and
[NOTICE](./NOTICE).

You may use, share and adapt this project, including commercially, **provided
you give appropriate credit to Stephane Robert and link back to
<https://www.stephane-robert.info>**, and indicate whether changes were made.
Apache-2.0 keeps those same two obligations — attribution and stating your
changes — and adds an express patent grant.

Up to and including **0.1.12**, dsoxlab was distributed under Creative Commons
Attribution 4.0 (CC BY 4.0). That grant is irrevocable, so those releases remain
available under CC BY 4.0. From **0.1.13** onwards the project is Apache-2.0:
Creative Commons licences are not designed for software, and this one left the
patent question open while marking the package as `Other/NOASSERTION` on PyPI.

© 2026 Stephane Robert.
