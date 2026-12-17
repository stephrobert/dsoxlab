use crate::markdown::DocLine;
use crate::ui::Style;
use crate::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum State {
    Satisfied,
    Unsatisfied,
    NotEvaluated,
    Skipped,
}

impl State {
    // Engine states are satisfied, unsatisfied, not_evaluated and skipped.
    // The first two historical names are still read.
    pub(crate) fn parse(raw: &str) -> Self {
        match raw {
            "satisfied" | "passed" => Self::Satisfied,
            "unsatisfied" | "failed" => Self::Unsatisfied,
            "skipped" => Self::Skipped,
            _ => Self::NotEvaluated,
        }
    }
}

#[derive(Clone, Debug)]
pub(crate) struct CriterionView {
    pub(crate) label: String,
    pub(crate) state: State,
    pub(crate) observation: Option<String>,
    pub(crate) cleanup_failed: bool,
}

#[derive(Deserialize)]
pub(crate) struct HistoryDoc {
    pub(crate) schema: u64,
    pub(crate) state: String,
    #[serde(default)]
    pub(crate) policy: String,
    #[serde(default)]
    pub(crate) attempts: Vec<AttemptDoc>,
    pub(crate) best: Option<ScoreDoc>,
    pub(crate) last: Option<LastDoc>,
}

#[derive(Deserialize)]
pub(crate) struct AttemptDoc {
    #[serde(default)]
    pub(crate) at: String,
    pub(crate) score: u64,
    pub(crate) max: u64,
    pub(crate) passed: u64,
    pub(crate) total: u64,
}

#[derive(Deserialize)]
pub(crate) struct ScoreDoc {
    pub(crate) score: u64,
    pub(crate) max: u64,
}

#[derive(Deserialize)]
pub(crate) struct LastDoc {
    pub(crate) status: Option<String>,
    pub(crate) score: Option<u64>,
    pub(crate) max: Option<u64>,
    pub(crate) passed: Option<u64>,
    pub(crate) total: Option<u64>,
    pub(crate) verdict: Option<bool>,
    pub(crate) criteria: Option<Vec<HistoryCriterion>>,
}

#[derive(Deserialize)]
pub(crate) struct HistoryCriterion {
    pub(crate) label: String,
    pub(crate) state: String,
    pub(crate) mention: Option<String>,
    pub(crate) observation: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum HistoryState {
    None,
    Withheld,
    Measured,
}

#[derive(Clone, Debug)]
pub(crate) struct History {
    pub(crate) state: HistoryState,
    // Newest first: (date, score, max, passed, total).
    pub(crate) attempts: Vec<(String, u64, u64, u64, u64)>,
    pub(crate) best: Option<(u64, u64)>,
    pub(crate) last: Option<ResultView>,
    pub(crate) verdict: Option<bool>,
    pub(crate) exam: bool,
}

/// Read the engine's filtered view. Anything unexpected is refused as a whole.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct HintDetails {
    pub(crate) position: u64,
    pub(crate) total: u64,
    pub(crate) cost: u64,
    pub(crate) spent: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum HintPopup {
    /// The cost is announced; nothing is charged until the learner says yes.
    Asking(HintDetails),
    /// The learner said yes: the engine is charging and reading the hint.
    Working,
    Revealed(HintDetails, String),
    Message(String),
}

#[derive(Deserialize)]
pub(crate) struct HintDoc {
    pub(crate) schema: u64,
    pub(crate) state: String,
    #[serde(default)]
    pub(crate) position: u64,
    #[serde(default)]
    pub(crate) total: u64,
    #[serde(default)]
    pub(crate) cost: u64,
    #[serde(default)]
    pub(crate) spent: u64,
    pub(crate) text: Option<String>,
}

/// What the learner sees once the engine has answered. A failed command, a
/// document of another version or an answer that does not match the question
/// all say so: nothing is shown as a hint that the engine did not charge.
pub(crate) fn receive_hint(action: Action, code: Option<i32>, stdout: &[u8], fr: bool) -> HintPopup {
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

pub(crate) fn parse_history(bytes: &[u8], fr: bool) -> Option<History> {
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

pub(crate) fn spark(values: &[u64]) -> String {
    const BARS: [char; 8] = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█'];
    values.iter().map(|v| BARS[((*v).min(100) as usize * 7 + 50) / 100]).collect()
}

pub(crate) fn history_lines(history: &History, width: usize, fr: bool) -> Vec<DocLine> {
    let tr = ui::translator(fr);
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
pub(crate) struct ResultView {
    pub(crate) verdict: String,
    pub(crate) passed_status: bool,
    pub(crate) passed: u64,
    pub(crate) total: u64,
    pub(crate) score: u64,
    pub(crate) max_score: u64,
    pub(crate) criteria: Vec<CriterionView>,
}

#[derive(Default)]
pub(crate) struct Config {
    // Passive chrome panes use the same binary but never request permissions.
    pub(crate) role: String,
    pub(crate) global_chrome: bool,
    pub(crate) tabs: bool,
    pub(crate) multiline_paste: bool,
    // Paste bar only: argv and folder of the lab's terminal, reopened by the split button.
    pub(crate) split_cmd: Vec<String>,
    pub(crate) split_cwd: String,
    // Header only: this plugin's own location, reopened floating with the `help` role.
    pub(crate) self_url: String,
    // The running dsoxlab version, shown left of the help button.
    pub(crate) version: String,
    // The theme as received, passed on unchanged to the help pane.
    pub(crate) theme_name: String,
    pub(crate) python: String,
    pub(crate) root: String,
    pub(crate) lab: String,
    // Human title of the lab, for display only: commands keep using `lab`.
    pub(crate) title: String,
    pub(crate) target: String,
    pub(crate) lang: String,
    pub(crate) draft: bool,
    pub(crate) theme: Theme,
}

impl Config {
    pub(crate) fn from_map(map: &BTreeMap<String, String>) -> Self {
        let get = |key: &str| map.get(key).cloned().unwrap_or_default();
        Self {
            role: get("role"),
            global_chrome: get("global_chrome") == "true",
            tabs: get("tabs") == "true",
            multiline_paste: get("multiline_paste") == "true",
            // A malformed list offers no split rather than a broken command.
            split_cmd: serde_json::from_str::<Vec<String>>(&get("split_cmd")).unwrap_or_default(),
            split_cwd: get("split_cwd"),
            self_url: get("self_url"),
            version: ui::safe_line(&get("version")),
            theme_name: get("theme"),
            python: get("python"),
            root: get("root"),
            lab: get("lab"),
            title: ui::safe_line(&get("lab_title")),
            target: get("target"),
            lang: get("lang"),
            draft: get("draft") == "true",
            theme: Theme::parse(&get("theme")),
        }
    }

    pub(crate) fn valid(&self) -> bool {
        PathBuf::from(&self.python).is_absolute()
            && PathBuf::from(&self.root).is_absolute()
            && !self.lab.is_empty()
            && !self.lab.starts_with('-')
            && !self.target.starts_with('-')
    }

    pub(crate) fn fr(&self) -> bool {
        self.lang == "fr"
    }

    /// What the header shows: the title of the lab, its identifier when no title was given.
    pub(crate) fn lab_name(&self) -> &str {
        if self.title.trim().is_empty() { &self.lab } else { self.title.trim() }
    }

    /// The words of the shared header: `lab · target`.
    pub(crate) fn context(&self) -> String {
        let target = if self.target.is_empty() { "local" } else { &self.target };
        format!("{} · {target}", self.lab_name())
    }

    pub(crate) fn argv(&self, action: Action) -> Vec<String> {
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
pub(crate) struct Report {
    pub(crate) check: Check,
}

#[derive(Deserialize)]
pub(crate) struct Check {
    pub(crate) status: String,
    pub(crate) passed: u64,
    pub(crate) total: u64,
    pub(crate) score: u64,
    pub(crate) max_score: u64,
    // Mandatory: never assume detailed feedback is allowed.
    pub(crate) output_withheld: bool,
    #[serde(default)]
    pub(crate) criteria: Option<Vec<Criterion>>,
}

#[derive(Deserialize)]
pub(crate) struct Criterion {
    pub(crate) id: String,
    // The author's label, in the interface language (issue #500). Older
    // engines do not send it: the id is then the only name there is.
    #[serde(default)]
    pub(crate) label: Option<String>,
    pub(crate) state: String,
    #[serde(default)]
    pub(crate) mention: Option<String>,
    #[serde(default)]
    pub(crate) observation: Option<String>,
}

pub(crate) fn clean(text: &str) -> String {
    // No terminal escape sequence (nor its payload), CR, or other control
    // from child output.
    strip_terminal(text).replace('\t', "    ")
}

pub(crate) fn humanize(id: &str) -> String {
    let spaced = ui::safe_line(id).replace(['_', '-'], " ");
    let mut chars = spaced.trim().chars();
    chars.next().map(|c| c.to_uppercase().collect::<String>() + chars.as_str()).unwrap_or_default()
}

pub(crate) fn verdict_text(status: &str, fr: bool) -> Option<&'static str> {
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
pub(crate) fn result_view(bytes: &[u8], fr: bool) -> Option<ResultView> {
    let c = serde_json::from_slice::<Report>(bytes).ok()?.check;
    if c.output_withheld || !matches!(c.status.as_str(), "passed" | "failed") { return None; }
    let criteria = c.criteria.unwrap_or_default().into_iter().map(|k| CriterionView {
        label: k.label.as_deref().map(|l| ui::safe_line(&clean(l)))
            .filter(|l| !l.trim().is_empty())
            .unwrap_or_else(|| humanize(&k.id)),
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
pub(crate) fn criteria_summary(view: &ResultView, fr: bool) -> Option<String> {
    let total = view.criteria.len();
    if total == 0 { return None; }
    let met = view.criteria.iter().filter(|k| k.state == State::Satisfied).count();
    Some(if fr { format!("{met}/{total} critères satisfaits") } else { format!("{met}/{total} criteria met") })
}

pub(crate) fn result_lines(view: &ResultView, width: usize, fr: bool) -> Vec<DocLine> {
    result_lines_filtered(view, width, fr, 0)
}

/// `filter`: 0 every criterion, 1 those to redo (not satisfied or not evaluated), 2 not evaluated only.
pub(crate) fn result_lines_filtered(view: &ResultView, width: usize, fr: bool, filter: u8) -> Vec<DocLine> {
    let tr = ui::translator(fr);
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

pub(crate) fn check_summary(bytes: &[u8], fr: bool) -> Option<String> {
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

pub(crate) fn visible_score(bytes: &[u8]) -> Option<(u64, u64)> {
    let c = serde_json::from_slice::<Report>(bytes).ok()?.check;
    if c.output_withheld || !matches!(c.status.as_str(), "passed" | "failed") || c.max_score == 0 {
        return None;
    }
    Some((c.score.min(c.max_score), c.max_score))
}

pub(crate) fn wrap(text: &str, width: usize) -> Vec<String> {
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
pub(crate) fn leave_hints(tabs: bool, fr: bool) -> Vec<(&'static str, &'static str, u8)> {
    let tr = ui::translator(fr);
    if tabs {
        vec![("Alt+q", tr("Espace de formation", "Learning workspace"), 0), ("F10", tr("Quitter", "Quit"), 0)]
    } else {
        vec![("Alt+q", tr("Quitter", "Quit"), 0)]
    }
}

/// What the page says when its command failed: what happened, then what to do.
pub(crate) fn failure_text(action: Action, code: Option<i32>, lab: &str, fr: bool) -> String {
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
pub(crate) fn guide_toast(code: Option<i32>, stdout: &[u8], fr: bool) -> String {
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
