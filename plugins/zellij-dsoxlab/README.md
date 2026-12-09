# DSOXLab UI for Zellij (experimental)

This optional local plugin replaces the three document/check panes of the
immersive workspace with one interactive panel. The local or SSH work terminals remain independent. No plugin is downloaded or loaded unless explicitly selected.

## Build and test

Use Rust stable and Zellij 0.44.3 for the first compatibility test:

```sh
rustup target add wasm32-wasip1
cargo test --manifest-path plugins/zellij-dsoxlab/Cargo.toml
cargo build --manifest-path plugins/zellij-dsoxlab/Cargo.toml --release --target wasm32-wasip1
python3 scripts/embarquer-plugin.py   # compile and place the plugin in the package
uv tool install --editable .
```

An installed wheel already contains the plugin: no environment variable is
needed. `DSOXLAB_ZELLIJ_PLUGIN=/path/to/dsoxlab-ui.wasm` overrides it to try a
local build.

From an installed lab catalog:

```sh
dsoxlab start --immersive
# or choose a lab explicitly
dsoxlab start <id> --immersive
```

Grant RunCommands to the locally built plugin only. Click Course, Challenge or Results, or focus the left pane with F6 and press
1, 2 or 3 (Tab cycles the views). Press 4 (or click Run check) to start a new graded attempt.
Opening Results only displays the most recent result from this workspace;
it never starts another check. Each view retains its content and scroll
position while the workspace is open. Checks can finish while you read the
course, without forcing a view change.

Use arrows, Home/End, Page Up/Down, the mouse wheel or a click on the right
border to scroll. Alt+q (or F10) closes the workspace. To change course
section, use `dsoxlab course <lab> --next` in the terminal.
The first screen loads the challenge, never the checks. Checks are explicit,
one at a time. A nonzero check exit status with a valid measured JSON result
is displayed as a failed validation, not a transport failure. A verdict-only
lab never displays criteria or numeric scores; unknown feedback policy or
malformed JSON fails closed. No check output or stderr is dumped into the UI.

To go back to the ordinary layout, do not pass `--immersive`.

## Security and scope

The plugin requests only RunCommands (a powerful Zellij permission, not an
OS-level command whitelist). Its own code restricts invocations to course,
challenge and check on the explicit lab and target. Arguments are passed as
an array, not through a shell. The Python interpreter path, catalog, locale
and target come from the host-generated layout. No network permission,
automatic check, push, hint, or VM provisioning is added. Do not select WASM
files from untrusted sources. The header check is only a format check, not
signature or provenance verification.

The Rust source is pinned to zellij-tile 0.44.3. The dedicated Zellij plugin CI workflow tests native Rust logic, builds WASM and publishes the checksum and Cargo.lock as experimental artifacts. If no lockfile is checked in, the workflow generates one before building with --locked. Review and commit that lockfile and implement a reproducible signed release before distribution. The prototype does not yet bundle the WASM in the wheel.
The plugin is currently plain-text, not a full Markdown renderer.

## Acceptance checklist

- Build the WASM and run Rust/Python tests.
- Open a real Zellij 0.44.3 workspace on KVM and Incus; repeat with a shell lab and local VM session.
- Check that role hosts are selectable and alternative target distributions are not opened.
- Deny permission and ensure no plugin command runs; grant and inspect mission.
- Read a long course, scroll and switch to SSH, test Vim keys.
- Run a passing, failing and not-measured check, then a verdict-only exam.
- While a check is running, return to the course; verify that its scroll position survives and results update without a forced navigation.
- Reopen Results several times and verify the number of graded attempts is unchanged.
- Confirm the same explicit target is used by SSH and validation.
- Close and ensure the lab remains available; repeat without the environment variable.

API references: https://zellij.dev/documentation/plugin-api-commands,
https://zellij.dev/documentation/plugin-api-events and
https://zellij.dev/documentation/plugin-api-configuration.html.

## Rich workspace interface

The plugin pane now uses Ratatui 0.30.2, pinned with its default terminal backends disabled. Buttons and text use Paragraph widgets, and progress uses the stock Gauge widget. The widgets render into a Ratatui Buffer; a small adapter serializes the cells to ANSI on stdout for Zellij. Zellij still owns all keyboard/mouse events and terminal lifecycle. No Crossterm raw mode or alternate screen is requested. There are colored tabs, a primary
validation button, disabled controls during checks, course navigation buttons,
a score progress bar, a search field, viewport controls and a help view.

Click the painted buttons or use the existing keyboard shortcuts. Search is
local to the currently loaded document/section: type / or click Search, enter
text, then press Enter or click Next match. The matching lines are highlighted;
no search request reaches the host. Esc closes search or help. Result reading
still does not start a check; scores and criteria remain hidden for
verdict-only labs. The pane must have at least 24 columns and 16 rows; enlarge
it when the compact warning appears. This version does not add a Markdown
parser, file explorer, hints, push, machine management actions or a global
toolbar outside the plugin pane. No additional Zellij permission is requested.

### Preview the actual renderer without Zellij

```sh
cargo run --manifest-path plugins/zellij-dsoxlab/Cargo.toml -- --preview 32 52 mission
cargo run --manifest-path plugins/zellij-dsoxlab/Cargo.toml -- --preview 32 52 course
cargo run --manifest-path plugins/zellij-dsoxlab/Cargo.toml -- --preview 32 52 results
```

These are synthetic demonstration data rendered by the same Ratatui component code
as the WASM; they are not live grading results or screenshots of a running
Zellij session. The CI artifact also contains ANSI versions of the previews.

Manual acceptance: resize the pane, click each button at both widths, try
disabled validation while a check runs, use mouse and keyboard search, verify
no score bar on a verdict-only exam, and focus the real SSH pane to test Vim.

References: https://ratatui.rs/concepts/backends/ and https://docs.rs/ratatui/0.30.2/ratatui/buffer/struct.Buffer.html. The click map uses the same rectangles as the widgets. The output adapter does not interpret catalog text as ANSI, and emits only typed colors/modifiers. Review the CI-generated Cargo.lock before distribution; no new plugin permissions are needed.


## Workspace appearance

The default immersive layout includes a branded header, a full-width status
bar and a 50/50 reader/terminal split. The header uses a terminal-cell raster
derived from the official monochrome flask SVG (see [brand](../../docs/brand.md)).
The header and status bar are passive instances of the same WASM: they receive
no interpreter or repository path and request no permissions. Interactive
actions remain in the reader, with the existing permissions and grading policy.

### Themes and layout

```sh
DSOXLAB_IMMERSIVE_THEME=dark dsoxlab start --immersive
DSOXLAB_IMMERSIVE_THEME=light dsoxlab start --immersive
DSOXLAB_IMMERSIVE_THEME=contrast dsoxlab start --immersive
DSOXLAB_IMMERSIVE_THEME=classic DSOXLAB_IMMERSIVE_LAYOUT=classic dsoxlab start --immersive
DSOXLAB_IMMERSIVE_LAYOUT=reading dsoxlab start --immersive
DSOXLAB_IMMERSIVE_LAYOUT=practice dsoxlab start --immersive
DSOXLAB_IMMERSIVE_LOGO=0 dsoxlab start --immersive
```

Standard gives the reader 50% of the width, reading 65%, practice 35%.
F3/F4 decrease/increase the focused pane, F5 toggles fullscreen, F6–F10 keep
their existing behavior. These are native Zellij resize actions, not named
swap layouts. Classic is recommended for older local WASM overrides that do
not implement header/footer roles. The sidebar is automatically available
on wide readers (92+ columns), and z collapses it. Section headings are
clickable. Hint confirmation uses a centered Ratatui dialog with a compact
fallback. The results pane shows measured history, never a fabricated score.

### Clipboard

Click the copy chip to copy a code block, or select a specific line or inline
snippet. The French copy chip no longer triggers paste. The clipboard backend
is auto-selected from installed wl-copy, xclip, pbcopy or clip.exe on a local
graphical host. OSC 52 remains the fallback for SSH and terminals without a
local backend. Use DSOXLAB_IMMERSIVE_CLIPBOARD=osc52 to retain OSC 52 explicitly.

Use t to choose a destination terminal and v to send a single line to it.
The last focused eligible terminal is retained when the reader takes focus.
The chooser excludes held/exited/suppressed panes; it never runs the snippet.
Single-line direct input does not add a newline, but the receiving program
determines how it interprets keystrokes. By default, multiline snippets or
snippets containing tabs or control characters are copied instead of directly
injected; then use your terminal's paste shortcut. Only opt in with
DSOXLAB_IMMERSIVE_MULTILINE_PASTE=1 if the destination supports bracketed paste.
The c key toggles native text selection; press c again to restore the custom
reader interaction. The behavior of OSC 52 and native selection depends on
the actual terminal/client; test Wayland, X11, WSL and SSH.
No automatic execution or additional permission is introduced.

### Validation

```sh
cargo run --locked -- --preview 32 60 course
DSOXLAB_IMMERSIVE_THEME=light cargo run --locked -- --preview 32 60 course
cargo run --locked -- --preview 36 120 course
cargo run --locked -- --preview 5 120 header
cargo run --locked -- --preview 1 120 footer
```

The released dependency remains locked to zellij-tile 0.44.3. An experimental
CI job builds against the exact upstream Zellij v0.46.1 commit and uploads a
separate lockfile and WASM candidate, without changing production dependencies.
A real Zellij 0.46.1 session is still needed for acceptance.

Global clickable actions, native popup integration and safe named live swap
layouts remain separate improvements. References:
https://zellij.dev/documentation/creating-a-layout.html
https://zellij.dev/documentation/keybindings-possible-actions.html
https://zellij.dev/documentation/plugin-api-commands.html
