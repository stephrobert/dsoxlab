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
}

#[cfg(target_arch = "wasm32")]
register_plugin!(Ui);

#[cfg(not(target_arch = "wasm32"))]
fn main() {}

impl Ui {
    fn page(&mut self) -> &mut Page {
        self.pages.entry(self.selected).or_default()
    }

    fn busy(&self, view: View) -> bool {
        self.pending.values().any(|a| a.view() == view)
    }

    fn select(&mut self, view: View) {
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
            Event::Key(key) if key.key_modifiers.is_empty() => match key.bare_key {
                BareKey::Char('1') => self.select(View::Challenge),
                BareKey::Char('2') => self.select(View::Course),
                BareKey::Char('3') => self.select(View::Results),
                BareKey::Char('4') => self.start(Action::Check),
                BareKey::Char('n') if self.selected == View::Course => self.start(Action::CourseNext),
                BareKey::Char('p') if self.selected == View::Course => self.start(Action::CoursePrev),
                BareKey::Char('a') if self.selected == View::Course => self.start(Action::Course),
                BareKey::Up => self.up(1),
                BareKey::Down => self.down(1),
                BareKey::PageUp => self.up(10),
                BareKey::PageDown => self.down(10),
                BareKey::Home => self.page().scroll = 0,
                BareKey::End => { let page = self.page(); page.scroll = page.max_scroll; },
                _ => return false,
            },
            Event::Mouse(Mouse::LeftClick(1, _)) => self.select(View::Challenge),
            Event::Mouse(Mouse::LeftClick(2, _)) => self.select(View::Course),
            Event::Mouse(Mouse::LeftClick(3, _)) => self.select(View::Results),
            Event::Mouse(Mouse::LeftClick(4, _)) => self.start(Action::Check),
            Event::Mouse(Mouse::ScrollUp(n)) => self.up(n),
            Event::Mouse(Mouse::ScrollDown(n)) => self.down(n),
            _ => return false,
        }
        true
    }

    fn render(&mut self, rows: usize, cols: usize) {
        if rows == 0 || cols == 0 { return; }
        let fr = self.config.fr();
        let menu = if fr { ["1  Mission", "2  Cours", "3  Résultats", "4  Lancer validation"] }
                   else { ["1  Challenge", "2  Course", "3  Results", "4  Run check"] };
        let mut lines = vec!["DSOXLab".to_owned()];
        for (i, label) in menu.iter().enumerate() {
            let view = [View::Challenge, View::Course, View::Results, View::Results][i];
            let prefix = if i < 3 && self.selected == view { "> " } else { "  " };
            let busy = if self.busy(view) { " …" } else { "" };
            lines.push(format!("{prefix}{label}{busy}"));
        }
        lines.push(if self.selected == View::Course {
            if fr { "p Préc. / n Suiv. / a Tout" } else { "p Prev / n Next / a All" }.into()
        } else { "----------------".into() });
        let busy = self.busy(self.selected);
        let notice = self.notice.clone();
        let selected = self.selected;
        let page = self.page();
        let content = if !notice.is_empty() { notice.as_str() }
            else if busy && !page.loaded { if fr { "Chargement…" } else { "Loading…" } }
            else if !page.loaded && selected == View::Results {
                if fr { "Aucune tentative. Choisissez 4 pour valider." }
                else { "No attempt yet. Choose 4 to run checks." }
            } else { page.text.as_str() };
        let body = wrap(content, cols);
        let available = rows.saturating_sub(lines.len());
        page.max_scroll = body.len().saturating_sub(available.max(1));
        page.scroll = page.scroll.min(page.max_scroll);
        lines.extend(body.into_iter().skip(page.scroll).take(available));
        for line in lines.into_iter().take(rows) {
            // Menus occupy exactly one row even on a narrow terminal.
            let clipped = wrap(&line, cols).into_iter().next().unwrap_or_default();
            println!("{clipped}");
        }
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
    fn terminal_controls_and_wide_chars() {
        assert!(!clean("\x1b[31m\rhello").contains('\x1b'));
        assert_eq!(wrap("界abc", 3), vec!["界a", "bc"]);
    }
}
