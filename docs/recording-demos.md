# Recording the demos and screenshots

**Audience:** you maintain dsoxlab and need to redo the README's animated demo,
or screenshots of the learning workspace for an article, after a change to the
interface.

**Language:** [English](./recording-demos.md) · [Français](./recording-demos.fr.md)

Everything is filmed with [vhs](https://github.com/charmbracelet/vhs), which
drives a real terminal and saves a GIF, a video or PNG screenshots. The
workspace runs in Zellij, so nothing is faked: what you see is what a learner
gets.

## The README demo

```bash
vhs docs/demo.tape        # from the repository root, writes docs/demo.gif
```

`docs/demo.tape` needs `uv`, Zellij and network access. In a throwaway
directory under `~/.cache`, it installs the published dsoxlab version and the
`applications-ia` catalog. Your own dsoxlab state is never touched. Change the
version in the tape (`uv tool install dsoxlab==…`) after each release.

## Clicking: vhs cannot, so send the mouse sequence

Some actions only exist as a button, such as "Split the terminal". vhs has no
click command. A terminal reports a click to the program as an SGR mouse
sequence, and vhs can type that sequence:

```text
Type@0ms `<ESC>[<0;COL;ROWM`
Sleep 200ms
Type@0ms `<ESC>[<0;COL;ROWm`
```

- `<ESC>` is the real escape byte (0x1B) written into the tape file. Write the
  tape with a small script so that the byte is not lost.
- `M` is the press, `m` the release. `COL` and `ROW` count from 1, in terminal
  cells.
- `@0ms` is required. At the normal typing speed, Zellij receives the escape
  byte alone, reads it as the Escape key, and the rest lands in the terminal as
  text.

## Finding where to click

Positions depend on the size (`Width`, `Height`, `FontSize`, `Padding`). Measure
them once for a given size:

1. Copy the tape, stop it after the screen you need, and add
   `Output measure.txt`. vhs then also writes the screen as text, one frame
   after the other.
2. In the last frame, find the label (for instance `Split the terminal`). Its
   line number is the row, and its display width up to the label, plus one, is
   the column. Count wide characters as two cells.
3. Put these numbers into the click.

## Screenshots

`Screenshot "name.png"` saves the current screen. Quote the file name: vhs
refuses a name starting with a digit or holding a dash.

For an article: 1920x1080, `FontSize 22`, `Padding 48`, interface in English
(`DSOXLAB_LANG=en`). Before each run, clean the lab
(`dsoxlab clean <lab> --yes`). Otherwise the workspace offers to resume the lab
instead of starting it, and the rest of the tape goes to the wrong screen.

## Checking the result

A tape that runs to the end proves nothing about what it filmed. Extract frames
and look at them:

```bash
ffmpeg -i docs/demo.gif -vf fps=1/3 frame%02d.png
montage frame*.png -tile 4x6 -geometry 480x281+2+2 contact-sheet.png
```

Check that every step shows up: help, labs, the lab tab, the split terminal,
the challenge, the check, the clean. A demo lab's answers may show: the demo is
there to explain how a lab works.

## Pitfalls already met

| Symptom | Cause | Fix |
| --- | --- | --- |
| The click prints `0;95;6M…` in the terminal | the sequence was typed letter by letter | `Type@0ms` |
| The lab does not open, `start … exit 2` | `start` requires git, missing from a minimal image | install git where you film |
| "Resume the lab" instead of "Start the lab" | the lab was still active from a previous run | `dsoxlab clean <lab> --yes` before filming |
| `parser: … Invalid command` on `Screenshot` or `Output` | unquoted file name or absolute path | quote it |
| A Zellij session stays behind after a failed run | vhs stopped before F10 | quit it with `zellij kill-session <name>` |
