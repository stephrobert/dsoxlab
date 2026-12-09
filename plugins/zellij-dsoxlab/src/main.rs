mod ui;
use ui::{Control, Frame, Style};

use serde::Deserialize;
use std::{collections::BTreeMap, path::PathBuf};
use unicode_width::UnicodeWidthChar;
#[cfg(target_arch = "wasm32")]
use zellij_tile::prelude::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Action {
    Challenge,
    Course,
    CourseNext,
    CoursePrev,
    Check,
}

impl Action {
    fn command(self) -> &'static str {
        match self {
            Self::Challenge => "challenge",
            Self::Course | Self::CourseNext | Self::CoursePrev => "course",
            Self::Check => "check",
        }
    }

    fn view(self) -> View {
        match self {
            Self::Challenge => View::Challenge,
            Self::Course | Self::CourseNext | Self::CoursePrev => View::Course,
            Self::Check => View::Results,
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
enum View {
    #[default]
    Challenge,
    Course,
    Results,
}

#[derive(Default)]
struct Page {
    text: String,
    scroll: usize,
    max_scroll: usize,
    loaded: bool,
}

#[derive(Default)]
struct Config {
    python: String,
    root: String,
    lab: String,
    target: String,
    lang: String,
    draft: bool,
}

impl Config {
    fn from_map(map: &BTreeMap<String, String>) -> Self {
        let get = |key: &str| map.get(key).cloned().unwrap_or_default();
        Self {
            python: get("python"),
            root: get("root"),
            lab: get("lab"),
            target: get("target"),
            lang: get("lang"),
            draft: get("draft") == "true",
        }
    }

    fn valid(&self) -> bool {
        PathBuf::from(&self.python).is_absolute()
            && PathBuf::from(&self.root).is_absolute()
            && !self.lab.is_empty()
            && !self.lab.starts_with('-')
            && !self.target.starts_with('-')
    }

    fn fr(&self) -> bool {
        self.lang == "fr"
    }

    fn argv(&self, action: Action) -> Vec<String> {
        let mut args = vec![
            self.python.clone(), "-c".into(),
            "from dsoxlab.cli import main; main()".into(),
            action.command().into(), self.lab.clone(),
            "--lab-home".into(), self.root.clone(),
        ];
        if action == Action::Check {
            args.push("--json".into());
            if !self.target.is_empty() {
                args.extend(["--target".into(), self.target.clone()]);
            }
        } else {
            args.push("--no-pager".into());
            match action {
                Action::CourseNext => args.push("--next".into()),
                Action::CoursePrev => args.push("--prev".into()),
                _ => {},
            }
            if action != Action::Challenge && self.draft {
                args.push("--drafts".into());
            }
        }
        args
    }
}

#[derive(Deserialize)]
struct Report {
    check: Check,
}

#[derive(Deserialize)]
struct Check {
    status: String,
    passed: u64,
    total: u64,
    score: u64,
    max_score: u64,
    // Mandatory: never assume detailed feedback is allowed.
    output_withheld: bool,
    #[serde(default)]
    criteria: Option<Vec<Criterion>>,
}

#[derive(Deserialize)]
struct Criterion {
    id: String,
    state: String,
    #[serde(default)]
    mention: Option<String>,
}

fn clean(text: &str) -> String {
    // No terminal escape sequences, CR, or other controls from child output.
    text.chars()
        .filter(|c| *c == '\n' || *c == '\t' || !c.is_control())
        .filter(|c| !matches!(*c, '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}'))
        .collect::<String>()
        .replace('\t', "    ")
}

fn check_summary(bytes: &[u8], fr: bool) -> Option<String> {
    let report: Report = serde_json::from_slice(bytes).ok()?;
    let c = report.check;
    let verdict = match (c.status.as_str(), fr) {
        ("passed", true) => "Validation réussie",
        ("passed", false) => "Validation passed",
        ("failed", true) => "Validation non réussie",
        ("failed", false) => "Validation failed",
        ("not_measured", true) => "Aucune mesure",
        ("not_measured", false) => "Not measured",
        _ => return None,
    };
    if c.output_withheld || c.status == "not_measured" {
        return Some(verdict.to_owned());
    }
    let mut result = format!("{verdict}\n\n{}/{} tests\n{}/{} points\n", c.passed, c.total, c.score, c.max_score);
    for criterion in c.criteria.unwrap_or_default() {
        let label = criterion.mention.as_deref().filter(|s| !s.is_empty()).unwrap_or(&criterion.id);
        result.push_str(&format!("\n[{}] {}", clean(&criterion.state), clean(label)));
    }
    Some(result)
}

fn visible_score(bytes: &[u8]) -> Option<(u64, u64)> {
    let c = serde_json::from_slice::<Report>(bytes).ok()?.check;
    if c.output_withheld || !matches!(c.status.as_str(), "passed" | "failed") || c.max_score == 0 {
        return None;
    }
    Some((c.score.min(c.max_score), c.max_score))
}

fn wrap(text: &str, width: usize) -> Vec<String> {
    let width = width.max(1);
    let mut result = Vec::new();
    for line in text.split('\n') {
        let mut chunk = String::new();
        let mut used = 0;
        for c in line.chars() {
            let size = c.width().unwrap_or(0);
            if size > width {
                continue;
            }
            if used + size > width {
                result.push(std::mem::take(&mut chunk));
                used = 0;
            }
            chunk.push(c);
            used += size;
        }
        result.push(chunk);
    }
    result
}

#[derive(Default)]
struct Ui {
    config: Config,
    allowed: bool,
    pending: BTreeMap<u64, Action>,
    request_id: u64,
    selected: View,
    pages: BTreeMap<View, Page>,
    notice: String,
    frame: Frame,
    search: Option<String>,
    editing_search: bool,
    help_open: bool,
    score: Option<(u64, u64)>,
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
    let view = match args.get(4).map(String::as_str) {
        Some("results") => View::Results,
        Some("course") => View::Course,
        _ => View::Challenge,
    };
    let mut demo = Ui {
        config: Config { lab: "linux-systemd-demo".into(), target: "ubuntu".into(),
            lang: "fr".into(), ..Config::default() },
        allowed: true, selected: view, score: Some((75, 100)), ..Ui::default()
    };
    let text = match view {
        View::Challenge => "DEMONSTRATION — Réparer le service nginx.\n\n1. Diagnostiquer la panne.\n2. Corriger la configuration.\n3. Vérifier la persistance.",
        View::Course => "DEMONSTRATION — Les services systemd\n\nAfficher le statut :\n  systemctl status nginx\n\nActiver au démarrage :\n  systemctl enable nginx",
        View::Results => "DEMONSTRATION — Validation non réussie\n\n3/4 tests\n75/100 points\n\n[passed] Installation\n[passed] Configuration\n[passed] Service actif\n[failed] Persistance",
    };
    demo.pages.insert(view, Page { text: text.into(), loaded: true, ..Page::default() });
    print!("{}", demo.build_frame(rows, cols).ansi());
}


impl Ui {
    fn page(&mut self) -> &mut Page {
        self.pages.entry(self.selected).or_default()
    }

    fn busy(&self, view: View) -> bool {
        self.pending.values().any(|a| a.view() == view)
    }

    fn select(&mut self, view: View) {
        if self.selected != view {
            self.search = None;
            self.editing_search = false;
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
        if !self.allowed || !self.config.valid() || self.busy(action.view()) {
            return None;
        }
        if self.selected != action.view() || action != Action::Check {
            self.search = None;
            self.editing_search = false;
        }
        self.selected = action.view();
        self.request_id = self.request_id.checked_add(1)?;
        self.pending.insert(self.request_id, action);
        Some(self.request_id)
    }

    #[cfg(target_arch = "wasm32")]
    fn start(&mut self, action: Action) {
        let Some(id) = self.reserve(action) else { return };
        let argv = self.config.argv(action);
        let args: Vec<&str> = argv.iter().map(String::as_str).collect();
        let env = BTreeMap::from([
            ("DSOXLAB_LANG".into(), self.config.lang.clone()),
            ("DSOXLAB_TARGET".into(), self.config.target.clone()),
            ("NO_COLOR".into(), "1".into()),
            ("TERM".into(), "dumb".into()),
            ("COLUMNS".into(), "80".into()),
        ]);
        run_command_with_env_variables_and_cwd(
            &args, env, PathBuf::from(&self.config.root),
            BTreeMap::from([("request_id".into(), id.to_string())]),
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
        let failure = if fr {
            "Commande en échec. Consultez la CLI DSOXLab sur l’hôte."
        } else {
            "Command failed. Consult the DSOXLab CLI on the host."
        };
        if action == Action::Check {
            // Derive display state from the same authoritative policy as the
            // result text; no score survives an exam or failed transport.
            self.score = if matches!(code, Some(0 | 1)) && stdout.len() <= 2 * 1024 * 1024 {
                visible_score(stdout)
            } else { None };
        }
        let text = if stdout.len() > 2 * 1024 * 1024 {
            if fr { "Réponse trop volumineuse. Utilisez la CLI." }
            else { "Response too large. Use the CLI." }.into()
        } else if action == Action::Check && matches!(code, Some(0 | 1)) {
            check_summary(stdout, fr).unwrap_or_else(|| failure.into())
        } else if action != Action::Check && code == Some(0) {
            clean(&String::from_utf8_lossy(stdout))
        } else {
            failure.into()
        };
        self.pages.insert(action.view(), Page { text, loaded: true, ..Page::default() });
    }

    fn down(&mut self, n: usize) {
        let page = self.page();
        page.scroll = page.scroll.saturating_add(n).min(page.max_scroll);
    }

    fn up(&mut self, n: usize) {
        let page = self.page();
        page.scroll = page.scroll.saturating_sub(n);
    }

    fn activate(&mut self, control: Control) {
        match control {
            Control::Mission => self.select(View::Challenge),
            Control::Course => self.select(View::Course),
            Control::Results => self.select(View::Results),
            Control::Check => self.start(Action::Check),
            Control::Previous => self.start(Action::CoursePrev),
            Control::Next => self.start(Action::CourseNext),
            Control::All => self.start(Action::Course),
            Control::Search => {
                self.search.get_or_insert_with(String::new);
                self.editing_search = true;
            }
            Control::CloseSearch => {
                self.search = None;
                self.editing_search = false;
            }
            Control::FindNext => {
                self.editing_search = false;
                self.find_next();
            }
            Control::Help => { self.help_open = true; self.editing_search = false; }
            Control::CloseHelp => self.help_open = false,
            Control::Up => self.up(1),
            Control::Down => self.down(1),
        }
    }

    fn find_next(&mut self) {
        let Some(query) = self.search.as_ref().filter(|q| !q.is_empty()) else { return };
        let query = query.to_lowercase();
        let width = self.content_width();
        let page = self.page();
        let lines = wrap(&page.text, width);
        let len = lines.len();
        if len == 0 { return; }
        let start = page.scroll.saturating_add(1).min(len);
        if let Some(index) = (start..len).chain(0..start)
            .find(|&i| lines[i].to_lowercase().contains(&query)) {
            page.scroll = index.min(page.max_scroll);
        }
    }

    fn content_width(&self) -> usize {
        self.frame_width().saturating_sub(2).max(1)
    }

    fn frame_width(&self) -> usize {
        self.frame.width()
    }

    fn build_frame(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::new(rows, cols);
        if rows == 0 || cols == 0 { return frame; }
        let fr = self.config.fr();
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
        if rows < 16 || cols < 24 {
            frame.line(" DSOXLab ", Style::Header);
            frame.line(tr("Agrandir le panneau", "Enlarge the pane"), Style::Muted);
            frame.line("1 / 2 / 3 / 4", Style::Normal);
            return frame;
        }
        frame.line(" DSOXLab  /  WORKSPACE ", Style::Header);
        let target = if self.config.target.is_empty() { tr("Local", "Local") } else { &self.config.target };
        frame.line(&format!("{} · {}", self.config.lab, target), Style::Muted);

        if self.help_open {
            frame.button(tr("Fermer [Esc]", "Close [Esc]"), Control::CloseHelp, Style::Active, true);
            frame.end_buttons();
            for text in [
                tr("1 Mission · 2 Cours · 3 Résultats", "1 Mission · 2 Course · 3 Results"),
                tr("4 Lance une validation", "4 Runs a check"),
                tr("p/n Sections · a Tout", "p/n Sections · a All"),
                tr("/ Rechercher · Entrée Suivant", "/ Search · Enter Next"),
                tr("Flèches / Page / Home / End", "Arrows / Page / Home / End"),
                tr("F6 Changer de panneau", "F6 Switch pane"),
                tr("F10 Fermer la session", "F10 Close workspace"),
                tr("Les raccourcis Vim restent dans le SSH.", "Vim shortcuts stay in SSH."),
            ] {
                for line in wrap(text, cols) {
                    if frame.row() >= rows.saturating_sub(1) { break; }
                    frame.line(&line, Style::Normal);
                }
            }
            frame.footer(tr(" Aide DSOXLab ", " DSOXLab help "));
            return frame;
        }

        for (view, label, control) in [
            (View::Challenge, tr("1 Mission", "1 Mission"), Control::Mission),
            (View::Course, tr("2 Cours", "2 Course"), Control::Course),
            (View::Results, tr("3 Résultats", "3 Results"), Control::Results),
        ] {
            frame.button(label, control,
                if self.selected == view { Style::Active } else { Style::Button }, true);
        }
        frame.end_buttons();
        let checking = self.busy(View::Results);
        frame.button(
            if checking { tr("Validation…", "Checking…") } else { tr("▶ 4 Valider", "▶ 4 Check") },
            Control::Check, Style::Primary, self.allowed && !checking,
        );
        frame.button("? ", Control::Help, Style::Button, true);
        frame.end_buttons();

        let course = self.selected == View::Course;
        if course {
            let ready = self.allowed && !self.busy(View::Course);
            frame.button(tr("‹ Préc.", "‹ Prev"), Control::Previous, Style::Button, ready);
            frame.button(tr("Suiv. ›", "Next ›"), Control::Next, Style::Button, ready);
            frame.button(tr("Tout", "All"), Control::All, Style::Button, ready);
            frame.end_buttons();
        }
        let readable = self.selected != View::Results;
        if readable {
            if let Some(query) = self.search.as_ref() {
                frame.line(&format!("{} {}{}", tr("Recherche:", "Search:"), query,
                    if self.editing_search { "▏" } else { "" }), Style::Active);
                frame.button(tr("Modifier", "Edit"), Control::Search, Style::Button, true);
                frame.button(tr("Suivant", "Next match"), Control::FindNext, Style::Button, !query.is_empty());
                frame.button("×", Control::CloseSearch, Style::Button, true);
            } else {
                frame.button(tr("/ Rechercher", "/ Search"), Control::Search, Style::Button, true);
            }
            frame.end_buttons();
        }
        if let Some((score, max)) = self.score {
            let label = format!("{score}/{max} pts");
            frame.line(&format!("{} {label}", tr("Dernier score:", "Last score:")), Style::Good);
            let bar = ui::progress(score, max, cols.saturating_sub(1));
            let (done, rest) = bar.split_at(bar.find('─').unwrap_or(bar.len()));
            frame.span(done, Style::Good);
            frame.span(rest, Style::Muted);
            frame.newline();
        }

        // Every frame is rebuilt at the new size; stale click regions are discarded.
        let busy = self.busy(self.selected);
        let notice = self.notice.clone();
        let selected = self.selected;
        let query = self.search.as_ref().map(|q| q.to_lowercase()).unwrap_or_default();
        let page = self.page();
        let content = if !notice.is_empty() { notice.as_str() }
            else if busy && !page.loaded { tr("Chargement…", "Loading…") }
            else if !page.loaded && selected == View::Results {
                tr("Aucune tentative. Cliquez sur Valider.", "No attempt yet. Click Check.")
            } else { page.text.as_str() };
        let body = wrap(content, cols.saturating_sub(2).max(1));
        if !query.is_empty() && frame.row() < rows.saturating_sub(3) {
            let count = body.iter().filter(|line| line.to_lowercase().contains(&query)).count();
            frame.line(&format!("{}: {count}", tr("Lignes trouvées", "Matching lines")), Style::Muted);
        }
        let available = rows.saturating_sub(frame.row().saturating_add(2));
        page.max_scroll = body.len().saturating_sub(available.max(1));
        page.scroll = page.scroll.min(page.max_scroll);
        if available > 0 {
            let total = body.len();
            let scroll = page.scroll;
            for (index, line) in body.iter().enumerate().skip(scroll).take(available) {
                frame.span(" ", Style::Normal);
                let style = if !query.is_empty() && line.to_lowercase().contains(&query) { Style::Match }
                    else if line.starts_with("[passed]") { Style::Good }
                    else if line.starts_with("[failed]") { Style::Bad }
                    else { Style::Normal };
                frame.span(line, style);
                if total > available {
                    let marker = if index == scroll { "▲" }
                        else if index == scroll + available - 1 { "▼" } else { "│" };
                    frame.right(marker, Style::Muted);
                }
                frame.newline();
            }
            if frame.row() < rows - 1 {
                frame.button("↑", Control::Up, Style::Button, page.scroll > 0);
                frame.button("↓", Control::Down, Style::Button, page.scroll < page.max_scroll);
                frame.span(&format!(" {}/{}", (page.scroll + 1).min(total), total), Style::Muted);
            }
        }
        // Never overwrite an action with a footer on a short terminal.
        if frame.row() < rows - 1 {
            frame.footer(if checking { tr(" Validation en cours… ", " Checking… ") }
                else { tr(" F6 Panneau · F10 Quitter ", " F6 Pane · F10 Quit ") });
        }
        frame
    }

}

#[cfg(target_arch = "wasm32")]
impl ZellijPlugin for Ui {
    fn load(&mut self, configuration: BTreeMap<String, String>) {
        self.config = Config::from_map(&configuration);
        subscribe(&[EventType::PermissionRequestResult, EventType::RunCommandResult,
                    EventType::Key, EventType::Mouse]);
        if self.config.valid() {
            self.notice = "Autorisation / Permission: RunCommands".into();
            request_permission(&[PermissionType::RunCommands]);
        } else {
            self.notice = "Configuration DSOXLab invalide / Invalid configuration".into();
        }
    }

    fn update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                self.notice.clear();
                self.select(View::Challenge);
            }
            Event::PermissionRequestResult(PermissionStatus::Denied) => {
                self.allowed = false;
                self.notice = "Permission refusée / denied. CLI: dsoxlab run".into();
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                self.finish(code, &stdout, &context);
            }
            Event::Key(key) if key.key_modifiers.iter().all(|m| *m == KeyModifier::Shift) => {
                if self.help_open {
                    if matches!(key.bare_key, BareKey::Esc | BareKey::Char('?')) {
                        self.help_open = false;
                    } else { return false; }
                } else if self.editing_search {
                    match key.bare_key {
                        BareKey::Esc => self.activate(Control::CloseSearch),
                        BareKey::Enter => self.activate(Control::FindNext),
                        BareKey::Backspace => { if let Some(q) = self.search.as_mut() { q.pop(); } },
                        BareKey::Char(c) if !c.is_control() => {
                            if let Some(q) = self.search.as_mut() {
                                if q.chars().count() < 128 { q.push(c); }
                            }
                        }
                        _ => return false,
                    }
                } else {
                    match key.bare_key {
                        BareKey::Char('1') => self.activate(Control::Mission),
                        BareKey::Char('2') => self.activate(Control::Course),
                        BareKey::Char('3') => self.activate(Control::Results),
                        BareKey::Char('4') => self.activate(Control::Check),
                        BareKey::Char('n') if self.selected == View::Course => self.activate(Control::Next),
                        BareKey::Char('p') if self.selected == View::Course => self.activate(Control::Previous),
                        BareKey::Char('a') if self.selected == View::Course => self.activate(Control::All),
                        BareKey::Char('/') if self.selected != View::Results => self.activate(Control::Search),
                        BareKey::Enter if self.search.is_some() => self.activate(Control::FindNext),
                        BareKey::Esc => self.activate(Control::CloseSearch),
                        BareKey::Char('?') => self.activate(Control::Help),
                        BareKey::Up => self.up(1),
                        BareKey::Down => self.down(1),
                        BareKey::PageUp => self.up(10),
                        BareKey::PageDown => self.down(10),
                        BareKey::Home => self.page().scroll = 0,
                        BareKey::End => { let page = self.page(); page.scroll = page.max_scroll; },
                        _ => return false,
                    }
                }
            }
            Event::Mouse(Mouse::LeftClick(row, col)) => {
                if let Some(control) = self.frame.click(row, col) { self.activate(control); }
                else { return false; }
            }
            Event::Mouse(Mouse::ScrollUp(n)) => self.up(n),
            Event::Mouse(Mouse::ScrollDown(n)) => self.down(n),
            _ => return false,
        }
        true
    }

    fn render(&mut self, rows: usize, cols: usize) {
        self.frame = self.build_frame(rows, cols);
        print!("{}", self.frame.ansi());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verdict_never_exposes_details() {
        let json = br#"{"check":{"status":"failed","passed":2,"total":3,"score":66,"max_score":100,"output_withheld":true,"criteria":[{"id":"secret","state":"failed"}]}}"#;
        assert_eq!(check_summary(json, false).unwrap(), "Validation failed");
    }

    #[test]
    fn missing_policy_is_rejected() {
        let json = br#"{"check":{"status":"passed","passed":1,"total":1,"score":100,"max_score":100}}"#;
        assert!(check_summary(json, false).is_none());
    }

    #[test]
    fn no_measurement_is_not_a_score() {
        let json = br#"{"check":{"status":"not_measured","passed":0,"total":0,"score":0,"max_score":100,"output_withheld":false}}"#;
        assert_eq!(check_summary(json, false).unwrap(), "Not measured");
    }

    #[test]
    fn normal_check_uses_structured_criteria() {
        let json = br#"{"check":{"status":"failed","passed":1,"total":2,"score":50,"max_score":100,"output_withheld":false,"criteria":[{"id":"service","state":"failed"}],"output":"raw secret"} }"#;
        let text = check_summary(json, false).unwrap();
        assert!(text.contains("50/100 points"));
        assert!(text.contains("[failed] service"));
        assert!(!text.contains("raw secret"));
    }

    #[test]
    fn command_arguments_are_not_shell_code() {
        let config = Config { python: "/venv/bin/python".into(), root: "/some path".into(),
            lab: "lab".into(), target: "x; touch /tmp/no".into(), ..Config::default() };
        let argv = config.argv(Action::Check);
        assert_eq!(argv.last().unwrap(), "x; touch /tmp/no");
        assert!(argv.contains(&"--json".to_owned()));
        assert!(!argv.contains(&"--no-pager".to_owned()));
    }

    #[test]
    fn opening_results_never_reserves_a_check() {
        let mut ui = Ui::default();
        ui.select(View::Results);
        assert!(ui.pending.is_empty());
    }

    fn ready_ui() -> Ui {
        Ui { allowed: true, config: Config {
            python: "/usr/bin/python".into(), root: "/catalog".into(),
            lab: "lab".into(), target: "vm".into(), ..Config::default()
        }, ..Ui::default() }
    }

    #[test]
    fn check_and_course_can_complete_independently() {
        let mut ui = ready_ui();
        let check = ui.reserve(Action::Check).unwrap();
        assert!(ui.reserve(Action::Check).is_none());
        let course = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(0), b"chapter", &BTreeMap::from([("request_id".into(), course.to_string())]));
        ui.finish(Some(1), br#"{"check":{"status":"failed","passed":0,"total":1,"score":0,"max_score":100,"output_withheld":true}}"#,
            &BTreeMap::from([("request_id".into(), check.to_string())]));
        assert_eq!(ui.selected, View::Course);
        assert_eq!(ui.pages[&View::Course].text, "chapter");
        assert_eq!(ui.pages[&View::Results].text, "Validation failed");
        assert!(ui.pending.is_empty());
    }

    #[test]
    fn navigation_preserves_cached_page_and_scroll() {
        let mut ui = ready_ui();
        ui.pages.insert(View::Course, Page { text: "course".into(), scroll: 4, loaded: true, ..Page::default() });
        ui.select(View::Course);
        ui.select(View::Results);
        ui.select(View::Course);
        assert_eq!(ui.page().scroll, 4);
        assert!(ui.pending.is_empty());
        assert!(ui.config.argv(Action::CourseNext).contains(&"--next".into()));
        assert!(ui.config.argv(Action::CoursePrev).contains(&"--prev".into()));
    }

    #[test]
    fn shell_check_has_no_target() {
        let config = Config { python: "/usr/bin/python".into(), root: "/catalog".into(),
            lab: "local-lab".into(), ..Config::default() };
        assert!(config.valid());
        assert!(!config.argv(Action::Check).contains(&"--target".into()));
    }

    #[test]
    fn score_policy_never_leaks_exam_details() {
        let json = br#"{"check":{"status":"passed","passed":2,"total":2,"score":100,"max_score":100,"output_withheld":true}}"#;
        assert_eq!(visible_score(json), None);
        let json = br#"{"check":{"status":"failed","passed":1,"total":2,"score":50,"max_score":100,"output_withheld":false}}"#;
        assert_eq!(visible_score(json), Some((50, 100)));
    }

    #[test]
    fn resize_rebuilds_hitboxes_and_disables_check_while_pending() {
        let mut ui = ready_ui();
        let wide = ui.build_frame(30, 50);
        assert!(wide.visible_rows().iter().any(|l| l.contains("4 Check")));
        let id = ui.reserve(Action::Check).unwrap();
        let narrow = ui.build_frame(22, 24);
        assert!((0..22).all(|row| (0..24).all(|col| narrow.click(row, col) != Some(Control::Check))));
        ui.pending.remove(&id);
        let enabled = ui.build_frame(22, 24);
        assert!((0..22).any(|row| (0..24).any(|col| enabled.click(row, col) == Some(Control::Check))));
    }

    #[test]
    fn search_is_local_and_does_not_run_commands() {
        let mut ui = ready_ui();
        ui.selected = View::Course;
        ui.pages.insert(View::Course, Page {
            text: "intro\nsecond\nneedle\nend".into(), loaded: true,
            max_scroll: 3, ..Page::default()
        });
        ui.search = Some("needle".into());
        ui.frame = Frame::new(20, 40);
        ui.find_next();
        assert_eq!(ui.page().scroll, 2);
        assert!(ui.pending.is_empty());
    }

    #[test]
    fn small_frame_has_no_invisible_buttons() {
        let mut ui = ready_ui();
        let frame = ui.build_frame(8, 15);
        assert!(frame.visible_rows().iter().any(|r| r.contains("Enlarge")));
        assert!((0..8).all(|row| (0..15).all(|col| frame.click(row, col).is_none())));
    }

    #[test]
    fn result_frame_does_not_invent_a_score() {
        let mut ui = ready_ui();
        ui.selected = View::Results;
        let frame = ui.build_frame(24, 42);
        assert!(!frame.visible_rows().iter().any(|r| r.contains("pts")));
        assert!(frame.visible_rows().iter().any(|r| r.contains("No attempt")));
    }

    #[test]
    fn terminal_controls_and_wide_chars() {
        assert!(!clean("\x1b[31m\rhello").contains('\x1b'));
        assert_eq!(wrap("界abc", 3), vec!["界a", "bc"]);
    }
}
