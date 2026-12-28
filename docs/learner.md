# dsoxlab for the learner

**Audience:** you want to play labs. You are not writing a catalog and you are
not running a training platform — those have [their own
pages](./README.md).

**Language:** [English](./learner.md) · [Français](./learner.fr.md)

---

## Install

Two prerequisites, and no more: **Python 3.11 or newer**, and
[`uv`](https://docs.astral.sh/uv/getting-started/installation/) or `pipx` to
install dsoxlab with. If you have neither, `uv` installs itself in one line and
needs no administrator rights.

```bash
uv tool install dsoxlab      # or: pipx install dsoxlab
dsoxlab --version
```

Nothing to clone, nothing to build. Optionally, `dsoxlab install` adds shell
completion for bash and zsh (reload your shell afterwards).

---

## Your first lab, in five minutes

You do not need a catalog to start. `dsoxlab demo` installs a one-lab
demonstration catalog whose subject is dsoxlab itself: the loop you will repeat
on every other lab.

```bash
dsoxlab demo                    # installs it and prints what to do next
cd ~/.local/share/dsoxlab/demo

dsoxlab course premiers-pas     # the lesson
dsoxlab run premiers-pas        # drops you into the lab's work directory
dsoxlab challenge premiers-pas  # the mission
dsoxlab check premiers-pas      # the tests, and the score
```

No VM, no container, no Docker: it runs anywhere dsoxlab runs.

---

## Then, a real catalog

Labs live in their own repositories, published separately from the engine.
Install one by name — the tool knows `linux`, `ansible` and `terraform` — or by
any git URL. `catalog add` clones it under
`~/.local/share/dsoxlab/catalogs/` and makes it the **active** catalog, the one
dsoxlab serves when you are not standing in a catalog directory. A plain
`git clone` works too, and then the catalog you are in is the one it serves.

```bash
dsoxlab catalog add linux       # or a git URL, or: git clone … && cd …
dsoxlab doctor                  # what this catalog needs, and what is missing
dsoxlab list-labs
dsoxlab show <lab-id>
dsoxlab start <lab-id>          # context, prerequisites, infrastructure, session
```

`start` is the command to learn first. A lab needs steps in an order nothing
tells you — set the context, check the prerequisites, bring machines up when
the lab needs some, prepare and open the session — and `start` plays them
**announcing each one with the single command that replays it alone**. When a
step fails, the message names it and its command, and nothing beyond it is
attempted: you are never left guessing which of `use`, `doctor`, `provision`
or `run` you skipped.

`dsoxlab doctor` only reports what *this* catalog needs: a catalog made of
shell labs never asks for a hypervisor. `dsoxlab doctor --fix` repairs what can
be repaired safely.

### What a `vm` lab needs from your machine

Two kinds of labs, and only the first is free. A **`shell`** lab runs in a
directory on your own machine: the demonstration lab is one, and so is every
lab of the Terraform catalog. A **`vm`** lab starts real virtual machines next
to you, and for that your machine has to be able to run them. It needs
**Linux with KVM**: the packaged hypervisors are KVM/libvirt and Incus. On
Windows, `vm` labs go through WSL2 or [the appliance](./appliance.md).
Inside a virtual machine, they also need nested virtualization, enabled on the
host and not in the guest.

**On Windows 11, dsoxlab works under WSL2**, `vm` labs included. Install a
Linux distribution in WSL2, then dsoxlab inside it, as on any Linux machine.
Nothing needs tuning: Windows 11 enables nested virtualization for WSL2 by
default, so `/dev/kvm` is there, and recent WSL images start systemd, which
libvirt needs. Tested on Windows 11 25H2 (build 26200), WSL 2.7.14 (kernel
6.18), Ubuntu 24.04.5 and dsoxlab 0.9.8: `shell` and `vm` labs both played,
with the `kvm` provider. Docker and Incus were not tested there. On Windows 10,
or if you prefer not to use WSL2, take [the appliance](./appliance.md).

The short way: run `dsoxlab doctor`. It lists every missing step at once,
numbered in the order to do them, each command on its own line, for your
distribution (read from `/etc/os-release`). Then `dsoxlab doctor --fix` shows
the plan and runs it once you confirm: the steps without sudo by dsoxlab
itself, the sudo steps through **the workstation playbook shipped with
dsoxlab** (`templates/ansible/poste.yml`), run once. It is written with
Ansible's own modules, refreshes the APT index before installing anything,
and leaves alone what is already in place, so running it twice is harmless.
dsoxlab asks your sudo password once, only when sudo needs one, and shows a
short progress: only what changes on your machine, and what fails with
Ansible's message. Each step is checked again right after, and the first
failure stops everything.

`--fix` sets up the KVM base. Two options widen it: `--fix --clients` adds
Docker, Incus and Zellij, and `--fix --all` installs every supported component (KVM,
Docker, Incus, Zellij, Terraform, Ansible and its collections). `--fix --zellij`
installs Zellij alone, without sudo, for `dsoxlab tui`.

The same steps by hand. On **Debian or Ubuntu**:

```bash
sudo apt install git
sudo apt install libvirt-clients libvirt-daemon-system qemu-system-x86
sudo usermod -aG kvm,libvirt $USER
sudo virsh pool-define-as default dir --target /var/lib/libvirt/images
sudo virsh pool-build default
sudo virsh pool-start default
sudo virsh pool-autostart default
sudo apt update && sudo apt install ca-certificates curl gpg
curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor --yes -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
```

On **AlmaLinux, Rocky or RHEL** (libvirt does not start on its own there):

```bash
sudo dnf install git
sudo dnf install libvirt qemu-kvm
sudo systemctl enable --now libvirtd
sudo usermod -aG kvm,libvirt $USER
sudo virsh pool-define-as default dir --target /var/lib/libvirt/images
sudo virsh pool-build default
sudo virsh pool-start default
sudo virsh pool-autostart default
sudo dnf install -y yum-utils
sudo yum-config-manager --add-repo https://rpm.releases.hashicorp.com/RHEL/hashicorp.repo
sudo dnf -y install terraform
```

Then log out and back in: the `kvm` and `libvirt` groups only apply to a new
session. Then, on every distribution, from inside the catalog:

```bash
uv tool install ansible-core
dsoxlab use --provider kvm
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab instructor bootstrap
mkdir -p ~/.ssh && t=$(mktemp) && { echo 'Include ~/.ssh/config.d/*.conf'; cat ~/.ssh/config 2>/dev/null || true; } > "$t" && mv "$t" ~/.ssh/config && chmod 600 ~/.ssh/config
```

These install Ansible (with `uv`, no sudo), choose the provider, install the
Ansible collections the catalog's playbooks call, create the catalog's SSH key
(the name says instructor; run it anyway: a catalog you clone carries no key,
and `provision` refuses to start without one), and make `ssh` read the files
dsoxlab writes in `~/.ssh/config.d/`. The last command works on an empty or
missing `~/.ssh/config`, which a `sed -i '1i …'` does not.

If `doctor` reports the EFI firmware missing: `sudo apt install ovmf` on Debian or
Ubuntu, `sudo dnf install edk2-ovmf` on the RHEL family. It usually comes with QEMU.

A memory too small for the whole catalog does not block anything: `doctor`
says it under « Good to know », and `dsoxlab provision --host <machine>` brings
up only the machine of the lab you play.

Docker is needed only by catalogs whose labs declare containers;
`dsoxlab doctor --fix --clients` installs it, from Docker's own repository. By
hand, on Debian or Ubuntu (replace `ubuntu` by `debian` in the two URLs on
Debian):

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

On the RHEL family:

```bash
sudo dnf -y install dnf-plugins-core
sudo dnf config-manager --add-repo https://download.docker.com/linux/rhel/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

Zellij is only needed by `dsoxlab tui`, `run --immersive` and `start --immersive`;
every lab also works without it. `dsoxlab doctor --fix --zellij` installs it alone into
`~/.local/bin` (make sure that folder is in your `PATH`). No Debian or Ubuntu
base repository ships it (nothing on Ubuntu 24.04). `doctor` downloads the release
tested with dsoxlab (0.46.1) and checks its SHA256 before installing it. By hand:

```bash
cd $(mktemp -d) && A=zellij-$(uname -m)-unknown-linux-musl && curl -fsSLO https://github.com/zellij-org/zellij/releases/download/v0.46.1/$A.tar.gz && curl -fsSLO https://github.com/zellij-org/zellij/releases/download/v0.46.1/$A.sha256sum && tar xzf $A.tar.gz && echo "$(cut -d' ' -f1 $A.sha256sum)  zellij" | sha256sum -c - && install -D -m 0755 zellij ~/.local/bin/zellij
```

Incus is packaged on Debian and Ubuntu (`sudo apt install incus genisoimage qemu-system-x86 ovmf`, then `sudo usermod -aG incus-admin $USER` and `sudo incus admin init --auto`, and a new login), and in no
base repository of the RHEL family.

---

## The loop

| Step | Command | What it does |
| --- | --- | --- |
| 1 | `dsoxlab list-labs` | Browse the catalog. `--section`, `--level`, `--type`, `--bloc` narrow it down |
| 2 | `dsoxlab use <section>/<level>` | Pin an active context, so the next commands stop asking |
| 3 | `dsoxlab show <id>` | Skills, runtime, estimated time, status |
| 4 | `dsoxlab course <id>` | The whole lesson; `--next` serves it one section at a time |
| 5 | `dsoxlab run <id>` | Prepare the environment and open a session in it |
| 6 | `dsoxlab challenge <id>` | The mission you have to accomplish |
| 7 | `dsoxlab hint <id>` | The next hint, at a cost in points |
| 8 | `dsoxlab check <id>` | Run the tests, compute the score, record it |
| 9 | `dsoxlab submit <id>` | Same, then close the session for good |
| 10 | `dsoxlab reset <id>` / `clean <id>` | Start over, or tear the environment down |

Once a lab is active in the session, the id becomes optional: `dsoxlab check`
knows which lab you are in.

`dsoxlab next` recommends what to do next in the active context, `dsoxlab
progress` shows where you stand bloc by bloc, and `dsoxlab scores` lists your
history.

### What `run` actually opens

A `shell` lab hands you a sub-shell in the lab's work directory, on your own
machine. A `vm` lab provisions or reuses the machines the catalog declares and
opens an SSH session on the target. Either way you leave it by typing `exit`,
and `dsoxlab check` works from inside that session as well as from outside.

---

## Reading the course

Two commands, two different things:

- **`dsoxlab course`** shows the lesson shipped with the lab, in the terminal.
- **`dsoxlab guide`** prints the address of the lab's online guide, which
  renders exactly as published once you open it, with its images and
  navigation. `--open` opens it in your browser: dsoxlab never navigates on its
  own, since the address comes from the catalog. `--print` is kept for scripts
  and means the same as the default.

Both `course` and `challenge` go through a pager as soon as their output is
taller than the terminal, so a long course stays readable without depending on
the scrollback. Pipes and redirections are never paged: they receive the full
text.

```bash
DSOXLAB_PAGER='bat --plain' dsoxlab course   # pick your pager (default: less -RFX)
dsoxlab course --no-pager                    # dump everything at once
dsoxlab course > course.txt                  # never paged: plain text
```

---

## Your score

The score starts at **100** — or at whatever total the lab's
`challenge/hints.yaml` declares — and every hint you take costs points. `check`
computes the final score, records it, and `scores` shows the history.

A lab that declares `exam_passing_score` is an exam: `submit` renders a
**pass or fail verdict** against that mark, expressed as a percentage of the
lab's own total.

Tests read the **state of the system**, not the commands you typed. There is no
credit for having run the right command, and no penalty for reaching the same
state another way.

### What `check` shows you, and why it depends on the lab

A lab teaches, an exam grades. They cannot tell you as much as each other, and
this is not a verbosity setting: the **type of the lab** decides, and an author
may force it with `feedback:` in the `lab.yaml`.

| What you are playing | What `check` shows of an unmet criterion |
| --- | --- |
| a lab (`feedback: full`) | the label, **and the whole message** its author wrote, with the fix it names |
| a challenge (`first-line`) | the label and the **first line** of that message, no more: a challenge must not hand back the solution along with the failure |
| an exam (`verdict`) | the label and the verdict, **no message at all** |

On an exam, **`-v` and `--json` give nothing more**, and they say so rather than
stay silent. The detail does not exist for an exam; it is not hidden behind an
option. Every exam is concerned: a `capstone` lab, and any lab declaring an
`exam_passing_score`.

### "Not evaluated" is not "failed"

A criterion can come back **not evaluated**: the machine could not check it,
because a fixture failed or the tests could not be collected. It is then shown
with a `?` and that mention, never with the red cross of a failure:

```text
What is left to do, according to the tests:
  ✘ the answer file exists
      reponses/cours.txt is missing. The word is in: dsoxlab course …
  ? persistence across a reboot (not evaluated: check impossible)
```

The two lines call for opposite moves: fix your work for the first; run
`dsoxlab check` again for the second, and look at your own machine if it comes
back. This distinction holds for all three display policies.

The extreme case exists too: when **nothing** could be measured, no score is
computed and **nothing is recorded**. An absence of measurement is not a zero,
and both `check` and `submit` then exit with code `1`: there is nothing to
conclude from a measurement that did not happen.

### `-v` goes before the command

It is a **global** option, read before the subcommand exists:

```bash
dsoxlab -v check my-lab      # works
dsoxlab check my-lab -v      # "No such option: -v", exit code 2
```

---

---

## Handing your result over

A catalog may declare a **learning portal**. When it does, `submit` ends with a
link that carries your result:

```text
Portal declared by this catalog:
  formation.example.org

Nothing has been sent by dsoxlab. Open or copy this link to add the result:
https://formation.example.org/my-learning/#dsoxlab=eyJzY2hlbWEiOiJkc294…
```

Nothing is sent and nothing is opened: you open the link where your browser is,
which need not be the machine running the lab. The link is shown after a failed
attempt too, because a proof states what happened.

Without a portal, or when a link is not practical, the same proof exists as a
file. It carries your scores and nothing about your machine — no path, no
hostname, no name:

```bash
dsoxlab export --lab <id> -o proof.json   # the last attempt of one lab
dsoxlab export -o history.json            # everything recorded in this catalog
```

What the document contains, field by field, is on [the machine
output](./machine-output.md#export).

### Or an account, when the catalog declares one

A catalog may go further and declare an **account to synchronize with**. Then
three commands exist, and they are the only ones that talk to it:

```bash
dsoxlab login     # sign in, once
dsoxlab push      # send your recorded attempts
dsoxlab logout    # forget the session on this machine
```

Nothing is sent until you type `push`. `check` and `submit` record locally and
send nothing, as before. The first time a `check` or a `submit` records an
attempt on your machine, in a terminal, dsoxlab reminds you of these commands,
once, with `dsoxlab push --dry-run` to see first what would be sent. It does not
show it again, and it sends nothing.

`push` merges: it reads what the account already holds, adds what it does not,
and **writes nothing at all** when the account is already exactly up to date —
it says so rather than burning a revision. It also reports what it did not
send, and why.

`login` opens the portal's sign-in page in your browser, as a standard OAuth
flow with PKCE. Over SSH, or whenever no browser can be reached, `--no-browser`
prints the URL for you to open elsewhere and asks you to paste back the address
you land on. The portal decides the shape of that return, so the message says
which one to expect.

The session is kept in `~/.local/state/dsoxlab/sessions/`, one file per portal,
readable by you alone (mode `0600`). It is bound to the portal that issued it:
another catalog, even one declaring the same issuer, cannot use it. `logout`
deletes the file; it does not revoke anything on the portal's side, which is
done from your account.

## Language

Every message exists in English and French.

```bash
DSOXLAB_LANG=fr dsoxlab list-labs     # for one call
dsoxlab use linux --lang fr           # persistently, for this catalog
```

Priority: `DSOXLAB_LANG` > the catalog's context file > the system `LANG` > `en`.

---

## Where your progress lives

In the catalog itself: `<catalog>/.dsoxlab.db` for scores and hints,
`<catalog>/.dsoxlab-context.json` for the active context. Progress is therefore
**per catalog**, and copying the catalog directory copies your history with it.
The full list of locations is on [Where dsoxlab writes](./files.md).

---

## When something goes wrong

- **`dsoxlab doctor`** says what this catalog needs and what is missing, in two
  tables: what blocks you here, and what is merely informational.
- **`dsoxlab support`** produces an anonymised diagnostic report, ready to paste
  into an issue (no personal path, no public address). `--json` for the same
  content as a machine document.
- **The log is always written**, whatever the verbosity, to
  `~/.local/state/dsoxlab/dsoxlab.log`. There is no need to replay a command to
  find out what it did. `-v`, `-vv` and `--debug` only change what reaches your
  terminal.

Four exit codes are worth recognising:

| Code | Meaning |
| --- | --- |
| `1` | The command ran, and the answer is no: a failing test, an unknown lab id. It is about your work, not your setup |
| `2` | The command could not run: no infrastructure yet, a fixture missing from the lab. Something has to be prepared, and the message says what |
| `7` | Another dsoxlab command is already writing in this catalog. The message names it. Wait for it, or close the other terminal |
| `130` | You interrupted the command (Ctrl-C). The message says how to resume |

[The full list](./exit-codes.md) matters to a script, not to you.

**An upgrade that removed the `dsoxlab` command.** Before 0.13.10,
`doctor --fix` could leave files owned by root inside dsoxlab's own install.
The next `uv tool upgrade dsoxlab` or `uv tool install --reinstall` then stops
on `Permission denied` and leaves no `dsoxlab` command. Give the files back to
your account, then install again:

```bash
sudo chown -R "$USER": "$(uv tool dir)/dsoxlab"
uv tool install --reinstall dsoxlab
```

---

## Staying up to date

dsoxlab checks once a day whether a newer version exists on PyPI and says so at
the end of a command, on standard error. Offline, it stays silent.

```bash
uv tool upgrade dsoxlab            # or: pipx upgrade dsoxlab
DSOXLAB_NO_UPDATE_CHECK=1 …        # silence the check
```

---

## Going further

- [Every command, generated from the CLI itself](./commands.md)
- [Where dsoxlab writes](./files.md)
- [Writing your own catalog](./catalog-author.md)
- [Running the machines a `vm` lab needs](./trainer.md)
- [The appliance](./appliance.md), if installing the tool is not an option

## Immersive mode and learning workspace (beta)

`dsoxlab tui` and `--immersive` are in beta: they are tested and supported,
and their keys and screens may still change between versions. Every lab
also runs without them, from the command line.

Install [Zellij](https://zellij.dev/) on the workstation running dsoxlab, not in
the VM: `dsoxlab doctor --fix --zellij` installs the version tested with dsoxlab,
0.46.1, without sudo (Linux only). dsoxlab refuses a Zellij older than 0.45.1.
On 0.45.1, the panes the workspace opens (Ansible traces, installation check,
support report, sign-in, adding a catalogue) never show: run
`dsoxlab doctor --fix --zellij` again to move to 0.46.1. From an interactive terminal outside an
existing Zellij session:

```bash
dsoxlab start --immersive       # suggested next lab, prerequisites and VM
dsoxlab start <id> --immersive  # selected lab, prerequisites and VM
dsoxlab run <id> --immersive    # VM already available
dsoxlab run <id> --target <target> --immersive
```

Click the titles of the stacked Challenge, Course and Check panes on the left.
The work terminal on the right stays available when you switch documents.
F6 changes focus; F10 closes the workspace. Usual Ctrl shortcuts in Vim are
passed to the terminal; F6 and F10 are reserved. Results are not automatically
sent to a portal.

**Keys of the workspace.** F6 moves the focus between the course column and the
terminal, F7 and F8 move up and down inside a column, **F9 opens a second
terminal** (floating, same directory and same SSH connection as the first one;
`exit` closes it; only in a lab started on its own with `--immersive`: in the
learning workspace, where several labs share one session, F9 is not bound and the
bottom bar does not offer it, so open a terminal from the lab tab itself). In the course panel: arrows or `j` `k`
move one line, Page Up/Down, Space and `b` move one screen (minus two lines), the
wheel moves three lines per notch, Home and End jump to the ends.

**Splitting the terminal.** The "s Split the terminal" button, in the bar
above a lab's terminal, opens a "Terminal 2" below the first one, with the same
session: the same folder for a shell lab, the same SSH connection for a VM lab.
You edit a file at the top and type your commands at the bottom. `exit` closes
the bottom terminal. This button also works in the learning workspace, where F9
is not bound.

**Help.** The "? Help" button, at the top right of every screen, opens the full
help: what DSOXLab is, how a lab works, getting started, copy and paste, the
split terminal, the keys and a "when something goes wrong" table. In the
learning workspace, the `?` key opens it too. Esc or `q` closes it. The dsoxlab
version shows just left of the button.

**Leaving.** The same three keys mean the same thing on every screen:

| Key | Where | Effect |
| --- | --- | --- |
| `q` | learning workspace | quit DSOXLab |
| Alt+q | in a lab | go back to the learning workspace; the lab stays open in its tab |
| Alt+w | in a lab opened from the learning workspace | close the tab of this lab |
| F10 | everywhere | quit DSOXLab; in the learning workspace, a confirmation names the program still running in a lab terminal |
| Esc | everywhere | go back one step, close a window, cancel |

A lab started with `--immersive` from the command line has no learning workspace to go
back to: there, Alt+q quits like F10. The bar at the bottom of the screen always
says what Alt+q does in the current session.

**Views and actions of a lab.** `1`, `2` and `3` (or Tab) switch between Course,
Challenge and Results. The other keys are actions, drawn as key caps: `4` checks
the lab (it runs the verification and grades it), `g` opens the online guide,
`h` asks for a hint, `?` opens the help. When a page could not be loaded, it says
so and `R` runs the command again.

**Hints.** Press `h` in the course panel. A window announces the cost of the next
hint and what you already spent; nothing is charged yet. Press `o` (or `y`) to see
the hint and pay for it, any other key to cancel. Hints cannot be read again in
the panel once closed: the engine only gives the next one.

**Mouse and clipboard.** Zellij captures the mouse, so the right click of your
console no longer pastes the clipboard. Hold Shift while you click or use
Ctrl+Shift+V to paste as usual. The pane under the mouse takes the focus, so the
text lands in the terminal you point at, not in the course. In the course, a
click on a command copies it, and dragging over the lines of a code block copies
them. To give the mouse back to the console, start with
`DSOXLAB_IMMERSIVE_MOUSE=0`: the panel buttons then answer to the keyboard only
(`n p v s / f`).

**WSL.** Use Windows Terminal rather than the standard Windows console (`cmd`):
the standard console draws emoji as boxes and may print raw text where it does not
understand a terminal sequence. dsoxlab warns you when it sees WSL without
Windows Terminal. The course panel drops emoji from the prose (code blocks are
kept as written). If a terminal freezes: Ctrl+Q after a stray Ctrl+S; otherwise,
from a second WSL window, `zellij list-sessions` then
`zellij kill-session <name>`, and `dsoxlab resume`.

Select the Check pane and press Enter to explicitly run validation. Enter also
re-runs an exited command. Use the usual pager keys in reading panes (arrows,
Page Up/Down, q). The catalog and grading engine stay on the workstation; no
course files, tests or credentials are installed in the VM.

The prototype supports shell labs (in their work directory), local VM sessions (at the catalog root), and SSH sessions on KVM and Incus. For multi-host labs, additional stacked terminals correspond only to the hosts of the selected target and its roles. Click their titles to switch.
It neither installs Zellij nor changes your personal configuration. Omit
--immersive to return to the ordinary CLI.

### Manual acceptance test

1. Play a VM lab on KVM and repeat on Incus.
2. Read the brief and course, then edit a file with Vim in SSH.
3. Check Ctrl-W, Ctrl-C and Escape in Vim; switch panes without losing SSH.
4. Run checks twice and verify results and history on the workstation.
5. Close with F10 and verify that the VMs and results remain available.
6. Repeat with another --target and verify SSH and check address the same VM.
7. Test a shell lab, local VM session and multi-host lab; verify cwd, opened hosts and validation.

With `start --immersive`, the Zellij preflight runs before context changes, diagnostics and provisioning.

## Resume a lab without resetting it

After preparing a lab with `start` or `run`, leave the terminal and return to the same catalog:

```bash
dsoxlab resume
dsoxlab resume --immersive
```

Resume opens a **new session** in the last prepared environment. It never replays setup.yaml, starts services or provisions infrastructure. Working files and recorded results remain in place. Immersive mode rebuilds the lab layout including SSH roles; it does not restore terminated Vim processes or terminal buffers.

A local XDG state marker records the lab, target and provider. Any change to the Terraform state causes a conservative refusal, even if unrelated to the lab. Required hosts must pass the existing SSH reachability probe, which may refuse private hosts reachable only through a bastion. Shell labs must retain their original working directory. Declared services must still be running.

Only the last active lab prepared with this version can be resumed. Another run, clean, reset or destroy invalidates the marker before modifying the environment, even if that operation later fails. Resume never changes the target or provider automatically. Missing or changed environments are refused rather than rebuilt. This marker cannot prove that external changes did not occur.
