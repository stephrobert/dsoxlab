# dsoxlab demo: the learning workspace.
# Regenerate from the repo root:  vhs docs/demo.tape
# Requires uv and Zellij on the PATH (`dsoxlab doctor --fix --clients` installs
# Zellij), plus network access: the tape installs dsoxlab 0.13.2 from PyPI and
# the applications-ia catalog in a throwaway directory under ~/.cache.
# The README GIF is recorded as a `student` account in a throwaway container,
# so that no path of the recording machine shows on screen.
Output docs/demo.gif

Set Shell "bash"
Set FontSize 14
Set Width 1400
Set Height 820
Set Padding 16
Set Theme "Catppuccin Mocha"
Set TypingSpeed 60ms

# Hidden setup: throwaway XDG directories, one official catalog, a plain
# prompt for the lab terminal. Nothing touches the real dsoxlab state.
# Ctrl+G in the lab terminal gives the focus to the course panel: a learner
# presses F6, which vhs cannot send.
Hide
Type "export DEMO=$(mktemp -d -p ~/.cache dsoxlab-demo.XXXXXX) DSOXLAB_LANG=en"
Enter
Type "UV_TOOL_DIR=$DEMO/tools UV_TOOL_BIN_DIR=$DEMO/bin uv tool install -q dsoxlab==0.13.2 && export PATH=$DEMO/bin:$PATH"
Enter
Type "export XDG_DATA_HOME=$DEMO/data XDG_STATE_HOME=$DEMO/state XDG_CACHE_HOME=$DEMO/cache XDG_CONFIG_HOME=$DEMO/config"
Enter
Type "cat > $DEMO/rc <<'EOF'"
Enter
Type `PS1='$ '`
Enter
Type `bind -x '"\C-g": zellij action move-focus left'`
Enter
Type "EOF"
Enter
Type `printf '#!/bin/sh\nexec bash --noprofile --rcfile %s -i\n' $DEMO/rc > $DEMO/sh && chmod +x $DEMO/sh && export SHELL=$DEMO/sh`
Enter
Type "dsoxlab catalog add applications-ia >/dev/null && dsoxlab catalog use applications-ia >/dev/null && cd $DEMO && export PS1='$ ' && clear"
Enter
Sleep 20s
Show

Type "dsoxlab tui"
Sleep 600ms
Enter

# Zellij asks once for the plugin's permissions, in a throwaway cache.
Hide
Sleep 10s
Type "y"
Sleep 5s
Show

# Catalogs, the full help (? key, or the ? Help button at the top right),
# then the labs of the active catalog.
Sleep 2500ms
Type "?"
Sleep 3500ms
Escape
Sleep 1500ms
Type "2"
Sleep 2500ms
Down 3
Sleep 1200ms
Up 3
Sleep 1200ms

# Start the selected lab: confirm, then the lab opens in its own tab.
Type "s"
Sleep 2000ms
Enter
Sleep 3s
Hide
Sleep 19s
Show

# The course on the left, the terminal on the right, already in the lab's
# work directory.
Sleep 2500ms
Type "ls"
Enter
Sleep 2000ms
Type "python3 classify.py"
Enter
Sleep 4000ms

# Split the terminal: a click on "s Split the terminal", above the terminal,
# opens a second terminal below in the same folder. vhs cannot click: the click
# is sent as the mouse sequence a terminal emits (row 6, column 106 at this
# size), each sequence typed at once so Zellij reads it as one event.
Type@0ms `[<0;106;6M`
Sleep 200ms
Type@0ms `[<0;106;6m`
Sleep 3000ms
Type "ls"
Enter
Sleep 2500ms

# Over to the course panel: the challenge, then check the lab.
Ctrl+G
Sleep 1200ms
Type "2"
Sleep 3500ms
Type "4"
Sleep 9s

# Back to the learning workspace, clean the lab, quit.
Alt+q
Sleep 2500ms
Type "x"
Sleep 2000ms
Enter
Sleep 10s
Type "q"
Sleep 1500ms
