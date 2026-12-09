use serde::Deserialize;
use std::{collections::BTreeMap, path::PathBuf};
use unicode_width::UnicodeWidthChar;
use zellij_tile::prelude::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Action {
    Challenge,
    Course,
    Check,
}

impl Action {
    fn command(self) -> &'static str {
        match self {
            Self::Challenge => "challenge",
            Self::Course => "course",
            Self::Check => "check",
        }
    }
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
            && !self.target.is_empty()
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
            args.extend(["--json".into(), "--target".into(), self.target.clone()]);
        } else {
            args.push("--no-pager".into());
            if action == Action::Course && self.draft {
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
    pending: Option<Action>,
    selected: Option<Action>,
    text: String,
    scroll: usize,
    max_scroll: usize,
}

register_plugin!(Ui);

impl Ui {
    fn start(&mut self, action: Action) {
        if !self.allowed || !self.config.valid() || self.pending.is_some() {
            return;
        }
        self.selected = Some(action);
        self.pending = Some(action);
        self.scroll = 0;
        self.text = if self.config.fr() { "Chargement…" } else { "Loading…" }.into();
        let argv = self.config.argv(action);
        let args: Vec<&str> = argv.iter().map(String::as_str).collect();
        let env = BTreeMap::from([
            ("DSOXLAB_LANG".into(), self.config.lang.clone()),
            ("DSOXLAB_TARGET".into(), self.config.target.clone()),
            ("NO_COLOR".into(), "1".into()),
            ("TERM".into(), "dumb".into()),
        ]);
        run_command_with_env_variables_and_cwd(
            &args, env, PathBuf::from(&self.config.root),
            BTreeMap::from([("action".into(), action.command().into())]),
        );
    }

    fn finish(&mut self, code: Option<i32>, stdout: &[u8], context: &BTreeMap<String, String>) {
        let Some(action) = self.pending else { return };
        if context.get("action").map(String::as_str) != Some(action.command()) {
            return;
        }
        self.pending = None;
        self.scroll = 0;
        let fr = self.config.fr();
        let failure = if fr {
            "Commande en échec. Consultez la CLI DSOXLab sur l’hôte."
        } else {
            "Command failed. Consult the DSOXLab CLI on the host."
        };
        self.text = if action == Action::Check && matches!(code, Some(0 | 1)) {
            check_summary(stdout, fr).unwrap_or_else(|| failure.into())
        } else if action != Action::Check && code == Some(0) {
            clean(&String::from_utf8_lossy(stdout))
        } else {
            failure.into()
        };
    }

    fn down(&mut self, n: usize) {
        self.scroll = self.scroll.saturating_add(n).min(self.max_scroll);
    }
}

impl ZellijPlugin for Ui {
    fn load(&mut self, configuration: BTreeMap<String, String>) {
        self.config = Config::from_map(&configuration);
        subscribe(&[EventType::PermissionRequestResult, EventType::RunCommandResult,
                    EventType::Key, EventType::Mouse]);
        if self.config.valid() {
            self.text = "Autorisation / Permission: RunCommands".into();
            request_permission(&[PermissionType::RunCommands]);
        } else {
            self.text = "Configuration DSOXLab invalide / Invalid configuration".into();
        }
    }

    fn update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                self.start(Action::Challenge);
            }
            Event::PermissionRequestResult(PermissionStatus::Denied) => {
                self.allowed = false;
                self.text = "Permission refusée / denied. CLI: dsoxlab run".into();
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                self.finish(code, &stdout, &context);
            }
            Event::Key(key) if key.key_modifiers.is_empty() => match key.bare_key {
                BareKey::Char('1') => self.start(Action::Challenge),
                BareKey::Char('2') => self.start(Action::Course),
                BareKey::Char('3') => self.start(Action::Check),
                BareKey::Up => self.scroll = self.scroll.saturating_sub(1),
                BareKey::Down => self.down(1),
                BareKey::PageUp => self.scroll = self.scroll.saturating_sub(10),
                BareKey::PageDown => self.down(10),
                _ => return false,
            },
            Event::Mouse(Mouse::LeftClick(1, _)) => self.start(Action::Challenge),
            Event::Mouse(Mouse::LeftClick(2, _)) => self.start(Action::Course),
            Event::Mouse(Mouse::LeftClick(3, _)) => self.start(Action::Check),
            Event::Mouse(Mouse::ScrollUp(n)) => self.scroll = self.scroll.saturating_sub(n),
            Event::Mouse(Mouse::ScrollDown(n)) => self.down(n),
            _ => return false,
        }
        true
    }

    fn render(&mut self, rows: usize, cols: usize) {
        if rows == 0 || cols == 0 { return; }
        let fr = self.config.fr();
        let menu = if fr { ["1  Mission", "2  Cours", "3  Valider"] }
                   else { ["1  Challenge", "2  Course", "3  Check"] };
        let mut lines = vec!["DSOXLab".to_owned()];
        for (i, label) in menu.iter().enumerate() {
            let action = [Action::Challenge, Action::Course, Action::Check][i];
            let prefix = if self.selected == Some(action) { "> " } else { "  " };
            lines.push(format!("{prefix}{label}"));
        }
        lines.push(if self.pending.is_some() { "…".into() } else { "----------------".into() });
        let body = wrap(&self.text, cols);
        let available = rows.saturating_sub(lines.len());
        self.max_scroll = body.len().saturating_sub(available.max(1));
        self.scroll = self.scroll.min(self.max_scroll);
        lines.extend(body.into_iter().skip(self.scroll).take(available));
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
    fn terminal_controls_and_wide_chars() {
        assert!(!clean("\x1b[31m\rhello").contains('\x1b'));
        assert_eq!(wrap("界abc", 3), vec!["界a", "bc"]);
    }
}
