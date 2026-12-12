## Welcome to DSOXLab

DSOXLab is the tool that runs the labs of the stephane-robert.info courses:
Linux, Ansible, Kubernetes, Terraform, containers and more. A lab is a
hands-on exercise on a real system: your own machine, or a virtual machine
that DSOXLab prepares for you.

You are in the **learning workspace**. It brings together, in a single
terminal window, the lab's course, a terminal to work in and the check of your
work.

## What you get from it

- **Practise, not just read.** Every idea of the course is done in a real
  terminal.
- **Know where you stand.** The check tells you what is done and what is
  missing.
- **Be judged on the result.** The tests look at the state of the system, not
  at the commands you typed. Another method that reaches the same result is
  accepted.
- **Start again safely.** A lab can be reset as many times as you want.

## How a lab works

Every lab follows the same steps:

1. **The course** shows you the moves, with exercises to do in the terminal.
2. **The challenge** gives you a mission to complete on your own, with what you
   just learned.
3. **The check** runs tests on your machine and gives you a grade.

The grade starts at 100 points. A hint gets you unstuck, but costs a few
points. You can check as many times as you want.

## Getting started

In a terminal, type:

```text
dsoxlab tui
```

The learning workspace opens on six tabs:

| Tab | What it is for |
|---|---|
| `1` Catalogs | pick a course: `i` installs it, `a` activates it, `u` updates it. If it offers several providers, `m` picks the one its machines run on |
| `2` Labs | the labs of the active course: `s` starts a lab, `r` resumes the current one, `v` submits it, `z` resets it, `x` cleans it |
| `3` Search | search a lab in every installed catalog, with `/` |
| `4` Settings | your preferences, the language included. `Enter` edits the value: `↑` `↓` picks it when the list is closed |
| `5` Logs | the traces of machine preparations, useful when something goes wrong |
| `6` Resources | the state of the computer as gauges (CPU, memory, load, disks), then the machines and containers dsoxlab runs on it, all catalogs together. `↑` `↓` picks a resource, `a` stops it, `p` pauses it, `s` starts it, `d` destroys it after a confirmation. `R` refreshes, `Esc` closes |

Pick a lab with the arrow keys, then `s`. The lab opens in a new tab. `Alt+q`
brings you back to the learning workspace, and the lab stays open.

You can also open a single lab from the command line:
`dsoxlab start <lab> --immersive`.

## The lab screen

```text
┌─ Header: the open lab ────────────────────────────── ? Help ─┐
├─ Course ────────────────────┬─ v Paste   s Split ────────────┤
│ 1 Course  2 Challenge  3 Res│ Local terminal                 │
│ 4 Check  g  h  ?            │ $ _                            │
│                             │                                │
│ The course text, with its   │ The terminal where you type    │
│ command blocks.             │ your commands.                 │
│                             │                                │
├─────────────────────────────┴────────────────────────────────┤
│ Bottom bar: the useful keys                                  │
└──────────────────────────────────────────────────────────────┘
```

- **At the top**, the name of the lab and the help button.
- **On the left**, three views: `1` the course, `2` the challenge, `3` your
  results.
- **On the right**, the work terminal. For a lab on a virtual machine, it is
  already connected to that machine.
- **At the bottom**, the keys you use most.

## Your first lab, step by step

1. **Read the course** (`1`). Do the exercises in the terminal, on the right.
   The course tells you what to type and what to look at in the output.
2. **Read the challenge** (`2`). It says what to obtain, without giving you the
   commands.
3. **Work in the terminal.** You can split the terminal to have an editor at
   the top and your commands at the bottom.
4. **Check** with `4`. The tests run, then the Results view appears.
5. **Read your results** (`3`). Each criterion is passed or not. Fix what is
   missing, then check again.
6. **Stuck?** `h` offers a hint. Its cost is shown before you accept.

## Copy and paste code

In the course, each command block carries two coloured buttons:

```text
╭─ bash ──────────────────────────── copy  paste ─╮
│ ls -l /etc                                      │
╰─────────────────────────────────────────────────╯
```

| Move | Effect |
|---|---|
| **copy** button | copies the whole block to the clipboard |
| **paste** button | sends the block to the terminal |
| click on a code line | copies that line |
| drag over several lines | copies those lines |
| `v`, or **Paste the copied code** above the terminal | sends the copied code to the terminal |

In the terminal, select text with the mouse: it is copied. To paste it, use
**Ctrl+Shift+V**, or **Shift+right-click**. A plain right-click does not
paste: the learning workspace uses the mouse.

Three things to know:

- **Text goes to the pane under the mouse.** Point at the terminal before
  pasting.
- **A text of several lines** is not sent directly: it goes to the clipboard,
  and you paste it with Ctrl+Shift+V.
- **Copying is not learning.** The courses often ask you to write the command
  yourself: that is on purpose.

## Split the terminal

The **s Split the terminal** button, above the terminal, cuts it in two. The
new terminal opens below, in the same folder. For a lab on a virtual machine,
it is connected to the same machine.

```text
Before                        After
┌─ v Paste   s Split ─────┐   ┌─ v Paste   s Split ─────┐
│ Local terminal          │   │ Local terminal          │
│ $ _                     │   │   GNU nano  notes.txt   │
│                         │   │ my first line           │
│                         │   ├─────────────────────────┤
│                         │   │ Terminal 2              │
│                         │   │ $ cat notes.txt         │
└─────────────────────────┘   └─────────────────────────┘
```

An example:

1. In the top terminal, open a file: `nano notes.txt`.
2. Click **Split the terminal**.
3. In the bottom terminal, look at the file: `cat notes.txt`.
4. Go back to the top, change the file, save with Ctrl+O, then run `cat` again
   at the bottom.

Move from one terminal to the other with a click, or with F7 and F8. To close
the bottom terminal, type `exit` in it.

## Check and read your results

`4` runs the check. It may take a few seconds, while the tests run on the
lab's machine.

The **Results** view (`3`) shows your grade and each criterion:

- **passed**: this point is fine;
- **not passed**: the message says what is missing, without giving the answer;
- **not evaluated**: the test could not run, it is not your mistake.

In an exam, only the verdict is shown: passed or not passed.

## Hints

`h` opens a window that shows the cost of the next hint and what you have
already spent. Nothing is charged yet. Type `o` to see the hint and pay for
it, any other key to cancel.

## Moving around

| Key | Effect |
|---|---|
| `1` `2` `3`, Tab | Course, Challenge, Results |
| ↑ ↓, wheel | scroll the course |
| Page Up, Page Down | one page at a time |
| `/` | search a word, Enter for the next one |
| `n` `p` | next or previous section, when the course has some |
| F6 | move from the course to the terminal, and back |
| F7 F8 | pane above, below |
| F5 | put the pane in full screen, or restore it |
| F3 F4 | shrink or enlarge the pane |

The pane under the mouse takes over: just point at the one you want to type in.

## Several labs at once

Each lab opened from the learning workspace has its own tab.

| Key | Effect |
|---|---|
| Alt+q | back to the learning workspace; the lab stays open |
| Alt+w | close the lab's tab |
| F10 | quit DSOXLab. If a program still runs in a lab terminal (an editor, for instance), DSOXLab names it and asks first |

## Your account

Some catalogs offer an account on their site. In the learning workspace, the
**Account** tab shows a green badge when you are signed in, red otherwise. `l`
signs you in, `p` sends your results, `o` signs you out. The account is
optional: every lab can be played without it.

## When something goes wrong

| What you see | What to do |
|---|---|
| the paste does not reach the terminal | point at the terminal with the mouse, then Ctrl+Shift+V |
| a command does not give the prompt back | Ctrl+C in the terminal |
| you damaged a lab file | in the terminal: `dsoxlab reset <lab>` |
| the check says "not evaluated" | run it again; if it persists, open the Logs tab |
| the screen is too small | F5 puts the pane in full screen |
| you are lost | Alt+q goes back to the learning workspace |

For a diagnosis of your installation: `d` in the learning workspace, or
`dsoxlab doctor` in a terminal.

## Going further

- `g` opens the lab's guide on the site, with its diagrams and screenshots.
- Every command also exists on the command line: `dsoxlab --help`.

## Close this help

Esc, `q`, or the **Close** button at the top.
