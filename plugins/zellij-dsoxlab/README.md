# DSOXLab UI for Zellij (experimental)

This optional local plugin replaces the three document/check panes of the
immersive workspace with one interactive panel. The SSH terminal remains
independent. No plugin is downloaded or loaded unless explicitly selected.

## Build and test

Use Rust stable and Zellij 0.44.3 for the first compatibility test:

```sh
rustup target add wasm32-wasip1
cargo test --manifest-path plugins/zellij-dsoxlab/Cargo.toml
cargo build --manifest-path plugins/zellij-dsoxlab/Cargo.toml --release --target wasm32-wasip1
export DSOXLAB_ZELLIJ_PLUGIN="$(pwd)/plugins/zellij-dsoxlab/target/wasm32-wasip1/release/dsoxlab-ui.wasm"
uv tool install --editable .
```

From an installed VM lab catalog:

```sh
dsoxlab start --immersive
# or choose a lab explicitly
dsoxlab start <id> --immersive
```

Grant RunCommands to the locally built plugin only. Click Mission, Course
or Check, or focus the left pane with F6 and press 1, 2 or 3. Use arrows,
Page Up/Down or the mouse wheel to scroll. F10 closes the workspace.
The first screen loads the challenge, never the checks. Checks are explicit,
one at a time. A nonzero check exit status with a valid measured JSON result
is displayed as a failed validation, not a transport failure. A verdict-only
lab never displays criteria or numeric scores; unknown feedback policy or
malformed JSON fails closed. No check output or stderr is dumped into the UI.

To revert:

```sh
unset DSOXLAB_ZELLIJ_PLUGIN
dsoxlab start --immersive
```

## Security and scope

The plugin requests only RunCommands (a powerful Zellij permission, not an
OS-level command whitelist). Its own code restricts invocations to course,
challenge and check on the explicit lab and target. Arguments are passed as
an array, not through a shell. The Python interpreter path, catalog, locale
and target come from the host-generated layout. No network permission,
automatic check, push, hint, or VM provisioning is added. Do not select WASM
files from untrusted sources. The header check is only a format check, not
signature or provenance verification.

The Rust source is pinned to zellij-tile 0.44.3. The prototype does not yet
bundle the WASM or lock all transitive Cargo dependencies; commit a generated
Cargo.lock and implement a reproducible signed release before distribution.
The plugin is currently plain-text, not a full Markdown renderer.

## Acceptance checklist

- Build the WASM and run Rust/Python tests.
- Open a real Zellij 0.44.3 workspace on KVM and Incus.
- Deny permission and ensure no plugin command runs; grant and inspect mission.
- Read a long course, scroll and switch to SSH, test Vim keys.
- Run a passing, failing and not-measured check, then a verdict-only exam.
- Confirm the same explicit target is used by SSH and validation.
- Close and ensure the lab remains available; repeat without the environment variable.

API references: https://zellij.dev/documentation/plugin-api-commands,
https://zellij.dev/documentation/plugin-api-events and
https://zellij.dev/documentation/plugin-api-configuration.html.
