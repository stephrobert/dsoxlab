mod markdown;
mod ui;
mod theme;
mod brand;
use theme::Theme;
mod dashboard;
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

fn parse_doc(stdout: &[u8]) -> Option<DocJson> {
    serde_json::from_slice::<DocJson>(stdout).ok().filter(|d| d.schema == 1)
}

/// What to put on the clipboard for lines `from..=to` of a code block: the
/// source as written, minus a leading shell prompt (`$ `) that would not run.
/// What the paste bar needs: the panes of its tab, and to message the reader.
#[cfg(target_arch = "wasm32")]
const PASTEBAR_PERMISSIONS: [PermissionType; 2] =
    [PermissionType::ReadApplicationState, PermissionType::MessageAndLaunchOtherPlugins];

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

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum State {
    Satisfied,
    Unsatisfied,
    NotEvaluated,
    Skipped,
}

impl State {
    // Engine states are satisfied, unsatisfied, not_evaluated and skipped.
    // The first two historical names are still read.
    fn parse(raw: &str) -> Self {
        match raw {
            "satisfied" | "passed" => Self::Satisfied,
            "unsatisfied" | "failed" => Self::Unsatisfied,
            "skipped" => Self::Skipped,
            _ => Self::NotEvaluated,
        }
    }
}

#[derive(Clone, Debug)]
struct CriterionView {
    label: String,
    state: State,
    observation: Option<String>,
    cleanup_failed: bool,
}

#[derive(Deserialize)]
struct HistoryDoc {
    schema: u64,
    state: String,
    #[serde(default)]
    policy: String,
    #[serde(default)]
    attempts: Vec<AttemptDoc>,
    best: Option<ScoreDoc>,
    last: Option<LastDoc>,
}

#[derive(Deserialize)]
struct AttemptDoc {
    #[serde(default)]
    at: String,
    score: u64,
    max: u64,
    passed: u64,
    total: u64,
}

#[derive(Deserialize)]
struct ScoreDoc {
    score: u64,
    max: u64,
}

#[derive(Deserialize)]
struct LastDoc {
    status: Option<String>,
    score: Option<u64>,
    max: Option<u64>,
    passed: Option<u64>,
    total: Option<u64>,
    verdict: Option<bool>,
    criteria: Option<Vec<HistoryCriterion>>,
}

#[derive(Deserialize)]
struct HistoryCriterion {
    label: String,
    state: String,
    mention: Option<String>,
    observation: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum HistoryState {
    None,
    Withheld,
    Measured,
}

#[derive(Clone, Debug)]
struct History {
    state: HistoryState,
    // Newest first: (date, score, max, passed, total).
    attempts: Vec<(String, u64, u64, u64, u64)>,
    best: Option<(u64, u64)>,
    last: Option<ResultView>,
    verdict: Option<bool>,
    exam: bool,
}

/// Read the engine's filtered view. Anything unexpected is refused as a whole.
#[derive(Clone, Debug, PartialEq, Eq)]
struct HintDetails {
    position: u64,
    total: u64,
    cost: u64,
    spent: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum HintPopup {
    /// The cost is announced; nothing is charged until the learner says yes.
    Asking(HintDetails),
    /// The learner said yes: the engine is charging and reading the hint.
    Working,
    Revealed(HintDetails, String),
    Message(String),
}

#[derive(Deserialize)]
struct HintDoc {
    schema: u64,
    state: String,
    #[serde(default)]
    position: u64,
    #[serde(default)]
    total: u64,
    #[serde(default)]
    cost: u64,
    #[serde(default)]
    spent: u64,
    text: Option<String>,
}

/// What the learner sees once the engine has answered. A failed command, a
/// document of another version or an answer that does not match the question
/// all say so: nothing is shown as a hint that the engine did not charge.
fn receive_hint(action: Action, code: Option<i32>, stdout: &[u8], fr: bool) -> HintPopup {
    let failure = if fr {
        "Indice indisponible : la commande a échoué. Consultez la CLI DSOXLab sur l’hôte."
    } else {
        "Hint unavailable: the command failed. Consult the DSOXLab CLI on the host."
    };
    let Some(doc) = serde_json::from_slice::<HintDoc>(stdout).ok()
        .filter(|d| code == Some(0) && d.schema == 1 && stdout.len() <= 64 * 1024)
    else { return HintPopup::Message(failure.into()) };
    let details = HintDetails { position: doc.position, total: doc.total, cost: doc.cost, spent: doc.spent };
    match (doc.state.as_str(), action) {
        ("available", Action::Hint) => HintPopup::Asking(details),
        ("revealed", Action::HintReveal) => match doc.text.map(|t| clean(&t)).filter(|t| !t.trim().is_empty()) {
            Some(text) => HintPopup::Revealed(details, text),
            None => HintPopup::Message(failure.into()),
        },
        ("all_used", _) => HintPopup::Message(if fr {
            format!("Tous les indices de ce lab ont été utilisés ({}).", doc.total)
        } else {
            format!("Every hint of this lab has been used ({}).", doc.total)
        }),
        ("none", _) => HintPopup::Message(
            if fr { "Ce lab n'a pas d'indice." } else { "This lab has no hint." }.into()),
        ("not_exercise", _) => HintPopup::Message(
            if fr { "Ce lab ne note personne : il n'y a pas d'indice à demander." }
            else { "This lab grades nobody: there is no hint to ask for." }.into()),
        _ => HintPopup::Message(failure.into()),
    }
}

fn parse_history(bytes: &[u8], fr: bool) -> Option<History> {
    let doc: HistoryDoc = serde_json::from_slice(bytes).ok()?;
    if doc.schema != 1 { return None; }
    let exam = doc.policy == "verdict";
    let state = match doc.state.as_str() {
        "none" => HistoryState::None,
        "withheld" => HistoryState::Withheld,
        "measured" => HistoryState::Measured,
        _ => return None,
    };
    if state == HistoryState::Withheld {
        // Nothing but the verdict, whatever else the document carries.
        let verdict = doc.last.and_then(|l| l.verdict);
        return Some(History { state, attempts: vec![], best: None, last: None, verdict, exam: true });
    }
    let last = doc.last.and_then(|l| {
        let status = l.status?;
        let criteria = l.criteria.unwrap_or_default().into_iter().map(|k| CriterionView {
            label: ui::safe_line(&k.label),
            state: State::parse(&k.state),
            observation: k.observation.map(|o| clean(&o)).filter(|o| !o.trim().is_empty()),
            cleanup_failed: k.mention.as_deref() == Some("teardown_error"),
        }).collect();
        Some(ResultView {
            verdict: verdict_text(&status, fr)?.to_owned(),
            passed_status: status == "passed",
            passed: l.passed?, total: l.total?, score: l.score?, max_score: l.max?, criteria,
        })
    });
    Some(History {
        state,
        attempts: doc.attempts.into_iter()
            .map(|a| (ui::safe_line(&a.at), a.score, a.max, a.passed, a.total)).collect(),
        best: doc.best.map(|b| (b.score, b.max)),
        last, verdict: None, exam,
    })
}

fn spark(values: &[u64]) -> String {
    const BARS: [char; 8] = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█'];
    values.iter().map(|v| BARS[((*v).min(100) as usize * 7 + 50) / 100]).collect()
}

fn history_lines(history: &History, width: usize, fr: bool) -> Vec<DocLine> {
    let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
    let mut lines: Vec<DocLine> = vec![Vec::new(), vec![(tr("Historique", "History").to_owned(), Style::H3)]];
    let Some(first) = history.attempts.first() else { return lines };
    let last = format!("{}/{}", first.1, first.2);
    let best = history.best.map_or(String::new(), |(s, m)| format!(" · {} {s}/{m}", tr("meilleur", "best")));
    lines.push(vec![(format!("{} {last}{best} · {} {}", tr("dernier", "last"), history.attempts.len(),
        tr("tentative(s)", "attempt(s)")), Style::Normal)]);
    // Oldest to newest, as a curve; scales differ, so percentages.
    let percents: Vec<u64> = history.attempts.iter().rev()
        .map(|a| if a.2 == 0 { 0 } else { a.1.min(a.2) * 100 / a.2 }).collect();
    lines.push(vec![(spark(&percents), Style::Good), (format!("  {}", tr("ancien → récent", "old → recent")), Style::Muted)]);
    for (at, score, max, passed, total) in history.attempts.iter().take(8) {
        let date: String = at.chars().take(16).collect::<String>().replace('T', " ");
        let row = format!("{date}  {score}/{max}  {passed}/{total} tests");
        lines.push(vec![(markdown::wrap_plain(&row, width).into_iter().next().unwrap_or_default(), Style::Muted)]);
    }
    lines
}

#[derive(Clone, Debug)]
struct ResultView {
    verdict: String,
    passed_status: bool,
    passed: u64,
    total: u64,
    score: u64,
    max_score: u64,
    criteria: Vec<CriterionView>,
}

#[derive(Default)]
struct Config {
    // Passive chrome panes use the same binary but never request permissions.
    role: String,
    global_chrome: bool,
    tabs: bool,
    multiline_paste: bool,
    python: String,
    root: String,
    lab: String,
    // Human title of the lab, for display only: commands keep using `lab`.
    title: String,
    target: String,
    lang: String,
    draft: bool,
    theme: Theme,
}

impl Config {
    fn from_map(map: &BTreeMap<String, String>) -> Self {
        let get = |key: &str| map.get(key).cloned().unwrap_or_default();
        Self {
            role: get("role"),
            global_chrome: get("global_chrome") == "true",
            tabs: get("tabs") == "true",
            multiline_paste: get("multiline_paste") == "true",
            python: get("python"),
            root: get("root"),
            lab: get("lab"),
            title: ui::safe_line(&get("title")),
            target: get("target"),
            lang: get("lang"),
            draft: get("draft") == "true",
            theme: Theme::parse(&get("theme")),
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

    /// What the header shows: the title of the lab, its identifier when no title was given.
    fn lab_name(&self) -> &str {
        if self.title.trim().is_empty() { &self.lab } else { self.title.trim() }
    }

    /// The words of the shared header: `lab · target`.
    fn context(&self) -> String {
        let target = if self.target.is_empty() { "local" } else { &self.target };
        format!("{} · {target}", self.lab_name())
    }

    fn argv(&self, action: Action) -> Vec<String> {
        let mut args = vec![
            self.python.clone(), "-c".into(),
            "from dsoxlab.cli import main; main()".into(),
            action.command().into(), self.lab.clone(),
            "--lab-home".into(), self.root.clone(),
        ];
        if matches!(action, Action::Hint | Action::HintReveal) {
            // `--info` only announces the cost: the engine charges on the second call.
            args.push("--json".into());
            if action == Action::Hint { args.push("--info".into()); }
            return args;
        }
        if action == Action::History {
            // The filtered view: the engine applies the exam policy, never us.
            return vec![
                self.python.clone(), "-c".into(), "from dsoxlab.cli import main; main()".into(),
                "scores".into(), "--lab".into(), self.lab.clone(), "--ui".into(),
                "--lab-home".into(), self.root.clone(),
            ];
        }
        if action == Action::Guide {
            // The engine validates the catalogue URL and opens it on the host.
            args.push("--open".into());
        } else if action == Action::Check {
            args.push("--json".into());
            if !self.target.is_empty() {
                args.extend(["--target".into(), self.target.clone()]);
            }
        } else {
            // A document (Markdown source + sections): this plugin lays it out itself.
            args.push("--json".into());
            args.push("--no-pager".into());
            match action {
                Action::Prev => args.push("--prev".into()),
                Action::Next => args.push("--next".into()),
                _ => {}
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
    #[serde(default)]
    observation: Option<String>,
}

fn clean(text: &str) -> String {
    // No terminal escape sequence (nor its payload), CR, or other control
    // from child output.
    strip_terminal(text).replace('\t', "    ")
}

fn humanize(id: &str) -> String {
    let spaced = ui::safe_line(id).replace(['_', '-'], " ");
    let mut chars = spaced.trim().chars();
    chars.next().map(|c| c.to_uppercase().collect::<String>() + chars.as_str()).unwrap_or_default()
}

fn verdict_text(status: &str, fr: bool) -> Option<&'static str> {
    Some(match (status, fr) {
        ("passed", true) => "Validation réussie",
        ("passed", false) => "Validation passed",
        ("failed", true) => "Validation non réussie",
        ("failed", false) => "Validation failed",
        ("not_measured", true) => "Aucune mesure",
        ("not_measured", false) => "Not measured",
        _ => return None,
    })
}

/// Structured dashboard data. `None` when the policy withholds details or
/// nothing was measured: those cases show the verdict text only.
fn result_view(bytes: &[u8], fr: bool) -> Option<ResultView> {
    let c = serde_json::from_slice::<Report>(bytes).ok()?.check;
    if c.output_withheld || !matches!(c.status.as_str(), "passed" | "failed") { return None; }
    let criteria = c.criteria.unwrap_or_default().into_iter().map(|k| CriterionView {
        label: humanize(&k.id),
        state: State::parse(&k.state),
        observation: k.observation.map(|o| clean(&o)).filter(|o| !o.trim().is_empty()),
        cleanup_failed: k.mention.as_deref() == Some("teardown_error"),
    }).collect();
    Some(ResultView {
        verdict: verdict_text(&c.status, fr)?.to_owned(),
        passed_status: c.status == "passed",
        passed: c.passed, total: c.total,
        score: c.score.min(c.max_score), max_score: c.max_score,
        criteria,
    })
}

/// "2/3 criteria met", from the engine's states; nothing when none were recorded.
fn criteria_summary(view: &ResultView, fr: bool) -> Option<String> {
    let total = view.criteria.len();
    if total == 0 { return None; }
    let met = view.criteria.iter().filter(|k| k.state == State::Satisfied).count();
    Some(if fr { format!("{met}/{total} critères satisfaits") } else { format!("{met}/{total} criteria met") })
}

fn result_lines(view: &ResultView, width: usize, fr: bool) -> Vec<DocLine> {
    result_lines_filtered(view, width, fr, 0)
}

/// `filter`: 0 every criterion, 1 those to redo (not satisfied or not evaluated), 2 not evaluated only.
fn result_lines_filtered(view: &ResultView, width: usize, fr: bool, filter: u8) -> Vec<DocLine> {
    let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
    let mut lines: Vec<DocLine> = Vec::new();
    lines.push(vec![(view.verdict.clone(), if view.passed_status { Style::Good } else { Style::Warn })]);
    lines.push(vec![(format!("{}/{} tests · {}/{} {}", view.passed, view.total, view.score,
        view.max_score, tr("points", "points")), Style::Normal)]);
    lines.push(Vec::new());
    if view.criteria.is_empty() { return lines; }
    lines.push(vec![(tr("Critères", "Criteria").to_owned(), Style::H3)]);
    if filter > 0 {
        let name = if filter == 1 { tr("à reprendre", "to redo") } else { tr("non évalués", "not evaluated") };
        lines.push(vec![(format!("{} {name}  (f)", tr("Filtre :", "Filter:")), Style::Muted)]);
    }
    for k in view.criteria.iter().filter(|k| match filter {
        1 => matches!(k.state, State::Unsatisfied | State::NotEvaluated),
        2 => k.state == State::NotEvaluated,
        _ => true,
    }) {
        let (icon, style) = match k.state {
            State::Satisfied => ("✓", Style::Good),
            State::Unsatisfied => ("✗", Style::Bad),
            State::NotEvaluated => ("!", Style::Warn),
            State::Skipped => ("—", Style::Muted),
        };
        let mut line: DocLine = vec![(format!("{icon} "), style), (k.label.clone(), Style::Normal)];
        if k.state == State::NotEvaluated {
            line.push((format!("  ({})", tr("non évalué", "not evaluated")), Style::Warn));
        }
        if k.cleanup_failed {
            line.push((format!("  ⚠ {}", tr("nettoyage en échec", "cleanup failed")), Style::Warn));
        }
        lines.push(line);
        if let Some(note) = &k.observation {
            if matches!(k.state, State::Unsatisfied | State::NotEvaluated) {
                for (i, part) in markdown::wrap_plain(note, width.saturating_sub(5)).into_iter().enumerate() {
                    let lead = if i == 0 { "  ↳ " } else { "    " };
                    lines.push(vec![(lead.to_owned(), Style::Muted), (part, Style::Muted)]);
                }
            }
        }
    }
    lines.push(Vec::new());
    lines.push(vec![(tr("✓ réussi   ✗ à reprendre   ! non évalué   — sauté",
        "✓ passed   ✗ to redo   ! not evaluated   — skipped").to_owned(), Style::Muted)]);
    if view.criteria.iter().any(|k| k.state == State::NotEvaluated) {
        for part in markdown::wrap_plain(tr(
            "Un critère non évalué n'est pas une erreur de votre travail : un prérequis a empêché le contrôle. Relancez la validation.",
            "A criterion that was not evaluated is not a mistake in your work: a prerequisite stopped the check. Run the check again."), width) {
            lines.push(vec![(part, Style::Muted)]);
        }
    }
    lines
}

fn check_summary(bytes: &[u8], fr: bool) -> Option<String> {
    let report: Report = serde_json::from_slice(bytes).ok()?;
    let c = report.check;
    let verdict = verdict_text(&c.status, fr)?;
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
        // Keep the indentation of continuation lines, break between words.
        let indent: String = line.chars().take_while(|c| *c == ' ').collect();
        let indent_width = indent.chars().count().min(width / 2);
        let indent = " ".repeat(indent_width);
        let mut current = String::new();
        let mut used = 0usize;
        let mut first = true;
        for word in line.trim_start_matches(' ').split(' ') {
            let w: usize = word.chars().map(|c| c.width().unwrap_or(0)).sum();
            let lead = if first { indent_width } else { indent_width };
            if current.is_empty() {
                current.push_str(&indent);
                used = lead;
            } else if used + 1 + w <= width {
                current.push(' ');
                used += 1;
            } else {
                result.push(std::mem::take(&mut current));
                current.push_str(&indent);
                used = indent_width;
            }
            first = false;
            if used + w <= width {
                current.push_str(word);
                used += w;
                continue;
            }
            // A single word wider than the line: split by characters.
            for c in word.chars() {
                let size = c.width().unwrap_or(0);
                if size > width { continue; }
                if used + size > width {
                    result.push(std::mem::take(&mut current));
                    current.push_str(&indent);
                    used = indent_width;
                }
                current.push(c);
                used += size;
            }
        }
        result.push(current.trim_end().to_owned());
    }
    result
}

/// How to leave, in the same words on every screen: Alt+q goes back to the
/// dashboard when the session has one, F10 quits. Without a dashboard there is
/// nowhere to go back to, so Alt+q quits.
fn leave_hints(tabs: bool, fr: bool) -> Vec<(&'static str, &'static str, u8)> {
    let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
    if tabs {
        vec![("Alt+q", tr("Espace de formation", "Learning workspace"), 0), ("F10", tr("Quitter", "Quit"), 0)]
    } else {
        vec![("Alt+q", tr("Quitter", "Quit"), 0)]
    }
}

/// What the page says when its command failed: what happened, then what to do.
fn failure_text(action: Action, code: Option<i32>, lab: &str, fr: bool) -> String {
    let command = match action {
        Action::Check => "check",
        Action::Challenge => "challenge",
        _ => "course",
    };
    let code = code.map_or(String::new(), |c| format!(" (code {c})"));
    let lab = ui::safe_line(lab);
    if fr {
        format!("La commande n'a pas abouti{code}.\n\nR : réessayer.\n\nSi l'erreur revient, lancez dans le terminal :\n    dsoxlab {command} {lab}")
    } else {
        format!("The command did not complete{code}.\n\nR: try again.\n\nIf the error comes back, run in the terminal:\n    dsoxlab {command} {lab}")
    }
}

/// What the user reads after asking for the online guide. The engine prints
/// the validated URL first; a third line means no browser could be opened.
fn guide_toast(code: Option<i32>, stdout: &[u8], fr: bool) -> String {
    let text = clean(&String::from_utf8_lossy(stdout));
    let lines: Vec<&str> = text.lines().map(str::trim).filter(|l| !l.is_empty()).collect();
    let url = lines.first().filter(|u| u.starts_with("https://") || u.starts_with("http://"));
    match (code, url) {
        (Some(0), Some(url)) if lines.len() >= 3 => format!(
            "{} {url}", if fr { "Navigateur indisponible, copiez l'adresse :" } else { "No browser, copy the address:" }),
        (Some(0), Some(url)) => format!("{} {url}", if fr { "Guide ouvert :" } else { "Guide opened:" }),
        _ => if fr { "Guide indisponible : aucune adresse valide pour ce lab." }
             else { "Guide unavailable: no valid address for this lab." }.to_owned(),
    }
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
    let view = match args.get(4).map(String::as_str) {
        Some("results") => View::Results,
        Some("course") => View::Course,
        Some("challenge") => View::Challenge,
        _ => View::Course,
    };
    let mut demo = Ui {
        config: Config { role: args.get(4).filter(|v| matches!(v.as_str(), "header" | "footer" | "pastebar")).cloned().unwrap_or_default(), theme: Theme::parse(&std::env::var("DSOXLAB_IMMERSIVE_THEME").unwrap_or_default()), lab: "linux-systemd-demo".into(), target: "ubuntu".into(),
            title: "DEMONSTRATION Services systemd".into(),
            // A valid configuration, so the preview shows the actions as a learner sees them.
            python: "/usr/bin/python3".into(), root: "/".into(),
            // The layout a lab really gets: chrome panes around the reader, inside a dashboard session.
            global_chrome: std::env::var("DSOXLAB_PREVIEW_CHROME").is_ok(),
            tabs: std::env::var("DSOXLAB_PREVIEW_TABS").is_ok(),
            lang: std::env::var("DSOXLAB_PREVIEW_LANG").unwrap_or_else(|_| "fr".into()), ..Config::default() },
        allowed: true, selected: view, score: (view == View::Results).then_some((60, 100)), ..Ui::default()
    };
    let course = "# DEMONSTRATION · Les services systemd\n\nUn **service** est une unité que `systemd` démarre, surveille et redémarre.\n\n## Afficher le statut\n\n```bash\nsystemctl status nginx   # état détaillé\njournalctl -u nginx -n 20\n```\n\n> [!WARNING]\n> Ne désactivez jamais `sshd` sur une machine distante.\n\n| Commande | Effet |\n|---|---|\n| `enable` | démarre au boot |\n| `disable` | ne démarre plus au boot |\n\n- Étape 1 : lire l'état\n  - actif ou inactif\n- Étape 2 : corriger\n";
    let challenge = "# DEMONSTRATION · Réparer le service nginx\n\n**Mission.** Diagnostiquer la panne, corriger la configuration et vérifier la persistance.\n\n1. Diagnostiquer la panne.\n2. Corriger la configuration.\n3. Vérifier la persistance après redémarrage.\n";
    // Developer preview of a real document: --preview ROWS COLS course FILE.md
    let from_file = args.get(5).and_then(|path| std::fs::read_to_string(path).ok());
    let text = match view {
        _ if from_file.is_some() => from_file.as_deref().unwrap_or(""),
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
    if args.get(4).map(String::as_str) == Some("failed") {
        let text = failure_text(Action::Course, Some(2), &demo.config.lab, demo.config.fr());
        demo.pages.insert(View::Course, Page { text, loaded: true, failed: true, ..Page::default() });
    }
    print!("{}", demo.build_frame(rows, cols).ansi());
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
            Control::Dashboard(_) => {},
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
            }
            Event::PaneUpdate(manifest) => {
                let own = get_plugin_ids().plugin_id;
                self.reader_id = manifest.panes.values()
                    .find(|panes| panes.iter().any(|p| p.is_plugin && p.id == own))
                    .and_then(|panes| panes.iter().find(|p| p.is_plugin && p.is_selectable && p.id != own))
                    .map(|p| p.id);
            }
            Event::Mouse(Mouse::LeftClick(..)) => {
                if self.allowed { self.send_paste(); }
                else {
                    self.click_pending = true;
                    request_permission(&PASTEBAR_PERMISSIONS);
                }
            }
            _ => {}
        }
        false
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
        let destination = self.terminals.iter().find(|(i, _)| *i == id).map(|(_, n)| n.as_str()).unwrap_or("terminal");
        self.copy_note = if self.config.fr() { format!("Texte envoyé : {destination} #{id}") } else { format!("Text sent: {destination} #{id}") };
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
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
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

    fn build_reader(&mut self, rows: usize, cols: usize) -> Frame {
        let hover = self.hover;
        let mut frame = Frame::themed(rows, cols, self.config.theme, hover);
        if rows == 0 || cols == 0 { return frame; }
        let fr = self.config.fr();
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
        // Full-width passive bars are separate real Zellij panes.
        // They do not execute actions, grade or show cached results.
        if self.config.role == "pastebar" {
            frame.action("v", tr("Coller le code copié dans ce terminal", "Paste the copied code into this terminal"),
                Control::Paste, true, false);
            return frame;
        }
        if self.config.role == "header" {
            // Same chip and same band as the dashboard: one application, two screens.
            let context = self.config.context();
            if rows >= brand::ICON.len() && cols >= 32 && self.config.theme != Theme::Classic {
                let offset = brand::ICON[0].chars().count();
                for (i, glyphs) in brand::ICON.iter().enumerate() {
                    frame.span(glyphs, Style::H2);
                    if i == 1 {
                        frame.region(1, offset, cols);
                        frame.brand_bar(&format!("Lab  ▸  {context}"));
                        frame.region(2, 0, cols);
                    } else { frame.newline(); }
                }
            } else {
                frame.brand_bar(&format!("Lab  ▸  {context}"));
            }
            return frame;
        }
        if self.config.role == "footer" {
            frame.hint_bar(&[
                ("F5", tr("Plein écran", "Fullscreen"), 1),
                ("F6", tr("Changer de panneau", "Switch pane"), 0),
                ("F7/F8", tr("Haut/bas", "Up/down"), 3),
                ("F9", tr("Terminal +", "Terminal +"), 2),
            ].into_iter().chain(leave_hints(self.config.tabs, fr)).collect::<Vec<_>>().as_slice());
            return frame;
        }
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
        if self.targets_open {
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
            return frame;
        }
        if self.help_open {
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
                (tr("Session", "Session"), vec![
                    tr("F5  plein écran / retour · F6  colonne", "F5  fullscreen / restore · F6  column"),
                    tr("F7 / F8  panneau haut / bas", "F7 / F8  pane up / down"),
                    tr("F9  nouveau terminal (flottant)", "F9  new terminal (floating)"),
                    if self.config.tabs { tr("Alt+q  revenir à l'espace de formation · Alt+w  fermer ce lab", "Alt+q  back to the learning workspace · Alt+w  close this lab") }
                    else { tr("Alt+q  quitter (aucun espace de formation dans cette session)", "Alt+q  quit (no learning workspace in this session)") },
                    tr("F10  quitter DSOXLab", "F10  quit DSOXLab"),
                    tr("Dans le terminal SSH, vim garde ses touches.", "In the SSH terminal, vim keeps its keys."),
                ]),
            ] {
                lines.push((title.to_owned(), Style::Active));
                for item in items {
                    for l in wrap(item, cols.saturating_sub(6)) { lines.push((format!("  {l}"), Style::Normal)); }
                }
                lines.push((String::new(), Style::Normal));
            }
            for (line, style) in lines.iter().take(inner) { frame.inner_line(line, *style); }
            frame.hint_bar(&[("Esc", tr("Fermer", "Close"), 0)]);
            return frame;
        }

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
                    if *style == Style::Hint { chips.entry(i).or_default().push((col, col + w, text.clone())); }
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
                        EventType::CommandPaneExited,
                        EventType::Key, EventType::Mouse, EventType::Timer]);
            if valid {
                request_permission(&[PermissionType::RunCommands, PermissionType::ChangeApplicationState,
                                     PermissionType::OpenTerminalsOrPlugins, PermissionType::ReadApplicationState,
                                     // The lab reader of the same file asks for these two: grant once, for both roles.
                                     PermissionType::WriteToClipboard, PermissionType::WriteToStdin,
                                     PermissionType::MessageAndLaunchOtherPlugins]);
            }
            return;
        }
        self.config = Config::from_map(&configuration);
        if self.config.role == "pastebar" {
            set_selectable(false);
            // Inside the dashboard session the permissions are already granted (same file): ask now.
            // Elsewhere ask at the first click, since a prompt cannot be read in a one-row pane.
            subscribe(&[EventType::PermissionRequestResult, EventType::Mouse, EventType::PaneUpdate]);
            if self.config.tabs { request_permission(&PASTEBAR_PERMISSIONS); }
            return;
        }
        if matches!(self.config.role.as_str(), "header" | "footer") {
            set_selectable(false);
            return;
        }
        subscribe(&[EventType::PermissionRequestResult, EventType::RunCommandResult,
                    EventType::Key, EventType::Mouse, EventType::PaneUpdate]);
        if self.config.valid() {
            self.notice = "Autorisation / Permission: RunCommands".into();
            request_permission(&[
                PermissionType::RunCommands, PermissionType::WriteToClipboard,
                PermissionType::WriteToStdin, PermissionType::ReadApplicationState,
                PermissionType::ChangeApplicationState, PermissionType::MessageAndLaunchOtherPlugins,
            ]);
        } else {
            self.notice = "Configuration DSOXLab invalide / Invalid configuration".into();
        }
    }

    fn update(&mut self, event: Event) -> bool {
        if self.config.role == "pastebar" { return self.pastebar_update(event); }
        if matches!(self.config.role.as_str(), "header" | "footer") { return false; }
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
        ui.finish(Some(0), br#"{"schema":1,"kind":"course","markdown":"chapter"}"#, &BTreeMap::from([("request_id".into(), course.to_string())]));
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
        assert!(wide.visible_rows().iter().any(|l| l.contains(" 4 ")));
        assert!(ui.build_frame(30, 80).visible_rows().iter().any(|l| l.contains(" 4  Check")));
        let id = ui.reserve(Action::Check).unwrap();
        let narrow = ui.build_frame(22, 24);
        assert!((0..22).all(|row| (0..24).all(|col| narrow.click(row, col) != Some(Control::Check))));
        ui.pending.remove(&id);
        let enabled = ui.build_frame(22, 24);
        assert!((0..22).any(|row| (0..24).any(|col| enabled.click(row, col) == Some(Control::Check))));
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
        ui.history = parse_history(br#"{"schema":1,"lab":"l","policy":"full","state":"none","attempts":[],"best":null,"last":null}"#, false);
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

#[cfg(test)]
mod dashboard_tests {
    use super::*;

    pub const REPORT: &[u8] = br#"{"check":{"status":"failed","passed":3,"total":5,"score":60,"max_score":100,"output_withheld":false,"criteria":[
        {"id":"hook_execution","state":"satisfied","mention":null,"observation":null},
        {"id":"blocage-action","state":"satisfied","mention":"teardown_error"},
        {"id":"error_handling","state":"unsatisfied","observation":"Exit code 2 expected\u001b]8;;http://x\u0007."},
        {"id":"result_transfer","state":"not_evaluated"},
        {"id":"journal","state":"skipped"}]}}"#;

    fn rows(lines: &[DocLine]) -> Vec<String> {
        lines.iter().map(|l| l.iter().map(|(t, _)| t.as_str()).collect()).collect()
    }

    #[test]
    fn engine_states_are_mapped_not_guessed() {
        assert_eq!(State::parse("satisfied"), State::Satisfied);
        assert_eq!(State::parse("unsatisfied"), State::Unsatisfied);
        assert_eq!(State::parse("not_evaluated"), State::NotEvaluated);
        assert_eq!(State::parse("skipped"), State::Skipped);
        // Anything unknown is "not evaluated", never a pass.
        assert_eq!(State::parse("whatever"), State::NotEvaluated);
    }

    #[test]
    fn dashboard_shows_each_state_with_a_symbol_and_a_colour() {
        let view = result_view(REPORT, false).unwrap();
        let lines = result_lines(&view, 60, false);
        let text = rows(&lines);
        assert!(text.contains(&"✓ Hook execution".to_owned()));
        assert!(text.iter().any(|r| r.starts_with("✗ Error handling")));
        assert!(text.iter().any(|r| r.starts_with("! Result transfer") && r.contains("not evaluated")));
        assert!(text.iter().any(|r| r.starts_with("— Journal")));
        let style_of = |prefix: &str| lines.iter().find(|l| l.first().is_some_and(|s| s.0.starts_with(prefix))).unwrap()[0].1;
        assert_eq!(style_of("✓"), Style::Good);
        assert_eq!(style_of("✗"), Style::Bad);
        assert_eq!(style_of("!"), Style::Warn);
        assert_eq!(style_of("—"), Style::Muted);
    }

    #[test]
    fn teardown_error_is_a_side_note_not_a_label() {
        let text = rows(&result_lines(&result_view(REPORT, true).unwrap(), 60, true));
        let line = text.iter().find(|r| r.contains("Blocage action")).unwrap();
        assert!(line.starts_with('✓'), "the check itself passed: {line}");
        assert!(line.contains("nettoyage en échec"));
        assert!(!text.iter().any(|r| r.contains("teardown_error")));
    }

    #[test]
    fn observation_is_shown_under_failures_and_stripped_of_terminal_codes() {
        let text = rows(&result_lines(&result_view(REPORT, false).unwrap(), 60, false));
        let at = text.iter().position(|r| r.starts_with("✗")).unwrap();
        assert!(text[at + 1].starts_with("  ↳ Exit code 2 expected"));
        assert!(!text.join("\n").contains("http://x"));
    }

    #[test]
    fn withheld_or_unmeasured_checks_have_no_dashboard() {
        let exam = br#"{"check":{"status":"failed","passed":1,"total":2,"score":50,"max_score":100,"output_withheld":true,"criteria":[{"id":"secret","state":"unsatisfied"}]}}"#;
        assert!(result_view(exam, false).is_none());
        let none = br#"{"check":{"status":"not_measured","passed":0,"total":0,"score":0,"max_score":100,"output_withheld":false}}"#;
        assert!(result_view(none, false).is_none());
    }

    #[test]
    fn a_not_evaluated_criterion_is_explained_as_not_the_learner_s_fault() {
        let text = rows(&result_lines(&result_view(REPORT, false).unwrap(), 60, false)).join(" ");
        assert!(text.split_whitespace().collect::<Vec<_>>().join(" ").contains("not a mistake in your work"));
    }

    #[test]
    fn course_and_challenge_ask_for_raw_markdown_and_check_does_not() {
        let config = Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default() };
        assert!(config.argv(Action::Course).contains(&"--json".to_owned()));
        assert!(config.argv(Action::Challenge).contains(&"--json".to_owned()));
        assert!(!config.argv(Action::Check).contains(&"--raw".to_owned()) && config.argv(Action::Check).contains(&"--json".to_owned()));
    }

    #[test]
    fn guide_runs_the_engine_helper_without_building_a_shell_command() {
        let config = Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), target: "t".into(), ..Config::default() };
        let argv = config.argv(Action::Guide);
        assert_eq!(&argv[3..5], ["guide", "l"]);
        assert!(argv.contains(&"--open".to_owned()));
        assert!(!argv.iter().any(|a| a == "--target" || a == "--json"));
    }

    #[test]
    fn guide_feedback_names_the_url_or_the_missing_browser() {
        let ok = b"https://www.stephane-robert.info/docs/x/\nOuverture du guide\n";
        assert_eq!(guide_toast(Some(0), ok, true), "Guide ouvert : https://www.stephane-robert.info/docs/x/");
        let headless = b"https://www.stephane-robert.info/docs/x/\nOpening\nNo browser\n";
        assert!(guide_toast(Some(0), headless, false).starts_with("No browser, copy the address: https://"));
        // A refused URL (no scheme) is never echoed back.
        assert!(!guide_toast(Some(1), b"javascript:alert(1)", false).contains("javascript"));
        assert!(guide_toast(Some(0), b"ftp://x\n", true).starts_with("Guide indisponible"));
    }

    #[test]
    fn guide_is_not_offered_once_the_engine_withheld_details() {
        let mut ui = Ui { allowed: true, config: Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default() }, ..Ui::default() };
        assert!(ui.guide_enabled());
        let id = ui.reserve(Action::Check).unwrap();
        ui.finish(Some(1), br#"{"check":{"status":"failed","passed":0,"total":1,"score":0,"max_score":100,"output_withheld":true}}"#,
            &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(ui.restricted);
        assert!(!ui.guide_enabled());
        let frame = ui.build_frame(24, 80);
        assert!((0..24).all(|r| (0..80).all(|c| frame.click(r, c) != Some(Control::Guide))));
        ui.activate(Control::Guide);
        assert!(ui.pending.is_empty());
    }

    #[test]
    fn opening_the_guide_never_changes_the_visible_tab() {
        let mut ui = Ui { allowed: true, selected: View::Results, config: Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default() }, ..Ui::default() };
        let id = ui.reserve(Action::Guide).unwrap();
        assert_eq!(ui.selected, View::Results);
        assert!(ui.reserve(Action::Guide).is_none());
        ui.finish(Some(0), b"https://www.stephane-robert.info/x/\nOpening\n", &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(ui.toast.contains("https://www.stephane-robert.info/x/"));
        assert_eq!(ui.selected, View::Results);
    }

    #[test]
    fn course_markdown_is_laid_out_at_render_time_for_any_width() {
        let mut ui = Ui::default();
        ui.pages.insert(View::Course, Page {
            text: "# Titre\n\nUn paragraphe assez long pour devoir passer à la ligne dans un petit panneau.\n".into(),
            loaded: true, markdown: true, ..Page::default() });
        for cols in [24usize, 40, 100] {
            let rows = ui.build_frame(30, cols).visible_rows();
            assert!(rows.iter().any(|r| r.contains("Titre")), "{cols}");
            assert!(rows.iter().all(|r| unicode_width::UnicodeWidthStr::width(r.as_str()) <= cols));
        }
    }

    #[test]
    fn stray_osc_payload_from_the_cli_never_reaches_the_page() {
        assert_eq!(clean("a\x1b]8;;https://evil.test\x1b\\b\x1b]8;;\x1b\\"), "ab");
    }
}

#[cfg(test)]
mod history_tests {
    use super::*;

    const MEASURED: &str = r#"{"schema":1,"lab":"l","policy":"first-line","exam_passing_score":null,"state":"measured",
      "attempts":[{"at":"2026-12-09T08:39:06+01:00","score":60,"max":100,"passed":3,"total":5,"hints_used":1},
                  {"at":"2026-12-08T10:00:00+01:00","score":80,"max":100,"passed":4,"total":5,"hints_used":0}],
      "best":{"score":80,"max":100},
      "last":{"status":"failed","score":60,"max":100,"passed":3,"total":5,"verdict":null,
        "criteria":[{"id":"a","label":"Service actif","state":"satisfied","mention":null,"observation":null},
                    {"id":"b","label":"Persistance","state":"unsatisfied","mention":null,"observation":"Ne démarre pas au boot."}]}}"#;

    fn ui() -> Ui {
        Ui { allowed: true, selected: View::Results,
             config: Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default() },
             ..Ui::default() }
    }

    fn history_response(ui: &mut Ui, code: i32, body: &[u8]) {
        let id = ui.reserve(Action::History).unwrap();
        ui.finish(Some(code), body, &BTreeMap::from([("request_id".into(), id.to_string())]));
    }

    #[test]
    fn history_argv_reads_the_filtered_view_and_never_runs_a_check() {
        let config = Config { python: "/p".into(), root: "/r".into(), lab: "demo".into(), ..Config::default() };
        let argv = config.argv(Action::History);
        assert_eq!(&argv[3..8], ["scores", "--lab", "demo", "--ui", "--lab-home"]);
        assert!(!argv.contains(&"check".to_owned()));
    }

    #[test]
    fn opening_results_shows_the_last_attempt_without_any_check() {
        let mut ui = ui();
        history_response(&mut ui, 0, MEASURED.as_bytes());
        assert!(ui.pending.is_empty());
        let rows = ui.build_frame(40, 70).visible_rows().join("\n");
        assert!(rows.contains("Validation failed"), "{rows}");
        assert!(rows.contains("✓ Service actif") && rows.contains("✗ Persistance"));
        assert!(rows.contains("↳ Ne démarre pas au boot."));
        assert!(rows.contains("best 80/100") && rows.contains("2 attempt(s)"));
        assert!(rows.contains("60/100 pts"), "the gauge shows the recorded score");
    }

    #[test]
    fn history_shows_a_curve_and_the_dates() {
        let mut ui = ui();
        history_response(&mut ui, 0, MEASURED.as_bytes());
        let rows = ui.build_frame(40, 70).visible_rows().join("\n");
        assert!(rows.contains("2026-12-09 08:39 60/100 3/5 tests"), "{rows}");
        assert!(rows.contains("▇▅"), "{rows}");
    }

    #[test]
    fn exam_history_shows_the_verdict_and_nothing_else() {
        let mut ui = ui();
        // A misbehaving engine that sends too much: the plugin drops it anyway.
        history_response(&mut ui, 0, br#"{"schema":1,"lab":"l","policy":"verdict","state":"withheld",
            "attempts":[{"at":"x","score":99,"max":100,"passed":5,"total":5}],"best":{"score":99,"max":100},
            "last":{"verdict":true,"score":99,"criteria":[{"label":"Secret","state":"satisfied"}]}}"#);
        assert!(ui.restricted, "no outside resource during an exam");
        let rows = ui.build_frame(30, 70).visible_rows().join("\n");
        assert!(rows.contains("only the verdict") && rows.contains("Last verdict: passed"));
        for forbidden in ["99", "Secret", "attempt", "History"] {
            assert!(!rows.contains(forbidden), "{forbidden}: {rows}");
        }
        assert!(ui.score.is_none());
    }

    #[test]
    fn no_attempt_is_not_a_zero_score() {
        let mut ui = ui();
        history_response(&mut ui, 0, br#"{"schema":1,"lab":"l","policy":"full","state":"none","attempts":[],"best":null,"last":null}"#);
        let rows = ui.build_frame(30, 60).visible_rows().join("\n");
        assert!(rows.contains("No attempt yet") && !rows.contains("0/100"));
        assert!(ui.score.is_none());
    }

    #[test]
    fn a_failed_read_is_said_and_keeps_the_previous_view() {
        let mut ui = ui();
        history_response(&mut ui, 0, MEASURED.as_bytes());
        history_response(&mut ui, 1, b"boom");
        assert!(ui.history_failed && ui.history.is_some());
        let rows = ui.build_frame(40, 70).visible_rows().join("\n");
        assert!(rows.contains("history not refreshed") && rows.contains("✗ Persistance"));
        // Never read at all: unavailable, not "no attempt".
        let mut fresh = self::ui();
        history_response(&mut fresh, 1, b"boom");
        let rows = fresh.build_frame(30, 60).visible_rows().join("\n");
        assert!(rows.contains("History unavailable") && !rows.contains("No attempt"));
    }

    #[test]
    fn unknown_schema_or_state_is_refused() {
        assert!(parse_history(br#"{"schema":2,"state":"none"}"#, false).is_none());
        assert!(parse_history(br#"{"schema":1,"state":"strange"}"#, false).is_none());
        assert!(parse_history(b"not json", false).is_none());
    }

    #[test]
    fn a_check_triggers_a_history_reload_but_a_transport_failure_does_not() {
        let mut ui = ui();
        let id = ui.reserve(Action::Check).unwrap();
        ui.finish(Some(1), br#"{"check":{"status":"failed","passed":0,"total":1,"score":0,"max_score":100,"output_withheld":false}}"#,
            &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(ui.reload_history);
        ui.reload_history = false;
        let id = ui.reserve(Action::Check).unwrap();
        ui.finish(Some(127), b"", &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(!ui.reload_history);
    }

    #[test]
    fn a_fresh_check_wins_over_the_recorded_view() {
        let mut ui = ui();
        history_response(&mut ui, 0, MEASURED.as_bytes());
        let id = ui.reserve(Action::Check).unwrap();
        ui.finish(Some(0), br#"{"check":{"status":"passed","passed":5,"total":5,"score":100,"max_score":100,"output_withheld":false,
            "criteria":[{"id":"only_one","state":"satisfied"}]}}"#, &BTreeMap::from([("request_id".into(), id.to_string())]));
        let rows = ui.build_frame(40, 70).visible_rows().join("\n");
        assert!(rows.contains("Validation passed") && rows.contains("Only one"));
        assert!(!rows.contains("Persistance"));
    }
}

#[cfg(test)]
mod layout_tests {
    use super::*;

    #[test]
    fn passive_chrome_fits_a_single_terminal_row() {
        let mut ui = Ui::default();
        ui.config.role = "header".into();
        ui.config.lab = "linux-demo".into();
        let frame = ui.build_frame(1, 80);
        assert!(frame.visible_rows()[0].contains("linux-demo"));
        assert!(frame.click(0, 0).is_none());
        let large = ui.build_frame(5, 80).visible_rows();
        assert!(large[0].contains(brand::ICON[0].trim()));
        // Same chip as the dashboard, beside the logo, and the title when the host gave one.
        assert!(large[1].contains("⬢ dsoxlab") && large[1].contains("linux-demo"));
        assert!(large[2].starts_with(brand::ICON[2]));
        ui.config.title = "Services systemd".into();
        let titled = ui.build_frame(1, 80).visible_rows();
        assert!(titled[0].contains("⬢ dsoxlab") && titled[0].contains("Services systemd · local"));
        assert!(!titled[0].contains("linux-demo"));
        ui.config.role = "footer".into();
        let frame = ui.build_frame(1, 80);
        assert!(frame.visible_rows()[0].contains("F6"));
        assert!(frame.click(0, 0).is_none());
    }

    #[test]
    fn course_is_the_default_view_and_first_button() {
        let mut ui = Ui::default();
        assert_eq!(ui.selected, View::Course);
        let frame = ui.build_frame(30, 70);
        let rows = frame.visible_rows();
        let tabs = rows.iter().find(|r| r.contains("1 Course")).unwrap();
        assert!(tabs.find("1 Course").unwrap() < tabs.find("2 Challenge").unwrap());
        assert!(tabs.find("2 Challenge").unwrap() < tabs.find("3 Results").unwrap());
    }

    fn french_reader() -> Ui {
        Ui { allowed: true, config: Config {
            python: "/usr/bin/python".into(), root: "/catalog".into(), lab: "lab-a".into(),
            lang: "fr".into(), global_chrome: true, ..Config::default() }, ..Ui::default() }
    }

    fn rendered(ui: &mut Ui, rows: usize, cols: usize) -> (Frame, Vec<String>) {
        let frame = ui.build_frame(rows, cols);
        let text = frame.visible_rows();
        (frame, text)
    }

    #[test]
    fn check_is_a_key_cap_action_and_never_looks_like_a_tab() {
        let mut ui = french_reader();
        let (frame, rows) = rendered(&mut ui, 30, 90);
        let at = rows.iter().position(|r| r.contains("1 Cours")).unwrap();
        let col = rows[at].chars().position(|c| c == '4').unwrap();
        let ansi = frame.ansi();
        let lines: Vec<&str> = ansi.split("\r\n").collect();
        // The colours in force where `needle` starts.
        let sgr = |line: &str, needle: &str| {
            let end = line.find(needle).unwrap();
            line[line[..end].rfind("\x1b[0m").unwrap()..end].to_owned()
        };
        // Same cap as the status bar keys, and not the colours of the active tab.
        assert_eq!(sgr(lines[at], " 4 "), sgr(lines[29], " Tab "));
        assert_ne!(sgr(lines[at], " 4 "), sgr(lines[at], " 1 Cours "));
        assert_eq!(sgr(lines[at], " g "), sgr(lines[at], " 4 "));
        assert_eq!(frame.click(at as isize, col), Some(Control::Check));
        assert!(rows[at].contains("Valider") && !rows[at].contains("▶ 4"));
    }

    #[test]
    fn the_action_row_fits_one_line_at_75_columns_and_degrades_by_steps() {
        let mut ui = french_reader();
        for cols in [120, 75, 60, 46, 30, 24] {
            let (frame, rows) = rendered(&mut ui, 30, cols);
            // From 46 columns up, row 0 holds the views and every action; the box starts on row 1.
            let lines = if cols >= 46 { 1 } else if cols >= 30 { 2 } else { 3 };
            assert!(rows[lines].starts_with('╭'), "{cols}: {:?}", &rows[..3]);
            for control in [Control::Course, Control::Challenge, Control::Results, Control::Check,
                            Control::Guide, Control::Hint, Control::Help] {
                assert!((0..lines as isize).any(|r| (0..cols).any(|c| frame.click(r, c) == Some(control))),
                    "{cols}: {control:?}");
            }
        }
        let (_, rows) = rendered(&mut ui, 30, 75);
        assert!(rows[0].contains("3 Résultats") && rows[0].contains("Valider") && rows[0].contains("Indice"));
        let (_, rows) = rendered(&mut ui, 30, 30);
        assert!(rows[0].contains("2 Défi") && !rows[0].contains("Valider"));
        // Without the surrounding chrome the paste action joins the row, still on one line.
        ui.config.global_chrome = false;
        let (frame, rows) = rendered(&mut ui, 30, 75);
        assert!(rows[2].starts_with('╭'), "{:?}", &rows[..3]);
        assert!((0..75).any(|c| frame.click(1, c) == Some(Control::Help)));
    }

    #[test]
    fn leaving_uses_the_same_words_everywhere() {
        let mut ui = Ui::default();
        ui.config.lang = "fr".into();
        // No dashboard in the session: Alt+q quits, and says so.
        let (_, rows) = rendered(&mut ui, 30, 100);
        assert!(rows.last().unwrap().contains(" Alt+q  Quitter"));
        // With a dashboard: Alt+q goes back to it, F10 quits.
        ui.config.tabs = true;
        let (_, rows) = rendered(&mut ui, 30, 100);
        let bar = rows.last().unwrap();
        assert!(bar.contains(" Alt+q  Espace de formation") && bar.contains(" F10  Quitter"));
        ui.config.role = "footer".into();
        let (_, rows) = rendered(&mut ui, 1, 120);
        assert!(rows[0].contains(" Alt+q  Espace de formation") && rows[0].contains(" F10  Quitter"));
        ui.config.role.clear();
        ui.help_open = true;
        let (_, rows) = rendered(&mut ui, 60, 100);
        assert!(rows.iter().any(|r| r.contains("Alt+q  revenir à l'espace de formation")));
        assert!(rows.iter().any(|r| r.contains("F10  quitter")));
    }

    #[test]
    fn a_failed_page_names_a_gesture_and_r_runs_the_command_again() {
        let mut ui = Ui { allowed: true, config: Config {
            python: "/usr/bin/python".into(), root: "/catalog".into(), lab: "lab-a".into(),
            lang: "fr".into(), ..Config::default() }, ..Ui::default() };
        let id = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(2), b"", &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(ui.pages[&View::Course].failed);
        assert_eq!(ui.retry_action(), Some(Action::Course));
        let (_, rows) = rendered(&mut ui, 30, 80);
        let text = rows.join("\n");
        assert!(text.contains("(code 2)") && text.contains("R : réessayer"));
        assert!(text.contains("dsoxlab course lab-a"));
        assert!(rows.last().unwrap().contains(" R  Réessayer"));
        // A page that loaded offers no retry, and R does nothing.
        let id = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(0), br#"{"schema":1,"markdown":"ok"}"#, &BTreeMap::from([("request_id".into(), id.to_string())]));
        assert!(!ui.pages[&View::Course].failed);
        assert_eq!(ui.retry_action(), None);
        let (_, rows) = rendered(&mut ui, 30, 80);
        assert!(!rows.last().unwrap().contains("Réessayer"));
        ui.activate(Control::Retry);
        assert!(ui.pending.is_empty());
    }

    #[test]
    fn the_reader_header_is_the_dashboard_chip_with_the_lab_title() {
        let mut ui = Ui::default();
        ui.config.lab = "linux-demo".into();
        ui.config.title = "Services systemd".into();
        ui.config.target = "ubuntu".into();
        let (_, rows) = rendered(&mut ui, 30, 80);
        assert!(rows[0].starts_with(" ⬢ dsoxlab "));
        assert!(rows[0].contains("Services systemd · ubuntu"));
        // The paste bar is an action like the others, not a full-width blue band.
        ui.config.role = "pastebar".into();
        let (frame, rows) = rendered(&mut ui, 1, 80);
        assert!(rows[0].starts_with(" v  "));
        assert_eq!(frame.click(0, 20), Some(Control::Paste));
    }

    #[test]
    fn words_are_not_cut_and_indent_is_kept() {
        let lines = wrap("un exemple de phrase assez longue\n    commande indentée qui dépasse", 16);
        assert!(lines.iter().all(|l| l.chars().count() <= 16));
        assert_eq!(lines[0], "un exemple de");
        let at = lines.iter().position(|l| l.contains("commande")).unwrap();
        assert!(lines[at..].iter().all(|l| l.starts_with("    ")));
    }

    #[test]
    fn text_is_laid_out_inside_the_box() {
        let mut ui = Ui::default();
        ui.pages.insert(View::Course, Page { text: "ligne 1\nligne 2".into(), loaded: true, ..Page::default() });
        let rows = ui.build_frame(24, 40).visible_rows();
        assert!(rows.iter().any(|r| r.starts_with("╭")));
        assert!(rows.iter().any(|r| r.starts_with("│ ligne 1")));
        assert!(rows.last().unwrap().contains("Alt+q"));
    }

    #[test]
    fn long_document_gets_a_scrollbar_and_percent() {
        let mut ui = Ui::default();
        let text = (1..=200).map(|i| format!("ligne {i}")).collect::<Vec<_>>().join("\n");
        ui.pages.insert(View::Course, Page { text, loaded: true, ..Page::default() });
        let frame = ui.build_frame(30, 60);
        assert!(frame.visible_rows().iter().any(|r| r.contains("0%")));
        assert!(frame.bar_fraction(10, 59).is_some());
    }
}

#[cfg(test)]
mod copy_tests {
    use super::*;

    const COURSE: &str = "# T\n\nTexte.\n\n```bash\n$ docker run hello\n\tindent\nls -l\n```\n\nFin.\n";

    fn reading(sections: &str) -> Ui {
        let json = format!(r#"{{"schema":1,"kind":"course","markdown":{},"sections":[],"section":{sections}}}"#,
            serde_json::to_string(COURSE).unwrap());
        let mut ui = Ui { allowed: true, config: Config {
            python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default()
        }, ..Ui::default() };
        let id = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(0), json.as_bytes(), &BTreeMap::from([("request_id".into(), id.to_string())]));
        ui.frame = ui.build_frame(30, 80);
        ui
    }

    fn row_of(ui: &Ui, line: usize) -> isize { (ui.body_top + line) as isize }

    fn code_lines(ui: &Ui) -> Vec<usize> {
        ui.refs.iter().filter(|(_, r)| r.line.is_some()).map(|(i, _)| *i).collect()
    }

    #[test]
    fn non_shell_code_keeps_its_literal_dollar_prefix() {
        let lines = vec!["$ value".to_owned()];
        assert_eq!(code_text(&lines, 0, 0, "bash"), "value");
        assert_eq!(code_text(&lines, 0, 0, "text"), "$ value");
        assert_eq!(code_text(&lines, 0, 0, ""), "$ value");
    }

    #[test]
    fn terminal_chooser_works_without_a_mouse() {
        let mut ui = Ui::default();
        ui.terminals = vec![(3, "host1".into()), (9, "host2".into())];
        ui.terminal = Some(3);
        ui.activate(Control::Targets);
        assert!(ui.target_key(Key::Down));
        assert!(ui.target_key(Key::Enter));
        assert_eq!(ui.terminal, Some(9));
        assert!(!ui.targets_open);
    }

    #[test]
    fn json_document_is_read_and_a_wrong_schema_is_refused() {
        assert_eq!(parse_doc(br#"{"schema":1,"markdown":"x"}"#).unwrap().markdown, "x");
        assert!(parse_doc(br#"{"schema":2,"markdown":"x"}"#).is_none());
        assert!(parse_doc(b"# not json").is_none());
    }

    #[test]
    fn a_click_copies_one_line_without_its_prompt() {
        let mut ui = reading("null");
        let first = code_lines(&ui)[0];
        assert!(ui.click_code(row_of(&ui, first), 3));
        assert_eq!(ui.copied, "docker run hello");
        assert!(ui.copy_note.starts_with("Copied: 1 line"));
    }

    #[test]
    fn a_drag_copies_several_lines_in_order_whatever_the_direction() {
        let mut ui = reading("null");
        let lines = code_lines(&ui);
        assert_eq!(lines.len(), 3);
        // Drag upwards: from the last line to the first.
        assert!(ui.click_code(row_of(&ui, lines[2]), 3));
        ui.drag_to(row_of(&ui, lines[0]));
        ui.end_drag();
        assert_eq!(ui.copied, "docker run hello\n\tindent\nls -l");
        assert_eq!(ui.sel, Some((0, 0, 2)));
    }

    #[test]
    fn clicking_the_frame_of_a_block_copies_it_all() {
        let mut ui = reading("null");
        let top = *ui.refs.iter().find(|(_, r)| r.line.is_none()).unwrap().0;
        assert!(ui.click_code(row_of(&ui, top), 3));
        assert_eq!(ui.copied, "docker run hello\n\tindent\nls -l");
    }

    #[test]
    fn a_click_on_prose_copies_nothing() {
        let mut ui = reading("null");
        assert!(!ui.click_code(row_of(&ui, 0), 3));
        assert!(ui.copied.is_empty());
    }

    #[test]
    fn a_drag_never_leaves_its_block() {
        let mut ui = reading("null");
        let lines = code_lines(&ui);
        ui.click_code(row_of(&ui, lines[0]), 3);
        ui.drag_to(row_of(&ui, 0));
        assert_eq!(ui.sel, Some((0, 0, 0)));
    }

    #[test]
    fn section_buttons_follow_the_position() {
        let ui = reading(r#"{"id":"a","title":"Racines","position":2,"total":3}"#);
        assert!(ui.can_go(-1) && ui.can_go(1));
        let last = reading(r#"{"id":"a","title":"Fin","position":3,"total":3}"#);
        assert!(last.can_go(-1) && !last.can_go(1));
        let mut ui = ui;
        let id = ui.reserve(Action::Next).unwrap();
        assert!(ui.config.argv(Action::Next).contains(&"--next".to_owned()));
        assert!(ui.config.argv(Action::Prev).contains(&"--prev".to_owned()));
        assert_eq!(ui.pending[&id], Action::Next);
    }

    #[test]
    fn a_click_on_inline_code_copies_that_span_only() {
        let json = r#"{"schema":1,"kind":"course","markdown":"Lancez `kubectl get nodes` puis `ls -l` ici.","section":null}"#;
        let mut ui = Ui { allowed: true, config: Config {
            python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default()
        }, ..Ui::default() };
        let id = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(0), json.as_bytes(), &BTreeMap::from([("request_id".into(), id.to_string())]));
        ui.frame = ui.build_frame(30, 80);
        let spans = ui.inlines.get(&0).unwrap().clone();
        assert_eq!(spans.len(), 2);
        let row = ui.body_top as isize;
        // Plain text between the two spans copies nothing.
        assert!(!ui.click_code(row, 3));
        assert!(ui.click_code(row, spans[1].0));
        assert_eq!(ui.copied, "ls -l");
        assert!(ui.click_code(row, spans[0].0 + 2));
        assert_eq!(ui.copied, "kubectl get nodes");
        // Highlight lands on the clicked span after a rebuild.
        ui.frame = ui.build_frame(30, 80);
        assert_eq!(ui.inline_sel, Some((0, spans[0].0)));
    }

    #[test]
    fn each_code_block_shows_copy_and_paste_buttons() {
        let mut ui = reading("null");
        let top = *ui.refs.iter().find(|(_, r)| r.line.is_none()).unwrap().0;
        let chips = ui.chips.get(&top).expect("buttons on the top border").clone();
        assert_eq!(chips.len(), 2);
        assert!(chips[0].2.contains("copy") && chips[1].2.contains("paste"));
        // Copy button: copies, never pastes.
        ui.terminal = Some(7);
        assert!(ui.click_code(row_of(&ui, top), chips[0].0 + 1));
        assert_eq!(ui.copied, "docker run hello\n\tindent\nls -l");
        assert!(ui.pasted.is_empty());
        // A multiline block containing a tab must go via the clipboard.
        assert!(ui.click_code(row_of(&ui, top), chips[1].0 + 1));
        assert!(ui.pasted.is_empty());
        assert!(ui.copy_note.starts_with("Copy requested"));
    }

    #[test]
    fn french_copy_never_pastes_when_the_copy_chip_is_clicked() {
        let mut ui = reading("null");
        ui.config.lang = "fr".into();
        ui.frame = ui.build_frame(30, 80);
        let top = *ui.refs.iter().find(|(_, r)| r.line.is_none()).unwrap().0;
        let chips = ui.chips.get(&top).unwrap().clone();
        ui.terminal = Some(7);
        assert!(chips[0].2.contains("copier"));
        assert!(chips[1].2.contains("coller"));
        assert!(ui.click_code(row_of(&ui, top), chips[0].0 + 1));
        assert!(ui.pasted.is_empty());
    }

    #[test]
    fn paste_without_a_terminal_does_nothing_and_a_single_line_is_sent_bare() {
        let mut ui = reading("null");
        ui.copied = "ls".into();
        ui.paste();
        assert!(ui.pasted.is_empty());
        assert_eq!(paste_payload("ls -l", false).as_deref(), Some("ls -l"));
        assert_eq!(paste_payload("a\nb", false), None);
        assert_eq!(paste_payload("a\nb", true).as_deref(), Some("\x1b[200~a\nb\x1b[201~"));
        assert_eq!(paste_payload("a\rb", true), None);
        assert_eq!(paste_payload("a\tb", true), None);
        assert_eq!(paste_payload("\x1b[201~", true), None);
    }

    #[test]
    fn the_terminal_is_the_focused_selectable_one_of_the_tab() {
        // (id, plugin, focused, selectable, suppressed)
        assert_eq!(choose_terminal(&[(1, true, true, true, false), (4, false, false, true, false)], None), Some(4));
        assert_eq!(choose_terminal(&[(1, true, false, true, false), (4, false, false, true, false), (5, false, true, true, false)], None), Some(5));
        assert_eq!(choose_terminal(&[(4, false, true, true, true), (6, false, false, true, false)], None), Some(6));
        assert_eq!(choose_terminal(&[(1, true, true, true, false)], None), None);
        let panes = [(4, false, false, true, false), (5, false, false, true, false)];
        assert_eq!(choose_terminal(&panes, Some(5)), Some(5));
        assert_eq!(choose_terminal(&panes, None), None);
        assert_eq!(choose_terminal(&panes, Some(9)), None);
    }

    const LONG: &str = "# Titre\n\nIntro sur Kubernetes.\n\n## Les nœuds\n\nUn nœud est une machine. kubernetes encore.\n\n### Détail\n\nFin.\n";

    fn reading_text(markdown: &str) -> Ui {
        let json = format!(r#"{{"schema":1,"kind":"course","markdown":{},"section":null}}"#,
            serde_json::to_string(markdown).unwrap());
        let mut ui = Ui { allowed: true, config: Config {
            python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default()
        }, ..Ui::default() };
        let id = ui.reserve(Action::Course).unwrap();
        ui.finish(Some(0), json.as_bytes(), &BTreeMap::from([("request_id".into(), id.to_string())]));
        ui.frame = ui.build_frame(30, 80);
        ui
    }

    #[test]
    fn search_counts_matches_ignoring_case_and_jumps() {
        let mut ui = reading_text(LONG);
        ui.activate(Control::Search);
        for c in "kubernetes".chars() { assert!(ui.search_key(Key::Char(c))); }
        ui.frame = ui.build_frame(30, 80);
        assert_eq!(ui.match_lines.len(), 2);
        assert!(ui.search_key(Key::Enter));
        assert_eq!(ui.match_idx, 1);
        assert!(ui.search_key(Key::Enter));
        assert_eq!(ui.match_idx, 0);
        assert!(ui.search_key(Key::Esc));
        assert!(ui.query.is_none() && ui.match_lines.is_empty());
    }

    #[test]
    fn highlight_splits_spans_without_losing_text() {
        let line: DocLine = vec![("un nœud ".into(), Style::Normal), ("Kubernetes".into(), Style::Strong)];
        let text: String = line.iter().map(|(t, _)| t.as_str()).collect();
        let r = find_all(&text, "nœud");
        assert_eq!(r.len(), 1);
        let out = highlight(&line, &r);
        assert_eq!(out.iter().map(|(t, _)| t.as_str()).collect::<String>(), text);
        assert!(out.iter().any(|(t, s)| t == "nœud" && *s == Style::Match));
        assert!(find_all("abc", "").is_empty());
    }

    #[test]
    fn results_filter_keeps_only_what_to_redo_or_not_evaluated() {
        let view = result_view(br#"{"check":{"status":"failed","passed":1,"total":4,"score":25,"max_score":100,"output_withheld":false,"criteria":[
            {"id":"ok","state":"satisfied"},{"id":"ko","state":"unsatisfied","observation":"x"},
            {"id":"ne","state":"not_evaluated"},{"id":"sk","state":"skipped"}]}}"#, false).unwrap();
        let text = |f| dashboard_text(&result_lines_filtered(&view, 60, false, f));
        let all = text(0);
        assert!(all.contains("Ok") && all.contains("Ko") && all.contains("Sk"));
        let redo = text(1);
        assert!(!redo.contains("✓ Ok") && redo.contains("Ko") && redo.contains("Ne") && !redo.contains("Sk"));
        let ne = text(2);
        assert!(ne.contains("Ne") && !ne.contains("Ko"));
    }

    fn dashboard_text(lines: &[DocLine]) -> String {
        lines.iter().map(|l| l.iter().map(|(t, _)| t.as_str()).collect::<String>()).collect::<Vec<_>>().join("\n")
    }

    #[test]
    fn the_score_line_counts_met_criteria_from_engine_states() {
        let view = result_view(dashboard_tests::REPORT, false).unwrap();
        assert_eq!(criteria_summary(&view, false).unwrap(), "2/5 criteria met");
        assert_eq!(criteria_summary(&view, true).unwrap(), "2/5 critères satisfaits");
        let empty = result_view(br#"{"check":{"status":"passed","passed":1,"total":1,"score":100,"max_score":100,"output_withheld":false,"criteria":[]}}"#, false).unwrap();
        assert!(criteria_summary(&empty, false).is_none());
    }

    #[test]
    fn a_page_is_the_screen_minus_two_lines_and_the_wheel_moves_three() {
        let mut ui = reading("null");
        assert!(ui.body_rows > 4);
        ui.page().max_scroll = 1000;
        ui.page().scroll = 0;
        let step = ui.body_rows - 2;
        assert_eq!(ui.page_step(), step);
        ui.down(ui.page_step());
        assert_eq!(ui.page().scroll, step);
        ui.wheel(1, true);
        assert_eq!(ui.page().scroll, step + 3);
        ui.wheel(2, false);
        assert_eq!(ui.page().scroll, step - 3);
        ui.wheel(100, false);
        assert_eq!(ui.page().scroll, 0, "never below the top");
        ui.page().scroll = 999;
        ui.wheel(100, true);
        assert_eq!(ui.page().scroll, 1000, "never past the end");
    }

    #[test]
    fn a_page_is_never_zero_even_on_a_tiny_pane() {
        let mut ui = reading("null");
        ui.body_rows = 1;
        assert_eq!(ui.page_step(), 1);
        ui.body_rows = 0;
        assert_eq!(ui.page_step(), 1);
    }

    // ── hints: ask before charging ────────────────────────────────────────────

    fn available() -> Vec<u8> {
        br#"{"schema":1,"kind":"hint","lab":"l","state":"available","position":2,"total":3,"cost":10,"spent":5}"#.to_vec()
    }

    fn details() -> HintDetails { HintDetails { position: 2, total: 3, cost: 10, spent: 5 } }

    #[test]
    fn the_cost_is_announced_before_anything_is_charged() {
        let popup = receive_hint(Action::Hint, Some(0), &available(), true);
        assert_eq!(popup, HintPopup::Asking(details()));
    }

    #[test]
    fn a_revealed_hint_needs_the_reveal_question_not_the_info_one() {
        let revealed = br#"{"schema":1,"kind":"hint","lab":"l","state":"revealed","position":2,"total":3,"cost":10,"spent":15,"text":"Check the port."}"#;
        // The info call must never turn into a shown hint.
        assert!(matches!(receive_hint(Action::Hint, Some(0), revealed, false), HintPopup::Message(_)));
        match receive_hint(Action::HintReveal, Some(0), revealed, false) {
            HintPopup::Revealed(d, text) => { assert_eq!(d.spent, 15); assert_eq!(text, "Check the port."); }
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn terminal_sequences_in_a_hint_text_are_dropped() {
        let doc = format!(r#"{{"schema":1,"state":"revealed","position":1,"total":1,"cost":5,"spent":5,"text":"ok\u001b]8;;http://evil\u0007x"}}"#);
        match receive_hint(Action::HintReveal, Some(0), doc.as_bytes(), true) {
            HintPopup::Revealed(_, text) => assert_eq!(text, "okx"),
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn a_failed_or_foreign_answer_shows_no_hint() {
        for (code, body) in [
            (Some(1), available()),
            (None, available()),
            (Some(0), b"not json".to_vec()),
            (Some(0), br#"{"schema":2,"state":"available"}"#.to_vec()),
            (Some(0), br#"{"schema":1,"state":"revealed","text":"   "}"#.to_vec()),
        ] {
            assert!(matches!(receive_hint(Action::HintReveal, code, &body, true), HintPopup::Message(_)), "{code:?}");
        }
    }

    #[test]
    fn nothing_to_ask_is_said_in_plain_words() {
        for (state, expect) in [("all_used", "utilisés"), ("none", "pas d'indice"), ("not_exercise", "ne note personne")] {
            let body = format!(r#"{{"schema":1,"state":"{state}","total":3}}"#);
            match receive_hint(Action::Hint, Some(0), body.as_bytes(), true) {
                HintPopup::Message(m) => assert!(m.contains(expect), "{m}"),
                other => panic!("{other:?}"),
            }
        }
    }

    #[test]
    fn only_o_or_y_charges_a_hint() {
        for key in [Key::Char('o'), Key::Char('O'), Key::Char('y'), Key::Char('Y')] {
            let mut ui = reading("null");
            ui.hint = Some(HintPopup::Asking(details()));
            assert_eq!(ui.hint_step(key), HintStep::Reveal);
        }
        // Enter, Esc and every other key leave the window without charging.
        for key in [Key::Enter, Key::Esc, Key::Char('n'), Key::Char('N')] {
            let mut ui = reading("null");
            ui.hint = Some(HintPopup::Asking(details()));
            assert_eq!(ui.hint_step(key), HintStep::Redraw);
            assert!(ui.hint.is_none());
        }
        for key in [Key::Char(' '), Key::Up, Key::Char('x'), Key::Other] {
            let mut ui = reading("null");
            ui.hint = Some(HintPopup::Asking(details()));
            assert_eq!(ui.hint_step(key), HintStep::Ignore);
            assert!(matches!(ui.hint, Some(HintPopup::Asking(_))), "a stray key keeps the question open");
        }
    }

    #[test]
    fn a_shown_hint_and_a_message_close_but_never_charge() {
        for popup in [HintPopup::Revealed(details(), "t".into()), HintPopup::Message("m".into())] {
            for key in [Key::Esc, Key::Enter, Key::Char('q')] {
                let mut ui = reading("null");
                ui.hint = Some(popup.clone());
                assert_eq!(ui.hint_step(key), HintStep::Redraw);
                assert!(ui.hint.is_none());
            }
            let mut ui = reading("null");
            ui.hint = Some(popup.clone());
            assert_eq!(ui.hint_step(Key::Char('o')), HintStep::Ignore, "o charges nothing outside the question");
        }
    }

    #[test]
    fn nothing_closes_the_window_while_the_engine_works() {
        let mut ui = reading("null");
        ui.hint = Some(HintPopup::Working);
        for key in [Key::Esc, Key::Enter, Key::Char('o'), Key::Char('n')] {
            assert_eq!(ui.hint_step(key), HintStep::Ignore);
        }
        assert_eq!(ui.hint, Some(HintPopup::Working));
    }

    #[test]
    fn the_window_says_the_cost_and_offers_yes_and_no() {
        let mut ui = reading("null");
        ui.hint = Some(HintPopup::Asking(details()));
        let frame = ui.build_frame(30, 80);
        let rows = frame.visible_rows().join("\n");
        assert!(rows.contains("Hint 2/3"), "{rows}");
        assert!(rows.contains("costs 10 pts"), "{rows}");
        assert!(rows.contains("Already spent on hints: 5 pts"), "{rows}");
        assert!(rows.contains("Do you really want to see it?"), "{rows}");
        let controls: Vec<Control> = (0..30).flat_map(|r| (0..80).filter_map(move |c| Some((r, c))))
            .filter_map(|(r, c)| frame.click(r, c)).collect();
        assert!(controls.contains(&Control::HintYes) && controls.contains(&Control::HintNo));
    }

    #[test]
    fn the_hint_button_is_off_while_a_window_is_open() {
        let mut ui = reading("null");
        assert!(ui.hint_enabled());
        ui.hint = Some(HintPopup::Working);
        assert!(!ui.hint_enabled());
        ui.hint = None;
        ui.allowed = false;
        assert!(!ui.hint_enabled(), "no hint without permission to run commands");
    }

    #[test]
    fn the_engine_is_asked_in_two_distinct_steps() {
        let config = Config { python: "/p".into(), root: "/r".into(), lab: "l".into(), ..Config::default() };
        let ask = config.argv(Action::Hint);
        let reveal = config.argv(Action::HintReveal);
        assert!(ask.contains(&"--info".to_owned()) && ask.contains(&"--json".to_owned()));
        assert!(reveal.contains(&"--json".to_owned()) && !reveal.contains(&"--info".to_owned()));
        assert_eq!(ask[3], "hint");
        assert_eq!(reveal[3], "hint");
    }

    #[test]
    fn long_hint_lines_wrap_inside_the_window() {
        let mut ui = reading("null");
        ui.hint = Some(HintPopup::Asking(details()));
        let rows = ui.build_frame(30, 50).visible_rows();
        let joined = rows.join("\n");
        assert!(joined.contains("atteindre") || joined.contains("reach"), "{joined}");
        assert!(rows.iter().all(|r| r.chars().count() <= 50));
    }
}
