mod markdown;
mod ui;
mod theme;
mod brand;
use theme::Theme;
mod dashboard;
mod results;
use results::*;
use markdown::DocLine;
use ui::{strip_terminal, Control, Frame, Style};

use serde::Deserialize;
use std::{collections::BTreeMap, path::PathBuf};
use unicode_width::UnicodeWidthChar;
#[cfg(target_arch = "wasm32")]
use zellij_tile::prelude::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Action {
    Course,
    Challenge,
    Check,
    Guide,
    History,
    Prev,
    Next,
    /// Ask what the next hint costs. Charges nothing.
    Hint,
    /// Reveal the next hint, and be charged for it.
    HintReveal,
}

impl Action {
    fn command(self) -> &'static str {
        match self {
            Self::Challenge => "challenge",
            Self::Course | Self::Prev | Self::Next => "course",
            Self::Check => "check",
            Self::Guide => "guide",
            Self::History => "scores",
            Self::Hint | Self::HintReveal => "hint",
        }
    }

    /// The tab an action fills. Opening the guide changes no tab.
    fn view(self) -> Option<View> {
        match self {
            Self::Challenge => Some(View::Challenge),
            Self::Course | Self::Prev | Self::Next => Some(View::Course),
            Self::Check => Some(View::Results),
            Self::Guide | Self::History | Self::Hint | Self::HintReveal => None,
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
enum View {
    #[default]
    Course,
    Challenge,
    Results,
}

#[derive(Default)]
struct Page {
    text: String,
    scroll: usize,
    max_scroll: usize,
    loaded: bool,
    // Text width the command was asked to render at.
    width: usize,
    // The text is Markdown source, laid out by the reader at render time.
    markdown: bool,
    // Structured last check, shown as a dashboard instead of text.
    result: Option<ResultView>,
    // Position in a course split into sections.
    nav: Option<Nav>,
    // The command behind this page failed: the reader offers to run it again.
    failed: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Nav {
    position: usize,
    total: usize,
    title: String,
}

/// The document `course --json` and `challenge --json` write (schema 1).
#[derive(serde::Deserialize)]
struct DocJson {
    schema: u64,
    markdown: String,
    #[serde(default)]
    section: Option<SectionJson>,
}

#[derive(serde::Deserialize)]
struct SectionJson {
    title: String,
    position: usize,
    total: usize,
}

/// A pane title without the key help that follows ` - `: "Terminal local - F6 …" -> "Terminal local".
fn short_title(title: &str) -> &str {
    title.split(" - ").next().map_or(title, str::trim)
}

fn parse_doc(stdout: &[u8]) -> Option<DocJson> {
    serde_json::from_slice::<DocJson>(stdout).ok().filter(|d| d.schema == 1)
}

/// What to put on the clipboard for lines `from..=to` of a code block: the
/// source as written, minus a leading shell prompt (`$ `) that would not run.
/// The permissions every role of this file asks for: dashboard, lab reader and paste bar.
///
/// Zellij keeps one cached entry per plugin file and REPLACES it with each role's
/// request. Three different lists meant the paste bar's two permissions overwrote
/// the dashboard's seven, and the prompt came back at every launch (measured on
/// Zellij 0.45.1). One list, asked by all, keeps the cached entry stable.
///
/// `RunActionsAsUser` serves the paste bar's split button (`Action::NewTiledPane`).
#[cfg(target_arch = "wasm32")]
const PERMISSIONS: [PermissionType; 8] = [
    PermissionType::RunCommands, PermissionType::ChangeApplicationState,
    PermissionType::OpenTerminalsOrPlugins, PermissionType::ReadApplicationState,
    PermissionType::WriteToClipboard, PermissionType::WriteToStdin,
    PermissionType::MessageAndLaunchOtherPlugins, PermissionType::RunActionsAsUser,
];

/// Choose the terminal pane that receives a paste, among the panes of the
/// plugin's own tab: `(id, is_plugin, is_focused, is_selectable, is_suppressed)`.
fn choose_terminal(panes: &[(u32, bool, bool, bool, bool)], previous: Option<u32>) -> Option<u32> {
    let usable = |p: && (u32, bool, bool, bool, bool)| !p.1 && p.3 && !p.4;
    let mut candidates = panes.iter().filter(usable);
    if let Some(p) = candidates.clone().find(|p| p.2) { return Some(p.0); }
    if let Some(p) = candidates.clone().find(|p| Some(p.0) == previous) { return Some(p.0); }
    // Never silently switch to a different machine after closing a pane.
    if previous.is_some() { return None; }
    let first = candidates.next()?;
    if candidates.next().is_none() { Some(first.0) } else { None }
}

/// The full help of the learning workspace, shown in a floating pane (`help` role).
const HELP_FR: &str = include_str!("aide.fr.md");
const HELP_EN: &str = include_str!("aide.en.md");

/// The full help page: logo, band with a Close button, then the help, scrollable. Drawn by
/// the floating help pane of a lab, and inside the learning workspace's own pane.
pub(crate) fn help_page(frame: Frame, rows: usize, cols: usize, theme: Theme, fr: bool,
                        scroll: &mut usize, max: &mut usize) -> Frame {
    let tr = ui::translator(fr);
    let page = DocPage {
        band: tr("Aide de l'espace de formation", "Learning workspace help"),
        title: tr("Aide", "Help"),
        footer: tr("↑ ↓ molette  défiler   Esc q  fermer", "↑ ↓ wheel  scroll   Esc q  close"),
    };
    doc_page(frame, rows, cols, theme, fr, &page, if fr { HELP_FR } else { HELP_EN }, scroll, max)
}

/// The words around a scrollable document: band, box title and footer.
pub(crate) struct DocPage<'a> {
    pub band: &'a str,
    pub title: &'a str,
    pub footer: &'a str,
}

/// A scrollable Markdown document inside the brand frame, with a Close button: the help,
/// and the resources window of the learning workspace (issue #443).
pub(crate) fn doc_page(frame: Frame, rows: usize, cols: usize, theme: Theme, fr: bool,
                       page: &DocPage, markdown_text: &str, scroll: &mut usize, max: &mut usize) -> Frame {
    let tr = ui::translator(fr);
    let mut frame = Ui::brand_frame(frame, rows, cols, theme, page.band,
        Some(("Esc", tr("Fermer", "Close"), Control::CloseHelp)), "");
    let body = markdown::render_doc(markdown_text, cols.saturating_sub(4).max(1), fr).lines;
    let available = rows.saturating_sub(frame.row().saturating_add(3));
    *max = body.len().saturating_sub(available.max(1));
    *scroll = (*scroll).min(*max);
    let right = if *max > 0 { format!("{}%", *scroll * 100 / *max) } else { String::new() };
    let inner = frame.boxed(page.title, &right);
    if inner > 0 {
        let top = frame.row();
        for line in body.iter().skip(*scroll).take(inner) { frame.inner_spans(line); }
        frame.scrollbar(top, inner, *max, *scroll);
    }
    frame.footer(page.footer);
    frame
}

/// Open the full help in a floating pane: this same plugin file, `help` role. Borderless:
/// the help draws its own frame, and Zellij's border would title the pane with the file path.
/// Shared by the lab header and the learning workspace.
#[cfg(target_arch = "wasm32")]
pub(crate) fn open_help_pane(url: &str, lang: &str, theme: &str) {
    if url.is_empty() { return; }
    let configuration = BTreeMap::from([
        ("role".to_owned(), "help".to_owned()),
        ("lang".to_owned(), lang.to_owned()),
        ("theme".to_owned(), theme.to_owned()),
    ]);
    let place = FloatingPaneCoordinates::new(Some("10%".into()), Some("5%".into()),
        Some("80%".into()), Some("90%".into()), None, Some(true));
    open_plugin_pane_floating(url, configuration, place, BTreeMap::new());
}

/// Terminal the split button cuts in two: the focused terminal of the tab, else the
/// first one. Same tuple as `choose_terminal`.
fn split_target(panes: &[(u32, bool, bool, bool, bool)]) -> Option<u32> {
    let usable = |p: && (u32, bool, bool, bool, bool)| !p.1 && p.3 && !p.4;
    panes.iter().filter(usable).find(|p| p.2).or_else(|| panes.iter().find(usable)).map(|p| p.0)
}

/// The split: a new tiled pane BELOW the focused one, running the lab's own session
/// (same folder for a shell lab, same SSH connection for a VM lab). `None` without a
/// session command: the layout did not provide one, so nothing is offered.
fn split_action(config: &Config, name: &str) -> Option<zellij_tile::prelude::actions::Action> {
    use zellij_tile::prelude::{actions, Direction};
    let (command, args) = config.split_cmd.split_first()?;
    let cwd = (!config.split_cwd.is_empty()).then(|| PathBuf::from(&config.split_cwd));
    Some(actions::Action::NewTiledPane {
        direction: Some(Direction::Down),
        command: Some(actions::RunCommandAction {
            command: PathBuf::from(command),
            args: args.to_vec(),
            cwd,
            ..Default::default()
        }),
        pane_name: Some(name.to_owned()),
        near_current_pane: false,
        borderless: None,
        tab_id: None,
    })
}

/// Direct input is not the same as a clipboard paste. A program may not
/// support bracketed paste; multiline injection is opt-in. Reject all
/// other control characters, including CR, ESC and shell-completion tabs.
fn paste_payload(text: &str, multiline: bool) -> Option<String> {
    if text.is_empty() || text.chars().any(|c| c.is_control() && c != '\n') { return None; }
    if text.contains('\n') {
        multiline.then(|| format!("\x1b[200~{text}\x1b[201~"))
    } else {
        Some(text.to_owned())
    }
}

/// Byte ranges of every case-insensitive occurrence of `needle` in `text`.
fn find_all(text: &str, needle: &str) -> Vec<(usize, usize)> {
    if needle.is_empty() { return Vec::new(); }
    let (low, pin) = (text.to_lowercase(), needle.to_lowercase());
    // A lowercase form of another length would shift the offsets: skip such a line.
    if low.len() != text.len() { return Vec::new(); }
    let mut out = Vec::new();
    let mut from = 0;
    while let Some(i) = low[from..].find(&pin) {
        let (a, b) = (from + i, from + i + pin.len());
        if text.is_char_boundary(a) && text.is_char_boundary(b) { out.push((a, b)); }
        from = b.max(from + 1);
        if from >= low.len() { break; }
    }
    out
}

/// The same line with the given byte ranges of its text in the match style.
fn highlight(line: &DocLine, ranges: &[(usize, usize)]) -> DocLine {
    let mut out: DocLine = Vec::new();
    let mut at = 0usize;
    for (text, style) in line {
        let end = at + text.len();
        let mut cut = at;
        for &(a, b) in ranges {
            let (a, b) = (a.max(at), b.min(end));
            if a >= b { continue; }
            if a > cut { out.push((text[cut - at..a - at].to_owned(), *style)); }
            out.push((text[a - at..b - at].to_owned(), Style::Match));
            cut = b;
        }
        if cut < end { out.push((text[cut - at..].to_owned(), *style)); }
        at = end;
    }
    out
}

fn code_text(lines: &[String], from: usize, to: usize, lang: &str) -> String {
    let (a, b) = (from.min(to), from.max(to));
    lines.iter().skip(a).take(b - a + 1)
        .map(|l| if matches!(lang, "sh" | "shell" | "bash" | "zsh" | "console" | "shell-session") {
            l.strip_prefix("$ ").unwrap_or(l).to_owned()
        } else { l.clone() })
        .collect::<Vec<_>>().join("\n")
}


#[derive(Default)]
struct Ui {
    dashboard: Option<dashboard::Dashboard>,
    config: Config,
    allowed: bool,
    pending: BTreeMap<u64, Action>,
    request_id: u64,
    selected: View,
    pages: BTreeMap<View, Page>,
    notice: String,
    frame: Frame,
    hover: Option<(isize, usize)>,
    help_open: bool,
    // The hint window: asks before a hint is charged.
    hint: Option<HintPopup>,
    score: Option<(u64, u64)>,
    // One line of feedback under the tabs (guide opened, URL to copy...).
    toast: String,
    // The engine withheld details (exam): no outside resource is offered.
    restricted: bool,
    // Last recorded attempts, read from the engine without running a check.
    history: Option<History>,
    history_failed: bool,
    // A check just finished: the recorded history must be read again.
    reload_history: bool,
    // Paste bar only: the reader pane of this tab (it holds the copied text), and a click waiting for the permission.
    reader_id: Option<u32>,
    click_pending: bool,
    split_target: Option<u32>,
    split_pending: bool,
    // The split waits for Zellij to confirm the focus on the lab's terminal: the new pane
    // goes below the FOCUSED pane, and a focus request is applied after an action sent with it.
    split_after_focus: bool,
    split_target_focused: bool,
    split_focus_requested: bool,
    // Help role: scroll position and its bound at the last frame. Header: a click waiting
    // for the permission before opening the help.
    help_scroll: usize,
    help_max: usize,
    help_pending: bool,
    // Code the reader can copy: line index -> source, and the blocks.
    refs: BTreeMap<usize, markdown::CodeRef>,
    blocks: Vec<Vec<String>>,
    block_languages: Vec<String>,
    // Screen rows of the document body at the last frame.
    body_top: usize,
    body_rows: usize,
    // Selected lines of a code block (block, first, last), and a drag in progress.
    sel: Option<(usize, usize, usize)>,
    drag: Option<Drag>,
    // Inline code of the visible document: line -> (first col, end col, text).
    inlines: BTreeMap<usize, Vec<(usize, usize, String)>>,
    inline_sel: Option<(usize, usize)>,
    // Buttons on code block borders: line -> (first col, end col, label).
    chips: BTreeMap<usize, Vec<(usize, usize, String)>>,
    // The terminal pane of this tab, where "paste" writes, and the last text sent.
    terminal: Option<u32>,
    terminals: Vec<(u32, String)>,
    targets_open: bool,
    target_cursor: usize,
    native_selection: bool,
    pasted: String,
    // Table of contents (headings of the visible document) and search.
    query: Option<String>,
    match_idx: usize,
    match_lines: Vec<usize>,
    search_jump: bool,
    // Results filter: 0 all, 1 to redo, 2 not evaluated.
    filter: u8,
    // Short confirmation shown on the box border, and the last copied text.
    copy_note: String,
    copied: String,
}

#[cfg(target_arch = "wasm32")]
fn key_of(key: BareKey) -> Key {
    match key {
        BareKey::Esc => Key::Esc, BareKey::Backspace => Key::Backspace, BareKey::Enter => Key::Enter,
        BareKey::Up => Key::Up, BareKey::Down => Key::Down, BareKey::Home => Key::Home,
        BareKey::End => Key::End, BareKey::Char(c) => Key::Char(c), _ => Key::Other,
    }
}

/// Keys the text modes understand, whatever the host calls them.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Key { Esc, Backspace, Enter, Up, Down, Home, End, Char(char), Other }

/// What a key does in the hint window.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum HintStep { Ignore, Redraw, Reveal }

#[derive(Clone, Copy, Debug)]
struct Drag {
    block: usize,
    anchor: usize,
    anchor_index: usize,
}

#[cfg(target_arch = "wasm32")]
register_plugin!(Ui);

// Render a deterministic demonstration of the real component code outside
// Zellij. This is a developer preview, never a live grading result.
#[cfg(not(target_arch = "wasm32"))]
fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.get(1).map(String::as_str) != Some("--preview") {
        return;
    }
    let rows = args.get(2).and_then(|v| v.parse::<usize>().ok()).unwrap_or(30).clamp(1, 120);
    let cols = args.get(3).and_then(|v| v.parse::<usize>().ok()).unwrap_or(50).clamp(1, 240);
    if let Some(screen @ ("dashboard" | "catalogs" | "settings" | "logs" | "search" | "confirm" | "confirm-clean")) = args.get(4).map(String::as_str) {
        print!("{}", dashboard::Dashboard::preview(rows, cols, screen));
        return;
    }
    let from_file = args.get(5).and_then(|path| std::fs::read_to_string(path).ok());
    let name = args.get(4).map(String::as_str).unwrap_or("");
    let theme = Theme::parse(&std::env::var("DSOXLAB_IMMERSIVE_THEME").unwrap_or_default());
    let lang = std::env::var("DSOXLAB_PREVIEW_LANG").unwrap_or_else(|_| "fr".into());
    let mut demo = demo_reader(name, theme, std::env::var("DSOXLAB_PREVIEW_CHROME").is_ok(), std::env::var("DSOXLAB_PREVIEW_TABS").is_ok(), &lang, from_file.as_deref());
    print!("{}", demo.build_frame(rows, cols).ansi());
}



/// The reader as a learner sees it, with demonstration content: shared by `--preview` and the
/// reference-screen test, so both draw exactly the same thing.
#[cfg(not(target_arch = "wasm32"))]
fn demo_reader(name: &str, theme: Theme, chrome: bool, tabs: bool, lang: &str, from_file: Option<&str>) -> Ui {
    let view = match Some(name) {
        Some("results") => View::Results,
        Some("course") => View::Course,
        Some("challenge") => View::Challenge,
        _ => View::Course,
    };
    let mut demo = Ui {
        config: Config { role: Some(name).filter(|v| matches!(*v, "header" | "footer" | "pastebar")).map(str::to_string).unwrap_or_default(), theme, lab: "linux-systemd-demo".into(), target: "ubuntu".into(),
            title: "DEMONSTRATION Services systemd".into(),
            // A valid configuration, so the preview shows the actions as a learner sees them.
            python: "/usr/bin/python3".into(), root: "/".into(),
            // The layout a lab really gets: chrome panes around the reader, inside a dashboard session.
            global_chrome: chrome,
            tabs,
            lang: lang.into(), ..Config::default() },
        allowed: true, selected: view, score: (view == View::Results).then_some((60, 100)), ..Ui::default()
    };
    let course = "# DEMONSTRATION · Les services systemd\n\nUn **service** est une unité que `systemd` démarre, surveille et redémarre.\n\n## Afficher le statut\n\n```bash\nsystemctl status nginx   # état détaillé\njournalctl -u nginx -n 20\n```\n\n> [!WARNING]\n> Ne désactivez jamais `sshd` sur une machine distante.\n\n| Commande | Effet |\n|---|---|\n| `enable` | démarre au boot |\n| `disable` | ne démarre plus au boot |\n\n- Étape 1 : lire l'état\n  - actif ou inactif\n- Étape 2 : corriger\n";
    let challenge = "# DEMONSTRATION · Réparer le service nginx\n\n**Mission.** Diagnostiquer la panne, corriger la configuration et vérifier la persistance.\n\n1. Diagnostiquer la panne.\n2. Corriger la configuration.\n3. Vérifier la persistance après redémarrage.\n";
    // Developer preview of a real document: --preview ROWS COLS course FILE.md
    let text = match view {
        _ if from_file.is_some() => from_file.unwrap_or(""),
        View::Challenge => challenge,
        View::Course => course,
        View::Results => "",
    };
    let result = (view == View::Results).then(|| ResultView {
        verdict: "DEMONSTRATION · Validation non réussie".into(), passed_status: false,
        passed: 3, total: 5, score: 60, max_score: 100,
        criteria: vec![
            CriterionView { label: "Exécution du hook".into(), state: State::Satisfied, observation: None, cleanup_failed: false },
            CriterionView { label: "Blocage d'une action".into(), state: State::Satisfied, observation: None, cleanup_failed: true },
            CriterionView { label: "Gestion des erreurs".into(), state: State::Unsatisfied,
                observation: Some("Le code de sortie 2 est attendu quand l'entrée est invalide.".into()), cleanup_failed: false },
            CriterionView { label: "Transmission du résultat".into(), state: State::NotEvaluated, observation: None, cleanup_failed: false },
            CriterionView { label: "Journal".into(), state: State::Skipped, observation: None, cleanup_failed: false },
        ],
    });
    demo.pages.insert(view, Page { text: text.into(), loaded: true, markdown: view != View::Results, result, ..Page::default() });
    if Some(name) == Some("failed") {
        let text = failure_text(Action::Course, Some(2), &demo.config.lab, demo.config.fr());
        demo.pages.insert(View::Course, Page { text, loaded: true, failed: true, ..Page::default() });
    }
    demo
}

impl Ui {
    fn page(&mut self) -> &mut Page {
        self.pages.entry(self.selected).or_default()
    }

    fn busy(&self, view: View) -> bool {
        self.pending.values().any(|a| a.view() == Some(view))
    }

    fn select(&mut self, view: View) {
        if self.selected != view {
            self.sel = None;
            self.drag = None;
            self.inline_sel = None;
        }
        self.selected = view;
        // Reading a previous result must not trigger a new graded attempt.
        if !self.page().loaded && !self.busy(view) {
            match view {
                View::Challenge => self.start(Action::Challenge),
                View::Course => self.start(Action::Course),
                View::Results => {},
            }
        }
    }

    fn reserve(&mut self, action: Action) -> Option<u64> {
        if !self.allowed || !self.config.valid() || self.pending.values().any(|a| *a == action) {
            return None;
        }
        if let Some(view) = action.view() { self.selected = view; }
        self.request_id = self.request_id.checked_add(1)?;
        self.pending.insert(self.request_id, action);
        Some(self.request_id)
    }

    #[cfg(target_arch = "wasm32")]
    fn start(&mut self, action: Action) {
        let Some(id) = self.reserve(action) else { return };
        let width = self.content_width();
        let argv = self.config.argv(action);
        let args: Vec<&str> = argv.iter().map(String::as_str).collect();
        let env = BTreeMap::from([
            ("DSOXLAB_LANG".into(), self.config.lang.clone()),
            ("DSOXLAB_TARGET".into(), self.config.target.clone()),
            ("NO_COLOR".into(), "1".into()),
            ("TERM".into(), "dumb".into()),
            // Ask the CLI to lay out at the pane width: no second wrap here.
            ("COLUMNS".into(), width.to_string()),
        ]);
        run_command_with_env_variables_and_cwd(
            &args, env, PathBuf::from(&self.config.root),
            BTreeMap::from([("request_id".into(), id.to_string()), ("cols".into(), width.to_string())]),
        );
    }

    // The Zellij host import is only available to a loaded WASM module.
    // Native tests exercise reservation, routing and response handling directly.
    #[cfg(not(target_arch = "wasm32"))]
    fn start(&mut self, _action: Action) {
        panic!("host commands require a running Zellij WASM plugin");
    }

    fn finish(&mut self, code: Option<i32>, stdout: &[u8], context: &BTreeMap<String, String>) {
        let Some(id) = context.get("request_id").and_then(|id| id.parse::<u64>().ok()) else { return };
        let Some(action) = self.pending.remove(&id) else { return };
        let fr = self.config.fr();
        let failure = failure_text(action, code, &self.config.lab, fr);
        if action == Action::Guide {
            self.toast = guide_toast(code, stdout, fr);
            return;
        }
        if matches!(action, Action::Hint | Action::HintReveal) {
            self.hint = Some(receive_hint(action, code, stdout, fr));
            return;
        }
        if action == Action::History {
            // A failed read keeps what was shown and says so.
            match parse_history(stdout, fr).filter(|_| code == Some(0) && stdout.len() <= 512 * 1024) {
                Some(history) => {
                    self.history_failed = false;
                    if history.exam { self.restricted = true; }
                    if self.score.is_none() && history.state == HistoryState::Measured {
                        self.score = history.last.as_ref().filter(|l| l.max_score > 0).map(|l| (l.score, l.max_score));
                    }
                    self.history = Some(history);
                }
                None => self.history_failed = true,
            }
            return;
        }
        let Some(view) = action.view() else { return };
        if action == Action::Check {
            self.reload_history = matches!(code, Some(0 | 1));
            self.restricted = serde_json::from_slice::<Report>(stdout).is_ok_and(|r| r.check.output_withheld);
            // Derive display state from the same authoritative policy as the
            // result text; no score survives an exam or failed transport.
            self.score = if matches!(code, Some(0 | 1)) && stdout.len() <= 2 * 1024 * 1024 {
                visible_score(stdout)
            } else { None };
        }
        let document = if action != Action::Check && code == Some(0) && stdout.len() <= 2 * 1024 * 1024 {
            parse_doc(stdout)
        } else { None };
        let nav = document.as_ref().and_then(|d| d.section.as_ref())
            .map(|s| Nav { position: s.position, total: s.total, title: ui::safe_line(&s.title) });
        let text = if stdout.len() > 2 * 1024 * 1024 {
            if fr { "Réponse trop volumineuse. Utilisez la CLI." }
            else { "Response too large. Use the CLI." }.into()
        } else if action == Action::Check && matches!(code, Some(0 | 1)) {
            check_summary(stdout, fr).unwrap_or_else(|| failure.clone())
        } else if let Some(d) = &document {
            d.markdown.clone()
        } else {
            failure.clone()
        };
        // Only the failure text is on the page: offer to run the command again.
        let failed = text == failure;
        let width = context.get("cols").and_then(|c| c.parse::<usize>().ok()).unwrap_or(0);
        let ok_document = document.is_some();
        let result = if action == Action::Check && matches!(code, Some(0 | 1)) && stdout.len() <= 2 * 1024 * 1024 {
            result_view(stdout, fr)
        } else { None };
        // A re-layout after a resize keeps the reading position.
        let scroll = if matches!(action, Action::Prev | Action::Next) { 0 }
            else { self.pages.get(&view).map_or(0, |p| p.scroll) };
        self.sel = None;
        self.pages.insert(view, Page {
            text, loaded: true, width, scroll, markdown: ok_document, result, nav, failed,
            ..Page::default()
        });
    }

    /// Re-run the visible document when the pane width changed, so the CLI
    /// output is laid out for the pane instead of being wrapped twice.
    #[cfg(target_arch = "wasm32")]
    fn relayout(&mut self) {
        let width = self.content_width();
        let view = self.selected;
        // The Markdown reader lays the document out at render time: a resize
        // never needs another command.
        let _ = (width, view);
    }

    fn down(&mut self, n: usize) {
        let page = self.page();
        page.scroll = page.scroll.saturating_add(n).min(page.max_scroll);
    }

    fn up(&mut self, n: usize) {
        let page = self.page();
        page.scroll = page.scroll.saturating_sub(n);
    }

    /// One screen minus two lines, so the last lines read stay in view.
    /// A fixed ten lines was far too short on a tall pane and too long on a
    /// short one.
    fn page_step(&self) -> usize {
        self.body_rows.saturating_sub(2).max(1)
    }

    /// A wheel notch moves three lines: one line per notch felt stuck.
    fn wheel(&mut self, n: usize, down: bool) {
        let lines = n.max(1).saturating_mul(3);
        if down { self.down(lines) } else { self.up(lines) }
    }

    fn activate(&mut self, control: Control) {
        self.toast.clear();
        self.copy_note.clear();
        self.inline_sel = None;
        self.drag = None;
        match control {
            Control::Dashboard(_) | Control::Split => {},
            Control::Guide => if !self.restricted { self.start(Action::Guide) },
            Control::Challenge => self.select(View::Challenge),
            Control::Course => self.select(View::Course),
            Control::Results => self.select(View::Results),
            Control::Check => self.start(Action::Check),
            Control::Help => self.help_open = true,
            Control::Hint => self.ask_hint(),
            Control::HintYes => self.confirm_hint(),
            Control::HintNo => self.hint = None,
            Control::CloseHelp => { self.help_open = false; self.hint = None; }
            Control::Paste => self.paste(),
            Control::Targets => {
                self.targets_open = !self.targets_open;
                self.target_cursor = self.terminals.iter().position(|(id, _)| Some(*id) == self.terminal).unwrap_or(0);
            }
            Control::Terminal(id) => {
                if self.terminals.iter().any(|(candidate, _)| *candidate == id) {
                    self.terminal = Some(id);
                    self.targets_open = false;
                }
            }
            Control::NativeSelection => {
                if !self.allowed { return; }
                self.native_selection = !self.native_selection;
                #[cfg(target_arch = "wasm32")]
                set_self_mouse_selection_support(self.native_selection);
            }
            Control::Search => if self.selected != View::Results { self.query = Some(String::new()); self.match_idx = 0; },
            Control::Filter => self.filter = (self.filter + 1) % 3,
            Control::Prev => if self.can_go(-1) { self.start(Action::Prev) },
            Control::Next => if self.can_go(1) { self.start(Action::Next) },
            Control::Retry => if let Some(action) = self.retry_action() { self.start(action) },
        }
    }

    /// The command to run again for the visible page, when the last one failed.
    /// A failed check is run again too: it recorded nothing.
    fn retry_action(&self) -> Option<Action> {
        if self.busy(self.selected) { return None; }
        let failed = self.pages.get(&self.selected).is_some_and(|p| p.failed);
        match self.selected {
            View::Course if failed => Some(Action::Course),
            View::Challenge if failed => Some(Action::Challenge),
            View::Results if failed => Some(Action::Check),
            View::Results if self.history_failed => Some(Action::History),
            _ => None,
        }
    }

    fn search_key(&mut self, key: Key) -> bool {
        let Some(q) = self.query.as_mut() else { return false };
        match key {
            Key::Esc => { self.query = None; self.match_lines.clear(); self.match_idx = 0; }
            Key::Backspace => { q.pop(); self.match_idx = 0; self.search_jump = true; }
            Key::Enter | Key::Down => {
                if !self.match_lines.is_empty() { self.match_idx = (self.match_idx + 1) % self.match_lines.len(); }
                self.search_jump = true;
            }
            Key::Up => {
                let n = self.match_lines.len();
                if n > 0 { self.match_idx = (self.match_idx + n - 1) % n; }
                self.search_jump = true;
            }
            Key::Char(c) if !c.is_control() && q.chars().count() < 64 => {
                q.push(c);
                self.match_idx = 0;
                self.search_jump = true;
            }
            _ => return false,
        }
        true
    }

    fn target_key(&mut self, key: Key) -> bool {
        match key {
            Key::Esc | Key::Char('t') => self.targets_open = false,
            Key::Up => self.target_cursor = self.target_cursor.saturating_sub(1),
            Key::Down => self.target_cursor = (self.target_cursor + 1).min(self.terminals.len().saturating_sub(1)),
            Key::Home => self.target_cursor = 0,
            Key::End => self.target_cursor = self.terminals.len().saturating_sub(1),
            Key::Enter => {
                if let Some(id) = self.terminals.get(self.target_cursor).map(|p| p.0) {
                    self.activate(Control::Terminal(id));
                }
            }
            _ => return false,
        }
        true
    }

    /// A click on the paste bar: paste the last copied snippet, or say there is none.
    fn paste_requested(&mut self) {
        if self.copied.is_empty() {
            self.copy_note = if self.config.fr() {
                "Rien à coller : cliquez d'abord sur « copier » sous un bloc de code"
            } else {
                "Nothing to paste: click « copy » under a code block first"
            }.into();
        } else if self.terminal.is_none() {
            self.copy_note = if self.config.fr() {
                "Aucun terminal ciblé : choisissez-le avec t"
            } else {
                "No target terminal: pick one with t"
            }.into();
        } else {
            self.paste();
        }
    }

    #[cfg(target_arch = "wasm32")]
    fn pastebar_update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                if std::mem::take(&mut self.click_pending) { self.send_paste(); }
                if std::mem::take(&mut self.split_pending) { self.split(); }
            }
            Event::PaneUpdate(manifest) => {
                let own = get_plugin_ids().plugin_id;
                let tab = manifest.panes.values()
                    .find(|panes| panes.iter().any(|p| p.is_plugin && p.id == own));
                self.reader_id = tab
                    .and_then(|panes| panes.iter().find(|p| p.is_plugin && p.is_selectable && p.id != own))
                    .map(|p| p.id);
                let terminals: Vec<_> = tab.into_iter().flatten().filter(|p| !p.is_floating)
                    .map(|p| (p.id, p.is_plugin, p.is_focused, p.is_selectable, p.is_suppressed)).collect();
                self.split_target = split_target(&terminals);
                self.split_target_focused = terminals.iter()
                    .any(|p| Some(p.0) == self.split_target && p.2 && !p.1);
                self.advance_split();
            }
            Event::Mouse(Mouse::LeftClick(row, col)) => {
                let split = self.frame.click(row, col) == Some(Control::Split);
                match (self.allowed, split) {
                    (true, true) => self.split(),
                    (true, false) => self.send_paste(),
                    (false, true) => { self.split_pending = true; request_permission(&PERMISSIONS); }
                    (false, false) => { self.click_pending = true; request_permission(&PERMISSIONS); }
                }
            }
            _ => {}
        }
        false
    }

    #[cfg(target_arch = "wasm32")]
    fn header_update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                if std::mem::take(&mut self.help_pending) { self.open_help(); }
            }
            Event::Mouse(Mouse::LeftClick(row, col)) if self.frame.click(row, col) == Some(Control::Help) => {
                if self.allowed { self.open_help(); }
                else { self.help_pending = true; request_permission(&PERMISSIONS); }
            }
            _ => {}
        }
        false
    }

    #[cfg(target_arch = "wasm32")]
    fn open_help(&self) {
        open_help_pane(&self.config.self_url, &self.config.lang, &self.config.theme_name);
    }

    #[cfg(target_arch = "wasm32")]
    fn help_update(&mut self, event: Event) -> bool {
        let page = 10;
        match event {
            Event::Key(key) => match key.bare_key {
                BareKey::Esc | BareKey::Char('q') => { close_self(); return false; }
                BareKey::Down | BareKey::Char('j') => self.help_scroll += 1,
                BareKey::Up | BareKey::Char('k') => self.help_scroll = self.help_scroll.saturating_sub(1),
                BareKey::PageDown | BareKey::Char(' ') => self.help_scroll += page,
                BareKey::PageUp | BareKey::Char('b') => self.help_scroll = self.help_scroll.saturating_sub(page),
                BareKey::Home => self.help_scroll = 0,
                BareKey::End => self.help_scroll = self.help_max,
                _ => return false,
            },
            Event::Mouse(Mouse::ScrollDown(n)) => self.help_scroll += n.max(1) * 3,
            Event::Mouse(Mouse::ScrollUp(n)) => self.help_scroll = self.help_scroll.saturating_sub(n.max(1) * 3),
            Event::Mouse(Mouse::LeftClick(row, col)) => {
                if self.frame.click(row, col) == Some(Control::CloseHelp) { close_self(); }
                return false;
            }
            _ => return false,
        }
        self.help_scroll = self.help_scroll.min(self.help_max);
        true
    }

    #[cfg(target_arch = "wasm32")]
    fn split(&mut self) {
        if self.config.split_cmd.is_empty() { return; }
        self.split_after_focus = true;
        self.split_focus_requested = false;
        self.advance_split();
    }

    /// One step of a requested split, run at the click and at each PaneUpdate. The pane list
    /// only arrives once the permissions are granted, which may be after the click; the new
    /// pane goes below the FOCUSED pane, and a focus request is applied after an action sent
    /// in the same breath. So: wait for the list, focus the lab's terminal, wait for Zellij
    /// to report it focused, then split.
    #[cfg(target_arch = "wasm32")]
    fn advance_split(&mut self) {
        if !self.split_after_focus { return; }
        let Some(id) = self.split_target else { return };
        if self.split_target_focused {
            self.split_after_focus = false;
            self.open_split();
        } else if !std::mem::replace(&mut self.split_focus_requested, true) {
            focus_terminal_pane(id, false, false);
        }
    }

    #[cfg(target_arch = "wasm32")]
    fn open_split(&self) {
        if let Some(action) = split_action(&self.config, "Terminal 2") {
            run_action(action, BTreeMap::new());
        }
    }

    #[cfg(target_arch = "wasm32")]
    fn send_paste(&self) {
        if let Some(id) = self.reader_id {
            pipe_message_to_plugin(MessageToPlugin::new("paste").with_destination_plugin_id(id));
        }
    }

    fn can_paste(&self) -> bool {
        self.allowed && self.terminal.is_some() && !self.copied.is_empty()
    }

    fn paste(&mut self) {
        if !self.can_paste() { return; }
        let Some(id) = self.terminal else { return };
        let Some(payload) = paste_payload(&self.copied, self.config.multiline_paste) else {
            // Preserve the original snippet on the clipboard, but do not
            // send newlines, tabs or escape sequences to an unknown program.
            #[cfg(target_arch = "wasm32")]
            {
                copy_to_clipboard(self.copied.clone());
                focus_pane_with_id(PaneId::Terminal(id), false, false);
            }
            self.copy_note = if self.config.fr() {
                "Copie demandée : collez avec le raccourci de votre terminal"
            } else {
                "Copy requested: use your terminal paste shortcut"
            }.into();
            return;
        };
        #[cfg(target_arch = "wasm32")]
        {
            write_chars_to_pane_id(&payload, PaneId::Terminal(id));
            focus_pane_with_id(PaneId::Terminal(id), false, false);
        }
        let _ = id;
        self.pasted = payload;
        self.sel = None;
        self.inline_sel = None;
        let destination = self.terminals.iter().find(|(i, _)| *i == id).map_or("terminal", |(_, n)| short_title(n));
        // The pane number only helps when there is more than one terminal to tell apart.
        let number = if self.terminals.len() > 1 { format!(" #{id}") } else { String::new() };
        self.copy_note = if self.config.fr() { format!("Texte envoyé : {destination}{number}") } else { format!("Text sent: {destination}{number}") };
    }

    fn nav(&self) -> Option<&Nav> {
        self.pages.get(&View::Course).and_then(|p| p.nav.as_ref())
    }

    fn can_go(&self, step: isize) -> bool {
        self.selected == View::Course && self.allowed && self.nav().is_some_and(|n|
            if step < 0 { n.position > 1 } else { n.position < n.total })
    }

    /// Document line under a screen row, if the row is in the body.
    fn doc_index(&self, row: isize, clamp: bool) -> Option<usize> {
        let row = usize::try_from(row).ok().or(if clamp { Some(0) } else { None })?;
        let scroll = self.pages.get(&self.selected).map_or(0, |p| p.scroll);
        if self.body_rows == 0 { return None; }
        let last = self.body_top + self.body_rows - 1;
        if clamp { return Some(scroll + row.clamp(self.body_top, last) - self.body_top); }
        (row >= self.body_top && row <= last).then(|| scroll + row - self.body_top)
    }

    fn copy_lines(&mut self, block: usize, from: usize, to: usize) {
        let Some(lines) = self.blocks.get(block) else { return };
        let lang = self.block_languages.get(block).map(String::as_str).unwrap_or("");
        let text = code_text(lines, from, to, lang);
        let count = from.max(to) - from.min(to) + 1;
        self.sel = Some((block, from.min(to), from.max(to)));
        let fr = self.config.fr();
        let to_terminal = self.terminal.is_some();
        self.copy_note = if fr { format!("Copié : {count} ligne{}{}", if count > 1 { "s" } else { "" },
                if to_terminal { " · v pour le coller dans le terminal" } else { "" }) }
            else { format!("Copied: {count} line{}{}", if count > 1 { "s" } else { "" },
                if to_terminal { " · v to paste it in the terminal" } else { "" }) };
        #[cfg(target_arch = "wasm32")]
        copy_to_clipboard(text.clone());
        self.copied = text;
    }

    fn copy_block(&mut self, block: usize) {
        let n = self.blocks.get(block).map_or(0, Vec::len);
        if n > 0 { self.copy_lines(block, 0, n - 1); }
    }

    fn click_code(&mut self, row: isize, col: usize) -> bool {
        let Some(index) = self.doc_index(row, false) else { return false };
        if !self.refs.contains_key(&index) {
            return self.click_inline(index, col);
        }
        match self.refs.get(&index).copied() {
            Some(markdown::CodeRef { block, line: None }) => {
                self.copy_block(block);
                let paste = self.chips.get(&index).is_some_and(|chips|
                    chips.iter().any(|(a, b, label)| col >= *a && col < *b && (label.contains("paste") || label.contains("coller"))));
                if paste && self.can_paste() { self.paste(); }
                true
            }
            Some(markdown::CodeRef { block, line: Some(line) }) => {
                self.drag = Some(Drag { block, anchor: line, anchor_index: index });
                self.copy_lines(block, line, line);
                true
            }
            None => false,
        }
    }

    /// A click on a `like this` span of the text copies exactly that span.
    fn click_inline(&mut self, index: usize, col: usize) -> bool {
        let Some((start, _, text)) = self.inlines.get(&index)
            .and_then(|spans| spans.iter().find(|(a, b, _)| col >= *a && col < *b)).cloned() else { return false };
        self.sel = None;
        self.inline_sel = Some((index, start));
        let fr = self.config.fr();
        self.copy_note = if fr { "Copié : 1 extrait" } else { "Copied: 1 snippet" }.into();
        #[cfg(target_arch = "wasm32")]
        copy_to_clipboard(text.clone());
        self.copied = text;
        true
    }

    fn drag_to(&mut self, row: isize) {
        let Some(drag) = self.drag else { return };
        // Dragging past an edge scrolls, so a long block can be selected.
        let r = usize::try_from(row).unwrap_or(0);
        if r <= self.body_top { self.up(1); }
        else if self.body_rows > 0 && r >= self.body_top + self.body_rows - 1 { self.down(1); }
        let Some(index) = self.doc_index(row, true) else { return };
        let head = match self.refs.get(&index).copied() {
            Some(markdown::CodeRef { block, line: Some(line) }) if block == drag.block => line,
            Some(markdown::CodeRef { block, line: None }) if block == drag.block =>
                if index > drag.anchor_index { self.blocks[block].len() - 1 } else { 0 },
            _ => return,
        };
        self.sel = Some((drag.block, drag.anchor.min(head), drag.anchor.max(head)));
    }

    fn end_drag(&mut self) {
        if let (Some(drag), Some((_, from, to))) = (self.drag.take(), self.sel) {
            if from != to || drag.anchor != from { self.copy_lines(drag.block, from, to); }
        }
    }

    fn hint_enabled(&self) -> bool {
        self.allowed && self.config.valid() && self.hint.is_none()
    }

    /// First step: ask the engine what the next hint costs. Nothing is charged.
    fn ask_hint(&mut self) {
        if !self.hint_enabled() { return; }
        self.hint = Some(HintPopup::Working);
        self.start(Action::Hint);
    }

    /// Second step, only after an explicit yes: charge and read the hint.
    fn confirm_hint(&mut self) {
        if !matches!(self.hint, Some(HintPopup::Asking(_))) { return; }
        self.hint = Some(HintPopup::Working);
        self.start(Action::HintReveal);
    }

    /// Keys while the hint window is open. Only `o` / `y` charges a hint:
    /// Enter, Esc or any other key leave the window and charge nothing.
    fn hint_step(&mut self, key: Key) -> HintStep {
        match (&self.hint, key) {
            (Some(HintPopup::Asking(_)), Key::Char('o' | 'O' | 'y' | 'Y')) => HintStep::Reveal,
            (Some(HintPopup::Asking(_)), Key::Esc | Key::Enter | Key::Char('n' | 'N')) => {
                self.hint = None;
                HintStep::Redraw
            }
            (Some(HintPopup::Revealed(..) | HintPopup::Message(_)), Key::Esc | Key::Enter | Key::Char('q')) => {
                self.hint = None;
                HintStep::Redraw
            }
            _ => HintStep::Ignore,
        }
    }

    fn hint_key(&mut self, key: Key) -> bool {
        match self.hint_step(key) {
            HintStep::Reveal => { self.confirm_hint(); true }
            HintStep::Redraw => true,
            HintStep::Ignore => false,
        }
    }

    fn hint_view(&self, frame: &mut Frame, cols: usize, fr: bool) {
        let tr = ui::translator(fr);
        let Some(popup) = &self.hint else { return };
        let mut lines: Vec<(String, Style)> = Vec::new();
        let title = match popup {
            HintPopup::Asking(d) | HintPopup::Revealed(d, _) => if fr {
                format!("Indice {}/{}", d.position, d.total)
            } else {
                format!("Hint {}/{}", d.position, d.total)
            },
            _ => tr("Indice", "Hint").to_owned(),
        };
        match popup {
            HintPopup::Asking(d) => {
                frame.action(tr("o", "y"), tr("Oui, voir l'indice", "Yes, show the hint"), Control::HintYes, true, true);
                frame.action("n", tr("Non", "No"), Control::HintNo, true, false);
                lines.push((if fr {
                    format!("Cet indice coûte {} pts.", d.cost)
                } else {
                    format!("This hint costs {} pts.", d.cost)
                }, Style::Warn));
                lines.push((if fr {
                    format!("Déjà dépensé en indices : {} pts.", d.spent)
                } else {
                    format!("Already spent on hints: {} pts.", d.spent)
                }, Style::Normal));
                lines.push((tr("Chaque indice baisse le score maximum que vous pouvez atteindre.",
                               "Every hint lowers the highest score you can reach.").to_owned(), Style::Normal));
                lines.push((String::new(), Style::Normal));
                lines.push((tr("Voulez-vous vraiment le voir ?", "Do you really want to see it?").to_owned(), Style::Active));
                if frame.confirm_dialog(&title, &lines, tr("Voir [o]", "Show [y]"), tr("Annuler [n]", "Cancel [n]")) { return; }
            }
            HintPopup::Working => {
                frame.button(tr("Patientez…", "Please wait…"), Control::HintNo, Style::Disabled, false);
                lines.push((tr("Lecture de l'indice…", "Reading the hint…").to_owned(), Style::Muted));
            }
            HintPopup::Revealed(d, text) => {
                frame.action("Esc", tr("Fermer", "Close"), Control::CloseHelp, true, false);
                lines.push((text.clone(), Style::Normal));
                lines.push((String::new(), Style::Normal));
                lines.push((if fr {
                    format!("Coût : -{} pts · total des indices : -{} pts", d.cost, d.spent)
                } else {
                    format!("Cost: -{} pts · hints total: -{} pts", d.cost, d.spent)
                }, Style::Muted));
            }
            HintPopup::Message(text) => {
                frame.action("Esc", tr("Fermer", "Close"), Control::CloseHelp, true, false);
                lines.push((text.clone(), Style::Normal));
            }
        }
        frame.end_buttons();
        let inner = frame.boxed(&title, "");
        let width = cols.saturating_sub(6);
        let wrapped = lines.iter().flat_map(|(line, style)|
            wrap(line, width).into_iter().map(move |l| (l, *style)));
        for (line, style) in wrapped.take(inner) { frame.inner_line(&line, style); }
        match popup {
            HintPopup::Asking(_) => frame.hint_bar(&[(tr("o", "y"), tr("Voir", "Show"), 0), ("n / Esc", tr("Annuler", "Cancel"), 1)]),
            HintPopup::Working => frame.hint_bar(&[("…", tr("En cours", "Running"), 0)]),
            _ => frame.hint_bar(&[("Esc", tr("Fermer", "Close"), 0)]),
        }
    }

    fn guide_enabled(&self) -> bool {
        self.allowed && !self.restricted && self.config.valid()
    }

    fn content_width(&self) -> usize {
        let w = self.frame_width();
        if w < 24 { 80 } else { w - 4 }
    }

    fn frame_width(&self) -> usize {
        self.frame.width()
    }

    fn build_frame(&mut self, rows: usize, cols: usize) -> Frame {
        self.build_reader(rows.min(512), cols.min(512))
    }

    fn pastebar_frame(&self, mut frame: Frame) -> Frame {
        let fr = self.config.fr();
        let tr = ui::translator(fr);
        let paste = tr("Coller le code copié", "Paste the copied code");
        frame.action("v", paste, Control::Paste, true, false);
        // Split: a second terminal below, for an editor above and commands below. The bar has
        // one row: on a narrow pane the short label keeps the button on it.
        let long = tr("Scinder le terminal", "Split the terminal");
        let fits = Frame::action_width("v", paste) + Frame::action_width("s", long) + 3 <= frame.width();
        let split = if fits { long } else { tr("Scinder", "Split") };
        frame.action("s", split, Control::Split, !self.config.split_cmd.is_empty(), false);
        frame
    }

    fn header_frame(&self, frame: Frame, rows: usize, cols: usize) -> Frame {
        let context = self.config.context();
        let tr = ui::translator(self.config.fr());
        // The help button sits at the right end of the band, on every lab screen.
        let help = (!self.config.self_url.is_empty())
            .then(|| ("?", tr("Aide", "Help"), Control::Help));
        Self::brand_frame(frame, rows, cols, self.config.theme, &format!("Lab  ▸  {context}"), help,
            &self.config.version)
    }

    /// The logo and the band, the same on the lab header and on the help pane, with one
    /// optional button at the right end of the band.
    fn brand_frame(mut frame: Frame, rows: usize, cols: usize, theme: Theme, band: &str,
                   button: Option<(&str, &str, Control)>, version: &str) -> Frame {
        // Same chip and same band as the dashboard: one application, two screens.
        let mut band_row = 0;
        if rows >= brand::ICON.len() && cols >= 32 && theme != Theme::Classic {
            let offset = brand::ICON[0].chars().count();
            for (i, glyphs) in brand::ICON.iter().enumerate() {
                frame.span(glyphs, Style::H2);
                if i == 1 {
                    frame.region(1, offset, cols);
                    frame.brand_bar(band);
                    band_row = 1;
                    frame.region(2, 0, cols);
                } else { frame.newline(); }
            }
        } else {
            frame.brand_bar(band);
        }
        if let Some((key, label, control)) = button {
            frame.band_end(band_row, version, key, label, control);
        }
        frame.full_width();
        frame
    }

    /// The floating help: logo, band with a Close button, then the help page, scrollable.
    fn help_page_frame(&mut self, frame: Frame, rows: usize, cols: usize) -> Frame {
        help_page(frame, rows, cols, self.config.theme, self.config.fr(), &mut self.help_scroll, &mut self.help_max)
    }

    fn footer_frame(&self, mut frame: Frame) -> Frame {
        let fr = self.config.fr();
        let tr = ui::translator(fr);
        // F9 opens a terminal bound to ONE lab: the shared session of the learning
        // workspace has no such lab, so the key is unbound there and not advertised.
        let new_terminal = (!self.config.tabs).then(|| ("F9", tr("Terminal +", "Terminal +"), 2));
        frame.hint_bar(&[
            ("F5", tr("Plein écran", "Fullscreen"), 1),
            ("F6", tr("Changer de panneau", "Switch pane"), 0),
            ("F7/F8", tr("Haut/bas", "Up/down"), 3),
        ].into_iter().chain(new_terminal).chain(leave_hints(self.config.tabs, fr)).collect::<Vec<_>>().as_slice());
        frame
    }

    fn targets_view(&mut self, frame: &mut Frame, rows: usize, cols: usize) {
        let fr = self.config.fr();
        let tr = ui::translator(fr);
            frame.action("Esc", tr("Fermer", "Close"), Control::Targets, true, false);
            frame.end_buttons();
            frame.line(tr(" Terminal destinataire", " Destination terminal"), Style::H2);
            let count = rows.saturating_sub(5).max(1);
            self.target_cursor = self.target_cursor.min(self.terminals.len().saturating_sub(1));
            let start = self.target_cursor.saturating_sub(count - 1);
            for (i, (id, name)) in self.terminals.iter().enumerate().skip(start).take(count) {
                let mark = if Some(*id) == self.terminal { "✓" } else { " " };
                let label = ui::clip(&format!("{mark} {name} #{id}"), cols.saturating_sub(3));
                frame.button(&label, Control::Terminal(*id), if i == self.target_cursor { Style::Active } else { Style::Button }, true);
                frame.end_buttons();
            }
            frame.hint_bar(&[("↑↓", tr("Choisir", "Choose"), 1), ("Entrée", tr("Sélectionner", "Select"), 0), ("Esc", tr("Fermer", "Close"), 0)]);
    }

    fn help_view(&mut self, frame: &mut Frame, cols: usize) {
        let fr = self.config.fr();
        let tr = ui::translator(fr);
            frame.action("Esc", tr("Fermer", "Close"), Control::CloseHelp, true, false);
            frame.end_buttons();
            let inner = frame.boxed(tr("Aide", "Help"), "");
            let mut lines: Vec<(String, Style)> = Vec::new();
            for (title, items) in [
                (tr("Navigation", "Navigation"), vec![
                    tr("1 Cours · 2 Challenge · 3 Résultats", "1 Course · 2 Challenge · 3 Results"),
                    tr("Tab  vue suivante", "Tab  next view"),
                ]),
                (tr("Lecture", "Reading"), vec![
                    tr("↑ ↓ j k · PgUp PgDn Espace b (page) · Home End · molette", "↑ ↓ j k · PgUp PgDn Space b (page) · Home End · wheel"),
                    tr("clic sur la barre de droite : saut", "click the right bar to jump"),
                ]),
                (tr("Copier du code", "Copy code"), vec![
                    tr("clic sur une ligne de code : la copier", "click a code line to copy it"),
                    tr("glisser sur plusieurs lignes : les copier", "drag over several lines to copy them"),
                    tr("boutons copier / coller sur chaque bloc", "copy / paste buttons on each block"),
                    tr("clic sur le cadre d'un bloc : tout copier", "click a block's frame to copy it all"),
                    tr("clic sur du code dans le texte : le copier", "click inline code in the text to copy it"),
                    tr("le prompt $ est retiré uniquement dans les blocs shell", "the $ prompt is stripped only in shell blocks"),
                    tr("v  envoyer une ligne au dernier terminal actif", "v  send one line to the last active terminal"),
                    tr("Multiligne : presse-papiers puis raccourci du terminal", "Multiline: clipboard then terminal paste shortcut"),
                    tr("t  choisir le terminal de destination", "t  select the destination terminal"),
                    tr("c  basculer la sélection native du texte", "c  toggle native text selection"),
                ]),
                (tr("Chercher et naviguer", "Search and navigate"), vec![
                    tr("/  chercher : Entrée suivant, ↑ précédent, Esc fermer", "/  search: Enter next, ↑ previous, Esc close"),
                    tr("f  filtrer les critères (onglet Résultats)", "f  filter the criteria (Results tab)"),
                ]),
                (tr("Cours en sections", "Course sections"), vec![
                    tr("n  section suivante · p  précédente", "n  next section · p  previous"),
                ]),
                (tr("Validation", "Check"), vec![
                    tr("4  valider : lancer la vérification, qui note le lab", "4  check: run the verification, which grades the lab"),
                    tr("R  réessayer quand un chargement a échoué", "R  try again when loading failed"),
                    tr("h  demander un indice (coûte des points, confirmation)", "h  ask for a hint (costs points, asks first)"),
                    tr("g  ouvrir le guide web (sur l'hôte)", "g  open the web guide (on the host)"),
                ]),
                (tr("Session", "Session"), [
                    Some(tr("F5  plein écran / retour · F6  colonne", "F5  fullscreen / restore · F6  column")),
                    Some(tr("F7 / F8  panneau haut / bas", "F7 / F8  pane up / down")),
                    (!self.config.tabs).then(|| tr("F9  nouveau terminal (flottant)", "F9  new terminal (floating)")),
                    Some(if self.config.tabs { tr("Alt+q  revenir à l'espace de formation · Alt+w  fermer ce lab", "Alt+q  back to the learning workspace · Alt+w  close this lab") }
                    else { tr("Alt+q  quitter (aucun espace de formation dans cette session)", "Alt+q  quit (no learning workspace in this session)") }),
                    Some(tr("F10  quitter DSOXLab", "F10  quit DSOXLab")),
                    Some(tr("Dans le terminal SSH, vim garde ses touches.", "In the SSH terminal, vim keeps its keys.")),
                ].into_iter().flatten().collect::<Vec<_>>()),
            ] {
                lines.push((title.to_owned(), Style::Active));
                for item in items {
                    for l in wrap(item, cols.saturating_sub(6)) { lines.push((format!("  {l}"), Style::Normal)); }
                }
                lines.push((String::new(), Style::Normal));
            }
            for (line, style) in lines.iter().take(inner) { frame.inner_line(line, *style); }
            frame.hint_bar(&[("Esc", tr("Fermer", "Close"), 0)]);
    }

    fn build_reader(&mut self, rows: usize, cols: usize) -> Frame {
        let hover = self.hover;
        let mut frame = Frame::themed(rows, cols, self.config.theme, hover);
        if rows == 0 || cols == 0 { return frame; }
        let fr = self.config.fr();
        let tr = ui::translator(fr);
        // Full-width passive bars are separate real Zellij panes.
        // They do not execute actions, grade or show cached results.
        if self.config.role == "pastebar" { return self.pastebar_frame(frame); }
        if self.config.role == "header" { return self.header_frame(frame, rows, cols); }
        if self.config.role == "help" { return self.help_page_frame(frame, rows, cols); }
        if self.config.role == "footer" { return self.footer_frame(frame); }
        if rows < 16 || cols < 24 {
            frame.brand_bar("Lab");
            frame.line(tr("Agrandir le panneau", "Enlarge the pane"), Style::Muted);
            frame.line("1 / 2 / 3 / 4", Style::Normal);
            return frame;
        }
        if !self.config.global_chrome {
            frame.brand_bar(&format!("Lab  ▸  {}", self.config.context()));
        }

        if self.hint.is_some() {
            self.hint_view(&mut frame, cols, fr);
            return frame;
        }
        if self.targets_open { self.targets_view(&mut frame, rows, cols); return frame; }
        if self.help_open { self.help_view(&mut frame, cols); return frame; }

        // Views are tabs (1 2 3). Actions are key caps, the same as on the dashboard.
        // Labels shrink step by step until the whole row fits the pane.
        let checking = self.busy(View::Results);
        let paste_shown = !self.config.global_chrome;
        let preview = if self.can_paste() {
            let first = self.copied.lines().next().unwrap_or("");
            format!("{} « {} »", tr("Coller", "Paste"), ui::clip(first.trim(), 24))
        } else { tr("Coller", "Paste").to_owned() };
        let native = self.native_selection;
        let labels = |level: u8| -> ([&'static str; 3], Vec<(&'static str, String, Control)>) {
            let tabs = if level >= 4 { [tr("1 Cours", "1 Learn"), tr("2 Défi", "2 Task"), tr("3 Rés.", "3 Res.")] }
                else { [tr("1 Cours", "1 Course"), "2 Challenge", tr("3 Résultats", "3 Results")] };
            let keep = |from: u8, text: &str| if level >= from { String::new() } else { text.to_owned() };
            let mut actions = vec![
                ("4", keep(5, if checking { tr("Validation…", "Checking…") } else { tr("Valider", "Check") }), Control::Check),
                ("g", keep(3, "Guide"), Control::Guide),
                ("h", keep(3, tr("Indice", "Hint")), Control::Hint),
            ];
            if paste_shown {
                actions.push(("v", keep(2, if level == 0 { &preview } else { tr("Coller", "Paste") }), Control::Paste));
            }
            actions.push(("?", keep(2, tr("Aide", "Help")), Control::Help));
            // Native selection turns the mouse off: while it is on, a cap says so and turns it off.
            if native { actions.push(("c", keep(2, tr("Sélection", "Select")), Control::NativeSelection)); }
            (tabs, actions)
        };
        let row_width = |level: u8| {
            let (tabs, actions) = labels(level);
            // Tabs with their padding and gap, one separator, actions with their gap (none after the last).
            tabs.iter().map(|t| unicode_width::UnicodeWidthStr::width(*t) + 3).sum::<usize>()
                + actions.iter().map(|(k, l, _)| Frame::action_width(k, l) + 1).sum::<usize>()
        };
        let level = (0..=5).find(|l| row_width(*l) <= cols).unwrap_or(5);
        let (tabs, actions) = labels(level);
        for ((view, control), label) in [(View::Course, Control::Course), (View::Challenge, Control::Challenge),
                                         (View::Results, Control::Results)].into_iter().zip(tabs) {
            frame.tab(label, control, self.selected == view, true);
        }
        frame.span(" ", Style::Normal);
        for (key, label, control) in &actions {
            let enabled = match control {
                Control::Check => self.allowed && !checking,
                Control::Guide => self.guide_enabled(),
                Control::Hint => self.hint_enabled(),
                Control::Paste => self.can_paste(),
                _ => true,
            };
            frame.action(key, label, *control, enabled, *control == Control::Check);
        }
        frame.end_buttons();
        if self.selected == View::Course && self.nav().is_some_and(|n| n.total > 1) {
            frame.action("p", if level >= 4 { "◀" } else { tr("◀ Section précédente", "◀ Previous section") }, Control::Prev, self.can_go(-1), false);
            frame.action("n", if level >= 4 { "▶" } else { tr("Section suivante ▶", "Next section ▶") }, Control::Next, self.can_go(1), false);
            frame.end_buttons();
        }
        if !self.toast.is_empty() {
            frame.line(&format!(" {}", self.toast), Style::Muted);
        }
        if let Some((score, max)) = self.score {
            let mut label = format!("{score}/{max} pts");
            if let Some(extra) = self.history.as_ref().and_then(|h| h.last.as_ref()).and_then(|l| criteria_summary(l, fr)) {
                label.push_str(&format!(" · {extra}"));
            }
            frame.line(&format!(" {} {label}", tr("Dernier score :", "Last score:")), Style::Good);
            frame.gauge(score, max);
        }

        if self.selected == View::Results && !self.restricted && rows >= 26 && cols >= 32 {
            if let Some(history) = self.history.as_ref().filter(|h| h.state == HistoryState::Measured) {
                let values: Vec<u64> = history.attempts.iter().rev()
                    .filter(|a| a.2 > 0).map(|a| (u128::from(a.1.min(a.2)) * 100 / u128::from(a.2)) as u64).collect();
                if !values.is_empty() {
                    frame.line(tr(" Progression des scores", " Score history"), Style::H3);
                    frame.score_history(&values);
                }
            }
            frame.action("f", tr("Filtrer", "Filter"), Control::Filter, true, false);
            frame.end_buttons();
        }

        // Every frame is rebuilt at the new size; stale click regions are discarded.
        let busy = self.busy(self.selected);
        let notice = self.notice.clone();
        let selected = self.selected;
        let title = match selected {
            View::Course => tr("Cours", "Course"),
            View::Challenge => tr("Challenge", "Challenge"),
            View::Results => tr("Résultats", "Results"),
        };
        let width = cols.saturating_sub(4).max(1);
        let history = self.history.clone();
        let history_failed = self.history_failed;
        let sel = self.sel;
        let copy_note = self.copy_note.clone();
        let nav = self.nav().cloned();
        let mut refs = BTreeMap::new();
        let mut blocks: Vec<Vec<String>> = Vec::new();
        let mut block_languages = Vec::new();
        let mut shown = (0usize, 0usize);
        let inline_sel = self.inline_sel;
        let query = self.query.clone().unwrap_or_default();
        let searching = self.query.is_some();
        let match_idx = self.match_idx;
        let jump = std::mem::take(&mut self.search_jump);
        let filter = self.filter;
        let mut ranges: BTreeMap<usize, Vec<(usize, usize)>> = BTreeMap::new();
        let mut match_lines: Vec<usize> = Vec::new();
        let mut inlines: BTreeMap<usize, Vec<(usize, usize, String)>> = BTreeMap::new();
        let mut chips: BTreeMap<usize, Vec<(usize, usize, String)>> = BTreeMap::new();
        let page = self.page();
        let plain = |text: &str| -> Vec<DocLine> {
            wrap(text, width).into_iter().map(|l| {
                let style = if !l.is_empty() && l.chars().all(|c| "─━│┃┌┐└┘├┤┬┴┼╭╮╰╯═ ".contains(c)) { Style::Muted } else { Style::Normal };
                vec![(l, style)]
            }).collect()
        };
        let body: Vec<DocLine> = if !notice.is_empty() { plain(&notice) }
            else if busy && !page.loaded { plain(tr("Chargement…", "Loading…")) }
            else if !page.loaded && selected == View::Results {
                match history {
                    None if history_failed => plain(tr("Historique indisponible.\n\nR : réessayer la lecture.\n4 : valider le lab.", "History unavailable.\n\nR: read it again.\n4: check the lab.")),
                    None => plain(tr("Lecture de l'historique…", "Reading the history…")),
                    Some(ref h) => match h.state {
                        HistoryState::None => plain(tr("Aucune tentative. 4 : valider le lab.", "No attempt yet. 4: check the lab.")),
                        HistoryState::Withheld => plain(&format!("{}\n\n{}",
                            tr("Épreuve : seul le verdict est communiqué.", "Exam: only the verdict is shown."),
                            match h.verdict {
                                Some(true) => tr("Dernier verdict : réussi", "Last verdict: passed"),
                                Some(false) => tr("Dernier verdict : non réussi", "Last verdict: not passed"),
                                None => tr("Dernier verdict : aucun", "Last verdict: none"),
                            })),
                        HistoryState::Measured => {
                            let mut lines = h.last.as_ref().map(|l| result_lines_filtered(l, width, fr, filter)).unwrap_or_default();
                            lines.extend(history_lines(h, width, fr));
                            if history_failed {
                                lines.push(vec![(tr("(historique non actualisé)", "(history not refreshed)").to_owned(), Style::Muted)]);
                            }
                            lines
                        }
                    },
                }
            } else if let Some(result) = &page.result {
                let mut lines = result_lines_filtered(result, width, fr, filter);
                if let Some(h) = history.as_ref().filter(|h| h.state == HistoryState::Measured) {
                    lines.extend(history_lines(h, width, fr));
                }
                lines
            }
            else if page.markdown {
                let doc = markdown::render_doc(&page.text, width, fr);
                refs = doc.refs;
                blocks = doc.blocks;
                block_languages = doc.languages;
                doc.lines
            }
            else { plain(&page.text) };
        if page.markdown {
            for (i, line) in body.iter().enumerate() {
                let mut col = 2usize;
                for (text, style) in line {
                    let w = unicode_width::UnicodeWidthStr::width(text.as_str());
                    if *style == Style::CodeInline && !text.trim().is_empty() {
                        inlines.entry(i).or_default().push((col, col + w, text.clone()));
                    }
                    if matches!(style, Style::CodeCopy | Style::CodePaste) { chips.entry(i).or_default().push((col, col + w, text.clone())); }
                    col += w;
                }
            }
        }
        if searching && !query.is_empty() && page.markdown {
            for (i, line) in body.iter().enumerate() {
                let text: String = line.iter().map(|(t, _)| t.as_str()).collect();
                let found = find_all(&text, &query);
                if !found.is_empty() {
                    match_lines.extend(std::iter::repeat_n(i, found.len()));
                    ranges.insert(i, found);
                }
            }
        }
        let available = rows.saturating_sub(frame.row().saturating_add(3));
        page.max_scroll = body.len().saturating_sub(available.max(1));
        if jump && !match_lines.is_empty() {
            page.scroll = match_lines[match_idx.min(match_lines.len() - 1)].saturating_sub(3);
        }
        page.scroll = page.scroll.min(page.max_scroll);
        let right = if searching {
            let n = match_lines.len();
            format!("/{query}▏ {}", if n == 0 { tr("aucun résultat", "no match").to_owned() } else { format!("{}/{n}", match_idx.min(n - 1) + 1) })
        } else if !copy_note.is_empty() { copy_note }
            else if page.max_scroll > 0 {
            format!("{}%", page.scroll * 100 / page.max_scroll)
        } else { String::new() };
        let title = match (&nav, selected) {
            (Some(n), View::Course) if n.total > 1 => format!("{title} {}/{} · {}", n.position, n.total, n.title),
            _ => title.to_owned(),
        };
        let inner = frame.boxed(&title, &right);
        if inner > 0 {
            let top = frame.row();
            let scroll = page.scroll;
            shown = (top, inner);
            for (offset, line) in body.iter().skip(scroll).take(inner).enumerate() {
                let marked;
                let line = match ranges.get(&(scroll + offset)) {
                    Some(r) => { marked = highlight(line, r); &marked }
                    None => line,
                };
                let picked = matches!((sel, refs.get(&(scroll + offset))),
                    (Some((b, from, to)), Some(markdown::CodeRef { block, line: Some(l) }))
                        if b == *block && (from..=to).contains(l));
                if picked {
                    let text: String = line.iter().map(|(t, _)| t.as_str()).collect();
                    frame.inner_spans(&[(text, Style::Selected)]);
                } else if let Some((at, start)) = inline_sel.filter(|(at, _)| *at == scroll + offset) {
                    let _ = at;
                    let mut col = 2usize;
                    let spans: Vec<(String, Style)> = line.iter().map(|(text, style)| {
                        let here = col;
                        col += unicode_width::UnicodeWidthStr::width(text.as_str());
                        (text.clone(), if here == start && *style == Style::CodeInline { Style::Selected } else { *style })
                    }).collect();
                    frame.inner_spans(&spans);
                } else { frame.inner_spans(line); }
            }
            frame.scrollbar(top, inner, page.max_scroll, scroll);
        }
        // The footer owns the last row; the box above stops one row before it.
        if checking {
            frame.hint_bar(&[("…", tr("Validation en cours", "Check running"), 0)]);
        } else {
            // The buttons above already carry help, paste, check and guide: only list the other keys.
            let mut hints: Vec<(&str, &str, u8)> = vec![
                ("Tab", tr("Vue suivante", "Next view"), 1),
                ("↑↓", tr("Défiler", "Scroll"), 2),
            ];
            if self.retry_action().is_some() {
                hints.insert(0, ("R", tr("Réessayer", "Try again"), 0));
            }
            // Without the bottom bar nothing else says how to leave or switch panes.
            if !self.config.global_chrome {
                hints.push(("F6", tr("Terminal", "Terminal"), 0));
                hints.extend(leave_hints(self.config.tabs, fr));
            }
            frame.hint_bar(&hints);
        }
        self.refs = refs;
        self.blocks = blocks;
        self.block_languages = block_languages;
        self.inlines = inlines;
        self.match_lines = match_lines;
        self.chips = chips;
        (self.body_top, self.body_rows) = shown;
        frame
    }

}

#[cfg(target_arch = "wasm32")]
impl ZellijPlugin for Ui {
    fn load(&mut self, configuration: BTreeMap<String, String>) {
        if configuration.get("role").map(String::as_str) == Some("dashboard") {
            let dashboard = dashboard::Dashboard::from_map(&configuration);
            let valid = dashboard.valid();
            self.dashboard = Some(dashboard);
            subscribe(&[EventType::PermissionRequestResult, EventType::RunCommandResult,
                        EventType::CommandPaneExited, EventType::TabUpdate,
                        EventType::Key, EventType::Mouse, EventType::Timer]);
            if valid {
                request_permission(&PERMISSIONS);
            }
            return;
        }
        self.config = Config::from_map(&configuration);
        if self.config.role == "pastebar" {
            set_selectable(false);
            // Inside the dashboard session the permissions are already granted (same file): ask now.
            // Elsewhere ask at the first click, since a prompt cannot be read in a one-row pane.
            subscribe(&[EventType::PermissionRequestResult, EventType::Mouse, EventType::PaneUpdate]);
            if self.config.tabs { request_permission(&PERMISSIONS); }
            return;
        }
        if self.config.role == "header" {
            set_selectable(false);
            if !self.config.self_url.is_empty() {
                // Same rule as the paste bar: inside the dashboard session the permissions are
                // already granted, ask now; elsewhere ask at the first click.
                subscribe(&[EventType::PermissionRequestResult, EventType::Mouse]);
                if self.config.tabs { request_permission(&PERMISSIONS); }
            }
            return;
        }
        if self.config.role == "help" {
            subscribe(&[EventType::Key, EventType::Mouse]);
            return;
        }
        if self.config.role == "footer" {
            set_selectable(false);
            return;
        }
        subscribe(&[EventType::PermissionRequestResult, EventType::RunCommandResult,
                    EventType::Key, EventType::Mouse, EventType::PaneUpdate]);
        if self.config.valid() {
            self.notice = "Autorisation / Permission: RunCommands".into();
            request_permission(&PERMISSIONS);
        } else {
            self.notice = "Configuration DSOXLab invalide / Invalid configuration".into();
        }
    }

    fn update(&mut self, event: Event) -> bool {
        if self.config.role == "pastebar" { return self.pastebar_update(event); }
        if self.config.role == "header" { return self.header_update(event); }
        if self.config.role == "help" { return self.help_update(event); }
        if self.config.role == "footer" { return false; }
        if let Some(dashboard) = &mut self.dashboard { return dashboard.update(event); }
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                self.notice.clear();
                self.select(View::Course);
                self.start(Action::History);
            }
            Event::PermissionRequestResult(PermissionStatus::Denied) => {
                self.allowed = false;
                self.notice = "Permission refusée / denied. CLI: dsoxlab run".into();
            }
            Event::PaneUpdate(manifest) => {
                let own = get_plugin_ids().plugin_id;
                let panes = manifest.panes.values()
                    .find(|panes| panes.iter().any(|p| p.is_plugin && p.id == own));
                let candidates = panes.map(|panes| panes.iter()
                    .filter(|p| !p.is_plugin && !p.exited && !p.is_held && p.is_selectable && !p.is_suppressed)
                    .collect::<Vec<_>>()).unwrap_or_default();
                let found = choose_terminal(&candidates.iter()
                    .map(|p| (p.id, p.is_plugin, p.is_focused, p.is_selectable, p.is_suppressed))
                    .collect::<Vec<_>>(), self.terminal);
                let terminals: Vec<(u32, String)> = candidates.iter()
                    .map(|p| (p.id, ui::safe_line(&p.title))).collect();
                if found == self.terminal && terminals == self.terminals { return false; }
                self.terminal = found;
                self.terminals = terminals;
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                self.finish(code, &stdout, &context);
                if std::mem::take(&mut self.reload_history) { self.start(Action::History); }
            }
            Event::Key(key) if key.key_modifiers.iter().all(|m| *m == KeyModifier::Shift) => {
                if self.hint.is_some() { return self.hint_key(key_of(key.bare_key)); }
                if self.targets_open { return self.target_key(key_of(key.bare_key)); }
                if self.query.is_some() && !self.help_open { return self.search_key(key_of(key.bare_key)); }
                if self.help_open {
                    if matches!(key.bare_key, BareKey::Esc | BareKey::Char('?')) {
                        self.help_open = false;
                    } else { return false; }
                } else {
                    match key.bare_key {
                        BareKey::Char('1') => self.activate(Control::Course),
                        BareKey::Char('2') => self.activate(Control::Challenge),
                        BareKey::Char('3') => self.activate(Control::Results),
                        BareKey::Char('4') => self.activate(Control::Check),
                        BareKey::Char('g') => self.activate(Control::Guide),
                        BareKey::Char('v') => self.activate(Control::Paste),
                        BareKey::Char('t') => self.activate(Control::Targets),
                        BareKey::Char('c') => self.activate(Control::NativeSelection),
                        BareKey::Char('/') => self.activate(Control::Search),
                        BareKey::Char('f') => if self.selected == View::Results { self.activate(Control::Filter) },
                        BareKey::Char('n') => self.activate(Control::Next),
                        BareKey::Char('p') => self.activate(Control::Prev),
                        BareKey::Tab => {
                            let next = match self.selected {
                                View::Course => Control::Challenge,
                                View::Challenge => Control::Results,
                                View::Results => Control::Course,
                            };
                            self.activate(next);
                        }
                        BareKey::Char('?') => self.activate(Control::Help),
                        BareKey::Char('h') => self.activate(Control::Hint),
                        BareKey::Char('R') => self.activate(Control::Retry),
                        BareKey::Up => self.up(1),
                        BareKey::Down => self.down(1),
                        BareKey::PageUp | BareKey::Char('b') => self.up(self.page_step()),
                        BareKey::PageDown | BareKey::Char(' ') => self.down(self.page_step()),
                        BareKey::Char('k') => self.up(1),
                        BareKey::Char('j') => self.down(1),
                        BareKey::Home => self.page().scroll = 0,
                        BareKey::End => { let page = self.page(); page.scroll = page.max_scroll; },
                        _ => return false,
                    }
                }
            }
            Event::Mouse(Mouse::Hover(row, col)) => {
                let next = self.frame.click(row, col).map(|_| (row, col));
                if next == self.hover { return false; }
                self.hover = next;
            }
            Event::Mouse(Mouse::LeftClick(row, col)) => {
                if self.native_selection { return false; }
                self.hover = None;
                self.copy_note.clear();
                self.inline_sel = None;
                if let Some(control) = self.frame.click(row, col) { self.sel = None; self.activate(control); }
                else if self.hint.is_some() || self.help_open || self.targets_open || self.native_selection { return false; }
                else if self.click_code(row, col) {}
                else if let Some(fraction) = self.frame.bar_fraction(row, col) {
                    let page = self.page();
                    page.scroll = (fraction * page.max_scroll as f64).round() as usize;
                } else { return false; }
            }
            Event::Mouse(Mouse::Hold(row, _)) => if !self.native_selection && self.hint.is_none() && !self.help_open && !self.targets_open && self.drag.is_some() { self.drag_to(row) } else { return false },
            Event::Mouse(Mouse::Release(..)) => if !self.native_selection && self.hint.is_none() && !self.help_open && !self.targets_open && self.drag.is_some() { self.end_drag() } else { return false },
            Event::Mouse(Mouse::ScrollUp(n)) => self.wheel(n, false),
            Event::Mouse(Mouse::ScrollDown(n)) => self.wheel(n, true),
            _ => return false,
        }
        true
    }

    fn pipe(&mut self, message: PipeMessage) -> bool {
        // F10 in the workspace (#479): Zellij broadcasts `dsoxlab_quit` to every plugin, and only
        // the dashboard answers it.
        if let Some(dashboard) = &mut self.dashboard {
            if message.name == "dsoxlab_quit" { dashboard.quit_requested(); return true; }
            return false;
        }
        // The paste bar above the terminal asks the reader, which holds the copied text, to paste it.
        if self.config.role.is_empty() && self.dashboard.is_none() && message.name == "paste" {
            self.paste_requested();
            return true;
        }
        false
    }

    fn render(&mut self, rows: usize, cols: usize) {
        if let Some(dashboard) = &mut self.dashboard { dashboard.render(rows, cols); return; }
        self.frame = self.build_frame(rows, cols);
        self.relayout();
        print!("{}", self.frame.ansi());
    }
}

#[cfg(test)]
mod reference;

#[cfg(test)]
mod tests;
