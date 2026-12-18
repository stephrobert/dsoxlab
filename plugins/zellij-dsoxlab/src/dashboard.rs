//! Catalogue explorer. The host owns catalogue discovery, grading, tokens,
//! and all mutations. The WASM keeps a read-only projection and typed intents.
use std::{collections::BTreeMap, path::Path};
use serde::Deserialize;
use unicode_width::UnicodeWidthStr;
use crate::{Key, theme::Theme, ui::{self, Control, Frame, Style}};
#[cfg(target_arch = "wasm32")]
use zellij_tile::prelude::*;

/// The bottom key bars, one per kind of screen. The wide and the compact layout of a screen draw the
/// same bar: each used to carry its own copy, and the copies drifted (a refresh key missing here, a
/// different wording there). The third number is the priority: the highest is dropped first when the
/// bar does not fit.
mod hints {
    pub type Bar = Vec<(&'static str, &'static str, u8)>;

    pub fn main(tr: impl Fn(&'static str, &'static str) -> &'static str) -> Bar {
        vec![("↑↓", tr("Choisir", "Choose"), 1), (tr("Entrée", "Enter"), tr("Ouvrir", "Open"), 2), ("R", tr("Actualiser", "Refresh"), 3), ("q", tr("Quitter", "Quit"), 0)]
    }

    pub fn admin(tr: impl Fn(&'static str, &'static str) -> &'static str) -> Bar {
        vec![("↑↓", tr("Choisir", "Choose"), 1), ("R", tr("Actualiser", "Refresh"), 2), ("Esc", tr("Retour", "Back"), 0), ("q", tr("Quitter", "Quit"), 0)]
    }

    pub fn search(tr: impl Fn(&'static str, &'static str) -> &'static str) -> Bar {
        vec![("/", tr("Rechercher", "Search"), 1), (tr("Entrée", "Enter"), tr("Ouvrir", "Open"), 2), ("Esc", tr("Retour", "Back"), 0), ("q", tr("Quitter", "Quit"), 0)]
    }

    pub fn confirm(tr: impl Fn(&'static str, &'static str) -> &'static str) -> Bar {
        vec![(tr("Entrée", "Enter"), tr("Confirmer", "Confirm"), 1), ("Esc", tr("Annuler", "Cancel"), 0)]
    }
}

/// The inventory the host bridge returns for the Resources window (issue #443).
#[derive(Clone, Debug, Default, Deserialize)]
struct ResDoc {
    schema: u32,
    #[serde(default)]
    host: ResHost,
    #[serde(default)]
    sources: Vec<ResSource>,
    #[serde(default)]
    dsoxlab_memory_used: u64,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct ResHost {
    memory_total: Option<u64>,
    memory_available: Option<u64>,
    cpu_percent: Option<f64>,
    #[serde(default)]
    cpus: u64,
    load: Option<Vec<f64>>,
    #[serde(default)]
    disks: Vec<ResDisk>,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct ResDisk { label: String, total: u64, used: u64 }

#[derive(Clone, Debug, Default, Deserialize)]
struct ResSource {
    #[serde(rename = "type")]
    kind: String,
    status: String,
    #[serde(default)]
    detail: String,
    #[serde(default)]
    resources: Vec<ResItem>,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct ResItem {
    id: String,
    name: String,
    catalog: Option<String>,
    state: String,
    memory_allocated: Option<u64>,
    memory_used: Option<u64>,
}

/// One row of styled spans at the current margin, then a new line.
fn spans_line(frame: &mut Frame, spans: &[(String, Style)]) {
    for (text, style) in spans { frame.span(text, *style); }
    frame.newline();
}

/// `1.5 Gio`, `640 Mio`: the size as the window shows it.
fn human_size(bytes: u64, fr: bool) -> String {
    let (g, m, k) = if fr { ("Gio", "Mio", "Kio") } else { ("GiB", "MiB", "KiB") };
    let b = bytes as f64;
    if b >= 1024.0 * 1024.0 * 1024.0 { format!("{:.1} {g}", b / (1024.0 * 1024.0 * 1024.0)) }
    else if b >= 1024.0 * 1024.0 { format!("{:.0} {m}", b / (1024.0 * 1024.0)) }
    else { format!("{} {k}", bytes / 1024) }
}

/// Green below 60 %, orange below 85 %, red above: the colour of a gauge.
fn gauge_style(pct: f64) -> Style {
    if pct >= 85.0 { Style::Bad } else if pct >= 60.0 { Style::Warn } else { Style::Good }
}

/// A bar of `width` cells: `filled` then `share` (a second colour inside it) then empty.
fn bar_spans(width: usize, pct: f64, share_pct: f64, style: Style) -> Vec<(String, Style)> {
    let cells = |p: f64| ((p.clamp(0.0, 100.0) / 100.0) * width as f64).round() as usize;
    let filled = cells(pct).min(width);
    let share = cells(share_pct).min(filled);
    vec![
        ("█".repeat(filled - share), style),
        ("█".repeat(share), Style::Link),
        ("░".repeat(width - filled), Style::Muted),
    ]
}

#[derive(Clone, Debug, Deserialize)]
struct Catalog {
    id: String,
    title: String,
    installed: bool,
    managed: bool,
    active: bool,
    description: String,
    repository: String,
    #[serde(default)]
    progress: Option<Progress>,
    #[serde(default)]
    git: Option<GitStatus>,
    // The active lab of this catalogue, which blocks its update and removal.
    #[serde(default)]
    active_lab: Option<String>,
    // The provider in use, and the candidates when the catalogue declares several (#480).
    #[serde(default)]
    provider: String,
    #[serde(default)]
    providers: Vec<String>,
}

impl Catalog {
    /// No lab of this catalogue holds an environment: it may be updated or removed.
    fn idle(&self) -> bool { self.active_lab.is_none() }
    /// The catalogue declares several providers, and none is chosen yet (#480).
    fn provider_to_choose(&self) -> bool { self.providers.len() > 1 && self.provider.is_empty() }
}

#[derive(Clone, Debug, Deserialize)]
struct GitStatus {
    revision: Option<String>, state: String, ahead: Option<u64>, behind: Option<u64>, dirty: Option<bool>,
    #[serde(default)]
    checked_at: Option<String>,
    #[serde(default)]
    check_ok: Option<bool>,
}

/// A level wider than its column ends with `…` instead of being cut mid-word.
fn short_level(level: &str, width: usize) -> String {
    if UnicodeWidthStr::width(level) <= width { return level.to_string(); }
    let mut kept: String = ui::clip(level, width.saturating_sub(1));
    kept.push('…');
    kept
}

/// `2026-12-09T20:30:23+00:00` reads `2026-12-09 20:30`: no `T`, no seconds, no offset.
fn short_date(raw: &str) -> String {
    let spaced = raw.replace('T', " ");
    spaced.chars().take(16).collect()
}

/// The account state as a coloured badge, without the portal address.
/// `None` when the catalogue declares no portal: there is no account to show.
fn account_badge(fr: bool, state: &str) -> Option<(&'static str, Style)> {
    match (state, fr) {
        ("local_session", true) => Some(("● Connecté", Style::BadgeOk)),
        ("local_session", false) => Some(("● Connected", Style::BadgeOk)),
        ("expired", true) => Some(("● Session à renouveler", Style::BadgeWarn)),
        ("expired", false) => Some(("● Session needs refresh", Style::BadgeWarn)),
        ("disconnected", true) => Some(("○ Non connecté", Style::BadgeBad)),
        ("disconnected", false) => Some(("○ Not connected", Style::BadgeBad)),
        _ => None,
    }
}

impl GitStatus {
    fn check_label(&self, fr: bool) -> String {
        match (&self.checked_at, self.check_ok) {
            (Some(at), Some(ok)) => format!("{} · {}", if ok {
                if fr { "Vérifié" } else { "Checked" }
            } else {
                if fr { "Échec vérification" } else { "Check failed" }
            }, short_date(at)),
            _ => if fr { "Date de vérification inconnue" } else { "Check date unknown" }.into(),
        }
    }

    fn label(&self, fr: bool) -> String {
        let state = match self.state.as_str() {
            "behind" => format!("↓{}", self.behind.unwrap_or(0)),
            "ahead" => format!("↑{}", self.ahead.unwrap_or(0)),
            "diverged" => format!("↑{} ↓{}", self.ahead.unwrap_or(0), self.behind.unwrap_or(0)),
            "current" => if fr { "aligné" } else { "aligned" }.into(),
            _ => "?".into(),
        };
        format!("{}{} {}", state, if self.dirty == Some(true) { " *" } else { "" }, self.revision.as_deref().unwrap_or("—"))
    }
}

#[derive(Clone, Debug, Default, Deserialize)]
struct Progress { total: u64, attempted: u64, passed: u64, failed: u64, unknown: u64 }

#[derive(Clone, Debug, Deserialize)]
struct Target { id: String, label: String, hosts: Vec<String> }

#[derive(Clone, Debug, Deserialize)]
struct Score { score: u64, max: u64 }

#[derive(Clone, Debug, Deserialize)]
struct Lab {
    id: String,
    title: String,
    section: String,
    level: String,
    kind: String,
    bloc: Option<u64>,
    skills: Vec<String>,
    difficulty: String,
    duration: String,
    state: String,
    best: Option<Score>,
    #[serde(default)]
    guide_allowed: bool,
    #[serde(default)]
    guide_url: String,
    #[serde(default)]
    runtime: String,
    #[serde(default)]
    targets: Vec<Target>,
}

#[derive(Clone, Debug, Deserialize)]
struct SearchItem {
    catalog: String,
    id: String,
    title: String,
    section: String,
    level: String,
    kind: String,
    skills: Vec<String>,
    difficulty: String,
    state: String,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct Account {
    state: String,
    portal: String,
    #[serde(default)]
    last_sync: String,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct Snapshot {
    schema: u32,
    catalogs: Vec<Catalog>,
    selected: String,
    labs: Vec<Lab>,
    #[serde(default)]
    search_index: Vec<SearchItem>,
    active_lab: Option<String>,
    resume_lab: Option<String>,
    account: Account,
    error: Option<String>,
    #[serde(default)]
    remote_checked: Option<bool>,
    #[serde(default)]
    admin: AdminData,
}

#[derive(Clone, Debug, Default, Deserialize)]
struct AdminData {
    settings: Option<Vec<SettingRow>>,
    traces: Option<Vec<TraceRow>>,
}

#[derive(Clone, Debug, Deserialize)]
struct SettingRow {
    key: String, value: serde_json::Value, source: String, environment: String,
    /// The values of a closed setting, chosen from a list (#481); empty when it is typed.
    #[serde(default)]
    choices: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
struct TraceRow { id: String, size: u64, modified: String }

/// Only the private temporary layout the host created for this action.
fn valid_layout_file(path: &str) -> bool {
    Path::new(path).is_absolute() && !path.contains("..") && path.ends_with("/layout.kdl")
        && path.rsplit('/').nth(1).is_some_and(|dir| dir.starts_with("dsoxlab-tab-"))
}

fn account_label(fr: bool, state: &str) -> &'static str {
    match (state, fr) {
        ("local_session", true) => "Session locale valide",
        ("local_session", false) => "Local session valid",
        ("expired", true) => "Session à renouveler",
        ("expired", false) => "Session needs refresh",
        ("disconnected", true) => "Non connecté",
        ("disconnected", false) => "Not connected",
        (_, true) => "Portail indisponible",
        (_, false) => "Portal unavailable",
    }
}

/// The name of an action, as the menus write it. An unknown action keeps its identifier.
fn action_label(fr: bool, action: &'static str) -> &'static str {
    let (f, e) = match action {
        "start" => ("Lancer le lab", "Start the lab"),
        "resume" => ("Reprendre le lab", "Resume the lab"),
        "clean" => ("Nettoyer le lab", "Clean the lab"),
        "reset" => ("Remettre le lab à zéro", "Reset the lab"),
        "submit" => ("Soumettre le lab", "Submit the lab"),
        "install" => ("Installer le catalogue", "Install the catalogue"),
        "install_external" => ("Ajouter un catalogue externe", "Add an external catalogue"),
        "update" => ("Mettre à jour le catalogue", "Update the catalogue"),
        "update_all" => ("Tout mettre à jour", "Update all"),
        "remove" => ("Retirer le catalogue", "Remove the catalogue"),
        "use" => ("Activer le catalogue", "Activate the catalogue"),
        "provider" => ("Choisir le provider", "Choose the provider"),
        "login" => ("Se connecter", "Log in"),
        "logout" => ("Se déconnecter", "Log out"),
        "push" => ("Envoyer mes résultats", "Push my results"),
        "doctor" => ("Diagnostic de l'installation", "Run the installation check"),
        "support" => ("Rapport de support", "Support report"),
        "show_log" => ("Lire la trace", "Read the trace"),
        "config_edit" => ("Modifier la valeur", "Edit the value"),
        "config_reset" => ("Revenir à la valeur par défaut", "Reset to default"),
        "resource_stop" => ("Arrêter la ressource", "Stop the resource"),
        "resource_pause" => ("Mettre la ressource en pause", "Pause the resource"),
        "resource_start" => ("Démarrer la ressource", "Start the resource"),
        "resource_destroy" => ("Détruire la ressource", "Destroy the resource"),
        "quit" => ("Quitter DSOXLab", "Quit DSOXLab"),
        other => (other, other),
    };
    if fr { f } else { e }
}

/// Pad (or clip) a label to exactly `width` cells so a selection bar fills its row.
fn padded(text: &str, width: usize) -> String {
    let text = ui::clip(text, width);
    let used = UnicodeWidthStr::width(text.as_str());
    format!("{text}{}", " ".repeat(width.saturating_sub(used)))
}

/// Minimum size for the two-panel layout; below it the stacked layout is used.
const WIDE_COLS: usize = 100;
const WIDE_ROWS: usize = 24;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Tab { Catalogs, Labs, Search, Settings, Logs }

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum AdminView { Settings, Logs }

#[derive(Clone, Debug, PartialEq, Eq)]
enum Intent {
    Catalogs, Labs, Catalog(usize), Lab(usize), Search, Filter, Refresh,
    Request(&'static str), Confirm, Cancel, TargetNext, TargetPrev,
    Global, GlobalHit(usize), CopyGuide, CheckUpdates, Admin(AdminView), AdminRow(usize), AdminAction(&'static str),
    Help, Resources, ResourceRow(usize), ResourceAction(&'static str), ResourceRefresh,
}

#[derive(Clone, Debug)]
struct Request {
    action: &'static str,
    catalog: String,
    lab: String,
    target: Option<usize>,
}

/// Actions the host may run in a pane beside the dashboard (mirrors `PANE_ACTIONS`).
const PANE_ACTIONS: [&str; 24] = ["start", "resume", "clean", "reset", "submit", "install", "update", "remove",
    "use", "provider", "login", "logout", "push", "install_external", "update_all", "doctor", "support",
    "show_log", "config_edit", "config_reset",
    "resource_stop", "resource_pause", "resource_start", "resource_destroy"];

/// Address without scheme or `www.`, cut in the middle when too long so the end stays visible.
fn short_url(url: &str, width: usize) -> String {
    let bare = url.strip_prefix("https://").or_else(|| url.strip_prefix("http://")).unwrap_or(url);
    let bare = bare.strip_prefix("www.").unwrap_or(bare).trim_end_matches('/');
    let chars: Vec<char> = bare.chars().collect();
    if chars.len() <= width || width < 8 { return bare.chars().take(width.max(1)).collect(); }
    let tail = (width - 1) * 2 / 3;
    let head = width - 1 - tail;
    format!("{}…{}", chars[..head].iter().collect::<String>(), chars[chars.len() - tail..].iter().collect::<String>())
}

/// A program in the foreground of a lab terminal, as the host probe names it (#479).
#[derive(Clone, Debug, Deserialize)]
struct BusyProgram { program: String, lab: String }

#[derive(Deserialize)]
struct BusyAnswer { schema: u32, busy: Vec<BusyProgram> }

#[derive(Default)]
pub struct Dashboard {
    // The help button shows only when the layout passed this plugin's address. The help is
    // drawn inside this pane: a floating pane opened from the workspace's tab stays hidden
    // (measured on Zellij 0.45.1), while the dashboard already fills the window.
    self_url: String,
    theme_name: String,
    version: String,
    help_open: bool,
    help_scroll: usize,
    help_max: usize,
    // The resources window (issue #443): read-only, drawn inside this pane like the help.
    // `None` while the host bridge answers; the text is the Markdown it renders.
    resources_open: bool,
    resources_doc: Option<ResDoc>,
    resources_failed: bool,
    // F10 (#479): the programs still running in a lab terminal, named by the confirmation,
    // and whether the dashboard has asked Zellij to quit (observable by the tests).
    busy: Vec<BusyProgram>,
    quitting: bool,
    resources_cursor: usize,
    // The pending confirmation came from the Resources window: go back there after it.
    resources_return: bool,
    python: String,
    root: String,
    mailbox: String,
    panes: bool,
    floating: bool,
    lang: String,
    theme: Theme,
    selected: String,
    focus_lab: String,
    /// The lab last chosen in each catalogue's list, to find it again after another view (#497).
    lab_memory: BTreeMap<String, String>,
    /// The catalogue whose list was already placed: the first snapshot of a catalogue
    /// opens on its remembered or active lab (#497), the next ones keep the cursor.
    placed_catalog: String,
    data: Option<Snapshot>,
    allowed: bool,
    pending: bool,
    search: bool,
    query: String,
    filter: usize,
    catalog_view: bool,
    global_view: bool,
    global_query: String,
    global_cursor: usize,
    global_focus: Option<(String, String)>,
    admin_view: Option<AdminView>,
    admin_cursor: usize,
    timer_armed: bool,
    refresh_interval: u32,
    cursor: usize,
    confirmation: Option<Request>,
    notice: String,
    frame: Frame,
    actions: Vec<Intent>,
    // The tabs of this session, as Zellij last reported them (#459), and their ids.
    tab_names: Vec<String>,
    tab_ids: BTreeMap<String, usize>,
    // The lab tabs this dashboard opened, and whether a report has listed them yet:
    // only a tab already seen can be found closed.
    lab_tabs: Vec<(String, bool)>,
    // The name of the lab tab the pending `start`/`resume` will open.
    opening_tab: String,
}

/// The stable name of a lab's tab: one tab per catalogue and lab (#459).
pub fn lab_tab_name(catalog: &str, lab: &str) -> String {
    format!("{lab} · {catalog}")
}

fn kdl_string(text: &str) -> String {
    let escaped: String = text.chars().filter(|c| !c.is_control())
        .flat_map(|c| match c { '"' | '\\' => vec!['\\', c], _ => vec![c] }).collect();
    format!("\"{escaped}\"")
}

/// Put the panes of a layout written by the CLI inside one named tab, so that the
/// dashboard can find the tab again. A layout that already declares tabs is left alone.
pub fn layout_in_named_tab(layout: &str, name: &str) -> Option<String> {
    let body = layout.trim().strip_prefix("layout {")?.strip_suffix('}')?.trim_start_matches('\n');
    if body.lines().any(|l| l.trim_start().starts_with("tab ") || l.trim() == "tab") {
        return Some(layout.to_owned());
    }
    Some(format!("layout {{\n    tab name={} {{\n{body}    }}\n}}\n", kdl_string(name)))
}

impl Dashboard {
    pub fn from_map(map: &BTreeMap<String, String>) -> Self {
        let get = |key: &str| map.get(key).cloned().unwrap_or_default();
        Self { self_url: get("self_url"), theme_name: get("theme"), version: ui::safe_line(&get("version")),
            python: get("python"), root: get("root"), mailbox: get("mailbox"),
            panes: get("panes") != "false", floating: get("pane_mode") != "tiled",
            selected: get("selected"), focus_lab: get("focus_lab"), lang: get("lang"), theme: Theme::parse(&get("theme")), notice: get("notice"),
            catalog_view: get("view") != "labs",
            admin_view: match get("view").as_str() { "settings" => Some(AdminView::Settings), "logs" => Some(AdminView::Logs), _ => None },
            refresh_interval: get("refresh_interval").parse::<u32>().ok().filter(|v| *v <= 3600).unwrap_or(60),
            ..Self::default() }
    }

    fn fr(&self) -> bool { self.lang == "fr" }

    pub fn valid(&self) -> bool {
        Path::new(&self.python).is_absolute() && Path::new(&self.root).is_absolute()
            && Path::new(&self.mailbox).is_absolute()
    }

    fn catalog(&self) -> Option<&Catalog> {
        self.data.as_ref()?.catalogs.iter().find(|c| c.id == self.selected)
    }

    /// The catalogue an action applies to: on the Catalogs screen, the highlighted row,
    /// not the catalogue opened last. `u` on a highlighted catalogue updated the one
    /// opened before it.
    fn focused_catalog(&self) -> Option<&Catalog> {
        if self.catalog_view && !self.global_view {
            return self.data.as_ref()?.catalogs.get(self.cursor);
        }
        self.catalog()
    }

    fn matches(&self) -> Vec<usize> {
        let Some(data) = &self.data else { return Vec::new() };
        let query = self.query.to_lowercase();
        data.labs.iter().enumerate().filter(|(_, l)| {
            let filter = match self.filter {
                1 => l.state == "new", 2 => l.state == "failed",
                3 => l.state == "passed", 4 => matches!(l.kind.as_str(), "challenge" | "capstone"),
                _ => true,
            };
            let haystack = format!("{} {} {} {} {} {} {}", l.id, l.title, l.section,
                l.level, l.kind, l.skills.join(" "), l.difficulty).to_lowercase();
            filter && query.split_whitespace().all(|word| haystack.contains(word))
        }).map(|(i, _)| i).collect()
    }

    fn global_matches(&self) -> Vec<usize> {
        let Some(data) = &self.data else { return Vec::new() };
        let query = self.global_query.to_lowercase();
        data.search_index.iter().enumerate().filter(|(_, l)| {
            let haystack = format!("{} {} {} {} {} {} {} {}", l.catalog, l.id, l.title,
                l.section, l.level, l.kind, l.skills.join(" "), l.difficulty).to_lowercase();
            query.split_whitespace().all(|word| haystack.contains(word))
        }).map(|(i, _)| i).collect()
    }

    fn open_global_hit(&mut self, index: usize) {
        let Some(data) = &self.data else { return };
        let Some(i) = self.global_matches().get(index).copied() else { return };
        let Some(hit) = data.search_index.get(i) else { return };
        // A hit is navigation only. Re-read the selected catalogue before
        // allowing any action; IDs are scoped to their catalogue.
        self.selected = hit.catalog.clone();
        self.focus_lab = hit.id.clone();
        self.catalog_view = false;
        self.global_view = false;
        self.search = false;
        self.query.clear();
        self.filter = 0;
        self.cursor = 0;
        self.data = None;
        self.refresh();
    }

    /// Remember the lab chosen in this catalogue's list, before another view takes the cursor (#497).
    fn remember_lab(&mut self) {
        if self.catalog_view || self.global_view || self.admin_view.is_some() { return; }
        if let Some(id) = self.selected_lab().map(|l| l.id.clone()) {
            self.lab_memory.insert(self.selected.clone(), id);
        }
    }

    /// Where the labs list of this catalogue opens: the lab chosen there last, else the
    /// active lab, else the first one (#497).
    fn opening_lab_position(&self) -> Option<usize> {
        let data = self.data.as_ref()?;
        let matches = self.matches();
        let at = |id: &str| matches.iter().position(|i| data.labs[*i].id == id);
        self.lab_memory.get(&self.selected).and_then(|id| at(id))
            .or_else(|| data.active_lab.as_deref().and_then(at))
    }

    fn selected_lab(&self) -> Option<&Lab> {
        let i = *self.matches().get(self.cursor)?;
        self.data.as_ref()?.labs.get(i)
    }

    /// Open the resources window and ask the host bridge for a fresh inventory (#443).
    /// A refresh already running keeps the window open; the probe starts when it ends.
    fn open_resources(&mut self) {
        self.resources_open = true;
        self.resources_doc = None;
        self.resources_failed = false;
        self.command("resources", &["resources".into()]);
    }

    /// After a confirmation asked from the Resources window, show the window again. The
    /// inventory refreshes when the action's pane ends (`CommandPaneExited`).
    fn back_to_resources(&mut self) {
        if std::mem::take(&mut self.resources_return) { self.resources_open = true; }
    }

    fn receive_resources(&mut self, stdout: &[u8]) {
        match serde_json::from_slice::<ResDoc>(stdout) {
            Ok(doc) if doc.schema == 1 => {
                let count = doc.sources.iter().map(|s| s.resources.len()).sum::<usize>();
                self.resources_cursor = self.resources_cursor.min(count.saturating_sub(1));
                self.resources_doc = Some(doc);
            }
            _ => self.resources_failed = true,
        }
    }

    /// Every resource of every source, in display order: what the cursor walks.
    fn resource_items(&self) -> Vec<&ResItem> {
        self.resources_doc.as_ref().map_or(Vec::new(), |d| d.sources.iter().flat_map(|s| s.resources.iter()).collect())
    }

    /// Which actions a resource in this state accepts: stop, pause, start, destroy.
    fn resource_allows(state: &str, action: &str) -> bool {
        match action {
            "resource_stop" => matches!(state, "running" | "paused"),
            "resource_pause" => state == "running",
            "resource_start" => matches!(state, "stopped" | "paused"),
            "resource_destroy" => true,
            _ => false,
        }
    }

    /// Ask the host to act on the selected resource. Destroying asks first; the other
    /// actions are reversible and run at once, in a pane beside the workspace.
    fn resource_action(&mut self, action: &'static str) {
        if self.pending || !self.allowed { return; }
        let Some(item) = self.resource_items().get(self.resources_cursor).copied() else { return };
        if !Self::resource_allows(&item.state, action) { return; }
        let request = Request { action, catalog: "@resources".into(), lab: item.id.clone(), target: None };
        self.confirmation = Some(request);
        if action == "resource_destroy" {
            // The confirmation draws over the workspace; Enter or Esc brings the window back.
            self.resources_open = false;
            self.resources_return = true;
        } else {
            self.confirm();
        }
    }

    fn resources_page(&mut self, frame: Frame, rows: usize, cols: usize) -> Frame {
        let fr = self.fr();
        let tr = ui::translator(fr);
        let mut actions = Vec::new();
        let mut frame = crate::Ui::brand_frame(frame, rows, cols, self.theme,
            tr("Ressources du poste", "Resources of this computer"),
            Some(("Esc", tr("Fermer", "Close"), Control::CloseHelp)), "");
        let Some(doc) = self.resources_doc.clone() else {
            let text = if self.resources_failed {
                tr(" L'inventaire n'a pas pu être lu. R pour réessayer, ou dsoxlab infra resources dans un terminal.",
                   " The inventory could not be read. R to retry, or dsoxlab infra resources in a terminal.")
            } else { tr(" Inventaire en cours…", " Taking the inventory…") };
            frame.line(text, if self.resources_failed { Style::Warn } else { Style::Muted });
            Self::act(&mut actions, &mut frame, "R", tr("Actualiser", "Refresh"), Intent::ResourceRefresh, !self.pending, false);
            frame.end_buttons();
            self.actions = actions;
            return frame;
        };
        Self::resource_gauges(&mut frame, &doc, cols, fr);
        frame.newline();
        let items = self.resource_items().into_iter().cloned().collect::<Vec<_>>();
        let selected = items.get(self.resources_cursor).cloned();
        // The list takes the rows left between the gauges and the action bar.
        let room = rows.saturating_sub(frame.row() + 4).max(1);
        self.resource_list(&mut frame, &mut actions, &doc, room, cols);
        frame.newline();
        let state = selected.as_ref().map_or("", |i| i.state.as_str());
        let ready = !self.pending && selected.is_some();
        for (key, fr_label, en_label, action) in [
            ("a", "Arrêter", "Stop", "resource_stop"), ("p", "Pause", "Pause", "resource_pause"),
            ("s", "Démarrer", "Start", "resource_start"), ("d", "Détruire", "Destroy", "resource_destroy"),
        ] {
            Self::act(&mut actions, &mut frame, key, tr(fr_label, en_label), Intent::ResourceAction(action),
                ready && Self::resource_allows(state, action), action == "resource_destroy");
        }
        Self::act(&mut actions, &mut frame, "R", tr("Actualiser", "Refresh"), Intent::ResourceRefresh, !self.pending, false);
        frame.end_buttons();
        frame.footer(tr("↑ ↓  choisir   a p s d  agir   R  actualiser   Esc  fermer",
                        "↑ ↓  choose   a p s d  act   R  refresh   Esc  close"));
        self.actions = actions;
        frame
    }

    /// CPU, memory (with dsoxlab's share in another colour), load and disks, as bars.
    fn resource_gauges(frame: &mut Frame, doc: &ResDoc, cols: usize, fr: bool) {
        let tr = ui::translator(fr);
        let width = cols.saturating_sub(48).clamp(10, 40);
        let mut gauge = |label: &str, pct: Option<f64>, share: f64, text: String| {
            let mut spans = vec![(format!(" {label:<14}"), Style::Strong)];
            match pct {
                Some(p) => {
                    spans.extend(bar_spans(width, p, share, gauge_style(p)));
                    spans.push((format!(" {p:>3.0} %  "), gauge_style(p)));
                }
                None => spans.push((format!("{:<w$}", tr("non mesuré", "not measured"), w = width + 7), Style::Muted)),
            }
            spans.push((text, Style::Normal));
            spans_line(frame, &spans);
        };
        let h = &doc.host;
        let cores = if fr { format!("{} cœurs", h.cpus) } else { format!("{} cores", h.cpus) };
        gauge("CPU", h.cpu_percent, 0.0, cores.clone());
        if let (Some(total), Some(available)) = (h.memory_total, h.memory_available) {
            let used = total.saturating_sub(available);
            let pct = used as f64 * 100.0 / total.max(1) as f64;
            let share = doc.dsoxlab_memory_used as f64 * 100.0 / total.max(1) as f64;
            gauge(tr("Mémoire", "Memory"), Some(pct), share, format!("{} / {} · dsoxlab {}",
                human_size(used, fr), human_size(total, fr), human_size(doc.dsoxlab_memory_used, fr)));
        } else {
            gauge(tr("Mémoire", "Memory"), None, 0.0, String::new());
        }
        match h.load.as_deref() {
            Some([one, five, fifteen, ..]) => {
                let pct = one * 100.0 / h.cpus.max(1) as f64;
                gauge(tr("Charge", "Load"), Some(pct), 0.0, format!("{one:.2} · {five:.2} · {fifteen:.2}   ({cores})"));
            }
            _ => gauge(tr("Charge", "Load"), None, 0.0, String::new()),
        }
        for disk in &h.disks {
            let pct = disk.used as f64 * 100.0 / disk.total.max(1) as f64;
            let label = match disk.label.strip_prefix("pool ") {
                Some(pool) => format!("Pool {pool}"),
                None => format!("{} {}", tr("Disque", "Disk"), disk.label),
            };
            gauge(&ui::clip_ellipsis(&label, 13), Some(pct), 0.0,
                format!("{} / {}", human_size(disk.used, fr), human_size(disk.total, fr)));
        }
    }

    /// One heading per source, then its resources, the selected one highlighted. Only the
    /// rows that fit are drawn, kept around the cursor.
    fn resource_list(&self, frame: &mut Frame, actions: &mut Vec<Intent>, doc: &ResDoc, room: usize, cols: usize) {
        let fr = self.fr();
        let tr = ui::translator(fr);
        let name_w = cols.saturating_sub(60).clamp(14, 32);
        let mut lines: Vec<(Option<usize>, Vec<(String, Style)>)> = Vec::new();
        let mut index = 0;
        for source in &doc.sources {
            let title = match source.kind.as_str() {
                "kvm" => tr("Machines KVM", "KVM machines"),
                "incus" => tr("Instances Incus", "Incus instances"),
                "docker" => tr("Conteneurs des services", "Service containers"),
                _ => "?",
            };
            let note = match source.status.as_str() {
                "absent" => tr("non installé sur ce poste", "not installed on this computer").to_owned(),
                "not_measured" => format!("{} : {}", tr("non mesuré", "not measured"), source.detail),
                _ if source.resources.is_empty() => tr("aucune ressource dsoxlab", "no dsoxlab resource").to_owned(),
                _ => String::new(),
            };
            let mut head = vec![(format!(" {title}"), Style::H2)];
            if !note.is_empty() { head.push((format!("  {note}"), if source.status == "not_measured" { Style::Warn } else { Style::Muted })); }
            lines.push((None, head));
            for item in &source.resources {
                let (mark, state_style, state) = match item.state.as_str() {
                    "running" => ("●", Style::Good, tr("en cours", "running")),
                    "paused" => ("◐", Style::Warn, tr("en pause", "paused")),
                    "stopped" => ("○", Style::Muted, tr("arrêtée", "stopped")),
                    other => ("?", Style::Muted, if other.is_empty() { "?" } else { "…" }),
                };
                let used = item.memory_used.map_or_else(|| tr("non mesurée", "not measured").to_owned(),
                    |b| if b == 0 { "-".to_owned() } else { human_size(b, fr) });
                let alloc = item.memory_allocated.map_or("-".to_owned(), |b| human_size(b, fr));
                lines.push((Some(index), vec![
                    (format!("   {mark} "), state_style),
                    (padded(&item.name, name_w), Style::Strong),
                    (format!(" {}", padded(item.catalog.as_deref().unwrap_or(tr("inconnu", "unknown")), 28)), Style::Normal),
                    (format!(" {}", padded(state, 9)), state_style),
                    (format!(" {:>10}", used), Style::Normal),
                    (format!(" / {alloc}"), Style::Muted),
                ]));
                index += 1;
            }
        }
        // Keep the cursor's line in view.
        let cursor_line = lines.iter().position(|(i, _)| *i == Some(self.resources_cursor)).unwrap_or(0);
        let (first, last) = ui::window(room.min(lines.len()).max(1), cursor_line);
        let first = first.min(lines.len().saturating_sub(room));
        for (i, spans) in lines.iter().skip(first).take(room.min(last.max(room))) {
            match i {
                Some(i) => {
                    let control = Self::push(actions, Intent::ResourceRow(*i));
                    frame.item(spans, control, *i == self.resources_cursor, true);
                }
                None => spans_line(frame, spans),
            }
        }
    }

    fn command(&mut self, kind: &str, args: &[String]) {
        if self.pending || !self.allowed || !self.valid() { return; }
        self.pending = true;
        #[cfg(target_arch = "wasm32")]
        {
            let mut argv = vec![self.python.clone(), "-m".into(),
                "dsoxlab.services.workspace".into()];
            argv.extend_from_slice(args);
            let argv: Vec<&str> = argv.iter().map(String::as_str).collect();
            run_command_with_env_variables_and_cwd(&argv,
                BTreeMap::from([("DSOXLAB_LANG".into(), self.lang.clone())]),
                self.root.clone().into(), BTreeMap::from([("dashboard".into(), kind.into())]));
        }
        #[cfg(not(target_arch = "wasm32"))]
        let _ = (kind, args);
    }

    /// Open the validated command in a pane. The host already re-checked IDs and refused
    /// unsafe actions; an `accepted: false` answer only shows its reason.
    fn open_pane(&mut self, stdout: &[u8]) {
        let Ok(answer) = serde_json::from_slice::<serde_json::Value>(stdout) else {
            self.notice = "Invalid handoff / Transfert invalide".into();
            return;
        };
        if answer["schema"] != 1 || answer["accepted"] != true {
            self.notice = answer["reason"].as_str().unwrap_or("Refused / Refusé").chars().take(200).collect();
            // The host refused on the real state: the projection shown may be stale (N26).
            self.reread_after_refusal();
            return;
        }
        let argv: Vec<String> = answer["argv"].as_array().map(|a| a.iter()
            .filter_map(|v| v.as_str().map(str::to_owned)).collect()).unwrap_or_default();
        let title = answer["title"].as_str().unwrap_or("dsoxlab").to_owned();
        let layout = answer["layout_file"].as_str().filter(|p| valid_layout_file(p)).unwrap_or("").to_owned();
        self.open_pane_argv(&argv, &title, &layout);
    }

    #[cfg(target_arch = "wasm32")]
    fn open_pane_argv(&mut self, argv: &[String], title: &str, layout: &str) {
        let Some((path, args)) = argv.split_first() else { return };
        let mut command = CommandToRun::new(path.as_str());
        command.args = args.to_vec();
        command.cwd = Some(self.root.clone().into());
        let context = BTreeMap::from([("dashboard".into(), "pane".into()), ("title".into(), title.into()),
            ("layout_file".into(), layout.into()), ("tab".into(), self.opening_tab.clone())]);
        if self.floating { open_command_pane_floating(command, None, context); }
        else { open_command_pane(command, context); }
        self.notice = format!("► {title}");
    }

    #[cfg(not(target_arch = "wasm32"))]
    fn open_pane_argv(&mut self, argv: &[String], title: &str, layout: &str) {
        self.notice = format!("► {title} ({} args, {})", argv.len(), layout);
    }

    /// The lab's layout was written by the CLI: read it, then open it as a tab of this session.
    #[cfg(target_arch = "wasm32")]
    fn read_layout(&mut self, file: &str, tab: &str) {
        if !valid_layout_file(file) { return; }
        run_command_with_env_variables_and_cwd(&["cat", file], BTreeMap::new(), self.root.clone().into(),
            BTreeMap::from([("dashboard".into(), "layout".into()), ("layout_file".into(), file.into()),
                ("tab".into(), tab.into())]));
    }

    fn refresh(&mut self) { self.refresh_with("snapshot"); }

    fn refresh_with(&mut self, kind: &str) {
        // Never allow actions using an old catalogue projection while a new one loads.
        if self.pending || !self.allowed || !self.valid() { return; }
        if self.global_view {
            self.global_focus = self.data.as_ref().and_then(|d| self.global_matches().get(self.global_cursor).and_then(|i| d.search_index.get(*i))).map(|hit| (hit.catalog.clone(), hit.id.clone()));
        } else if !self.catalog_view {
            if let Some(lab) = self.selected_lab() { self.focus_lab = lab.id.clone(); }
        }
        self.data = None;
        self.command(kind, &[kind.into(), self.selected.clone()]);
    }

    fn check_updates(&mut self) {
        let Some(id) = self.focused_catalog().filter(|c| self.catalog_view && c.installed && c.managed).map(|c| c.id.clone()) else { return };
        self.command("check-updates", &["check-updates".into(), id]);
    }

    fn should_refresh(&self) -> bool {
        self.allowed && !self.pending && !self.search && self.confirmation.is_none() && self.admin_view.is_none()
    }

    #[cfg(target_arch = "wasm32")]
    fn arm_timer(&mut self) {
        if self.allowed && !self.timer_armed && self.refresh_interval > 0 {
            self.timer_armed = true;
            set_timeout(f64::from(self.refresh_interval));
        }
    }

    fn request(&mut self, action: &'static str) {
        if !self.allowed || self.pending || self.confirmation.is_some() || self.global_view { return; }
        if action == "resume" && self.catalog_view && !self.resume_from_catalogues() { return; }
        if self.catalog_view && matches!(action, "install_external" | "update_all") {
            if action == "update_all" && !self.data.as_ref().is_some_and(|d| d.catalogs.iter().any(|c| c.installed && c.managed)) { return; }
            let catalog = if action == "update_all" { "@all" } else { "@external" };
            self.confirmation = Some(Request { action, catalog: catalog.into(), lab: String::new(), target: None });
            return;
        }
        let lab_action = matches!(action, "start" | "resume" | "clean" | "reset" | "submit");
        if lab_action && self.open_lab_tab(action) { return; }
        let Some(catalog) = self.focused_catalog() else { return };
        let Some(data) = self.data.as_ref() else { return };
        let lab = self.selected_lab();
        if lab_action && lab.is_none() { return; }
        let id = lab.map(|l| l.id.as_str()).unwrap_or("");
        // A VM lab of a catalogue whose provider is not chosen cannot start (#480): offer the
        // choice first, instead of a start that fails in its pane.
        let start_needs_provider = action == "start" && !self.catalog_view && catalog.provider_to_choose()
            && lab.is_some_and(|l| l.runtime != "shell");
        if action == "provider" || start_needs_provider {
            let choice = (catalog.installed && catalog.providers.len() > 1 && data.error.is_none()).then(|| (
                catalog.id.clone(), catalog.providers.iter().position(|p| *p == catalog.provider).unwrap_or(0)));
            let fr = self.fr();
            let tr = ui::translator(fr);
            if let Some((catalog_id, current)) = choice {
                if start_needs_provider {
                    self.notice = tr("Choisissez d'abord le provider de ce catalogue, puis relancez le lab (s).",
                        "Choose this catalogue's provider first, then start the lab again (s).").into();
                }
                self.confirmation = Some(Request { action: "provider", catalog: catalog_id,
                    lab: String::new(), target: Some(current) });
            } else {
                self.notice = tr("Ce catalogue ne déclare qu'un provider : rien à choisir.",
                    "This catalogue declares a single provider: nothing to choose.").into();
            }
            return;
        }
        // The selected lab is active and its environment still answers.
        let resumable = data.active_lab.as_deref() == Some(id) && data.resume_lab.as_deref() == Some(id);
        let permitted = match action {
            "install" => !catalog.installed,
            "update" | "remove" => catalog.installed && catalog.managed && catalog.idle() && data.error.is_none(),
            "use" => catalog.installed && catalog.managed,
            "login" => catalog.installed && data.error.is_none() && data.account.state != "unavailable",
            "logout" | "push" => catalog.installed && data.error.is_none() && matches!(data.account.state.as_str(), "local_session" | "expired"),
            // Only a lab that can be resumed is refused: one whose environment is gone starts again (#459).
            "start" => !self.catalog_view && !resumable
                && data.error.is_none()
                && lab.is_some_and(|l| l.runtime == "shell" || !l.targets.is_empty()),
            "resume" => !self.catalog_view && data.resume_lab.as_deref() == Some(id),
            "clean" | "reset" | "submit" => !self.catalog_view && resumable,
            _ => false,
        };
        if permitted {
            self.confirmation = Some(Request { action, catalog: catalog.id.clone(),
                lab: if lab_action { id.to_owned() } else { String::new() },
                target: lab.filter(|l| action == "start" && l.targets.len() == 1).map(|_| 0) });
        } else {
            // A key that does nothing looks broken: say why.
            let fr = self.fr();
            let tr = ui::translator(fr);
            let reason = match action {
                "login" | "logout" | "push" if data.account.state == "unavailable" =>
                    tr("Ce catalogue ne déclare aucun portail : rien où se connecter ni où envoyer.",
                       "This catalogue declares no portal: nothing to sign in to or send to."),
                "logout" | "push" if !matches!(data.account.state.as_str(), "local_session" | "expired") =>
                    tr("Connectez-vous d'abord (l).", "Sign in first (l)."),
                "start" if data.active_lab.as_deref() == Some(id) =>
                    tr("Ce lab est déjà actif : reprenez-le (r).", "This lab is already active: resume it (r)."),
                "resume" if data.active_lab.as_deref() == Some(id) =>
                    tr("L'environnement de ce lab n'existe plus : relancez-le (s).",
                       "This lab's environment is gone: start it again (s)."),
                "resume" | "clean" | "reset" | "submit" => tr("Ce lab n'est pas l'environnement actif.", "This lab is not the active environment."),
                "update" | "remove" if !catalog.idle() =>
                    tr("Un lab de ce catalogue est actif : nettoyez-le d'abord (x).",
                       "A lab of this catalogue is active: clean it first (x)."),
                _ => "",
            };
            if !reason.is_empty() { self.notice = reason.into(); }
            // The lab may have ended elsewhere since the last snapshot: read the state
            // again, so that a second `s` acts on the real state (N26).
            if action == "start" { self.reread_after_refusal(); }
        }
    }

    /// `r` on the Catalogues screen (#478): go to the active lab of the opened catalogue, so
    /// that the resume goes on as from the Labs screen. It refused before, with "not the active
    /// environment", while the lab was active. Returns false when there is nothing to resume,
    /// after saying why.
    fn resume_from_catalogues(&mut self) -> bool {
        let tr = ui::translator(self.fr());
        let focused = self.focused_catalog().map(|c| c.id.clone());
        let active = self.data.as_ref().and_then(|d| d.resume_lab.clone());
        if focused.as_deref().is_some_and(|c| c != self.selected) {
            self.notice = tr("Entrée ouvre ce catalogue ; r y reprend son lab actif.",
                             "Enter opens this catalogue; r resumes its active lab there.").into();
            return false;
        }
        let Some(lab) = active else {
            self.notice = tr("Aucun lab à reprendre dans ce catalogue.", "No lab to resume in this catalogue.").into();
            return false;
        };
        self.filter = 0;
        self.query.clear();
        let position = self.data.as_ref().and_then(|d| self.matches().iter().position(|i| d.labs[*i].id == lab));
        let Some(position) = position else {
            self.notice = tr("Aucun lab à reprendre dans ce catalogue.", "No lab to resume in this catalogue.").into();
            return false;
        };
        self.catalog_view = false;
        self.admin_view = None;
        self.search = false;
        self.cursor = position;
        true
    }

    /// The selected lab's tab, if this session shows it.
    fn selected_lab_tab(&self) -> Option<String> {
        if self.catalog_view { return None; }
        let tab = lab_tab_name(&self.catalog()?.id, &self.selected_lab()?.id);
        self.tab_names.contains(&tab).then_some(tab)
    }

    /// `start` and `resume` on a lab whose tab is open go to that tab rather than open
    /// a duplicate (#459). Returns whether the action was handled here. `clean` is not:
    /// once confirmed, it closes the tab itself (see `close_lab_tab`).
    fn open_lab_tab(&mut self, action: &str) -> bool {
        if matches!(action, "clean" | "reset" | "submit") { return false; }
        let Some(tab) = self.selected_lab_tab() else { return false };
        // A tab whose environment is gone (VM destroyed elsewhere) shows a dead terminal:
        // `s` starts the lab again instead, and closes that tab (#459).
        let resumable = self.data.as_ref().and_then(|d| d.resume_lab.as_deref())
            .is_some_and(|lab| self.selected_lab().is_some_and(|l| l.id == lab));
        let active = self.data.as_ref().and_then(|d| d.active_lab.as_deref())
            .is_some_and(|lab| self.selected_lab().is_some_and(|l| l.id == lab));
        if active && !resumable { return false; }
        self.focus_tab(&tab);
        self.notice = format!("► {tab}");
        true
    }

    /// A confirmed clean closes the lab's tab first: cleaning means cleaning, the
    /// learner has nothing to close by hand. The tab is forgotten at once, so that its
    /// disappearance is not reported as a manual closure.
    fn close_lab_tab(&mut self, catalog: &str, lab: &str) {
        let tab = lab_tab_name(catalog, lab);
        let id = self.tab_ids.remove(&tab);
        self.tab_names.retain(|n| *n != tab);
        self.lab_tabs.retain(|(n, _)| *n != tab);
        #[cfg(target_arch = "wasm32")]
        if let Some(id) = id { close_tab_with_id(id as u64); }
        #[cfg(not(target_arch = "wasm32"))]
        let _ = id;
    }

    fn focus_tab(&mut self, tab: &str) {
        #[cfg(target_arch = "wasm32")]
        go_to_tab_name(tab);
        #[cfg(not(target_arch = "wasm32"))]
        let _ = tab;
    }

    /// Zellij reported the tabs of this session (#459). A lab tab this dashboard opened
    /// and that is gone was closed by hand: say so, and destroy nothing. The lab stays
    /// active and can be resumed.
    pub fn tabs_changed(&mut self, names: Vec<String>) {
        let closed: Vec<String> = self.lab_tabs.iter()
            .filter(|(name, seen)| *seen && !names.contains(name)).map(|(n, _)| n.clone()).collect();
        self.lab_tabs.retain(|(name, seen)| !*seen || names.contains(name));
        for (name, seen) in &mut self.lab_tabs { if names.contains(name) { *seen = true; } }
        self.tab_names = names;
        if let Some(tab) = closed.first() {
            self.notice = if self.fr() {
                format!("Onglet {tab} fermé : le lab reste actif, reprenez-le (r).")
            } else {
                format!("Tab {tab} closed: the lab is still active, resume it (r).")
            };
            self.reread_after_refusal();
        }
    }

    /// The lab's tab was just opened from its layout: watch it.
    fn tab_opened(&mut self, name: &str) {
        if !name.is_empty() && !self.lab_tabs.iter().any(|(n, _)| n == name) {
            self.lab_tabs.push((name.to_owned(), false));
        }
    }

    /// Read the state again after a refused action, keeping the reason on screen.
    fn reread_after_refusal(&mut self) {
        if self.should_refresh() { self.refresh(); }
    }

    /// The closed list of values of a setting, empty when the value is typed (#481).
    fn setting_choices(&self, key: &str) -> &[String] {
        self.data.as_ref().and_then(|d| d.admin.settings.as_ref()?.iter().find(|r| r.key == key))
            .map_or(&[], |r| r.choices.as_slice())
    }

    /// The providers a catalogue offers to choose from (#480).
    fn catalog_providers(&self, id: &str) -> &[String] {
        self.data.as_ref().and_then(|d| d.catalogs.iter().find(|c| c.id == id)).map_or(&[], |c| c.providers.as_slice())
    }

    fn request_target(&self, req: &Request) -> Option<String> {
        if req.action == "provider" {
            return self.catalog_providers(&req.catalog).get(req.target?).cloned();
        }
        if req.action == "config_edit" {
            let choices = self.setting_choices(&req.lab);
            if choices.is_empty() { return Some(String::new()); }
            return choices.get(req.target?).cloned();
        }
        if req.action != "start" { return Some(String::new()); }
        let lab = self.data.as_ref()?.labs.iter().find(|l| l.id == req.lab)?;
        if lab.runtime == "shell" { return Some(String::new()); }
        Some(lab.targets.get(req.target?)?.id.clone())
    }

    fn change_target(&mut self, forward: bool) {
        let count = match self.confirmation.as_ref() {
            Some(r) if r.action == "config_edit" => self.setting_choices(&r.lab).len(),
            Some(r) if r.action == "provider" => self.catalog_providers(&r.catalog).len(),
            Some(r) if r.action == "start" =>
                self.data.as_ref().and_then(|d| d.labs.iter().find(|l| l.id == r.lab)).map_or(0, |l| l.targets.len()),
            _ => return,
        };
        let Some(req) = &mut self.confirmation else { return };
        if count == 0 { return; }
        req.target = Some(match req.target {
            None => if forward { 0 } else { count - 1 },
            Some(i) if forward => (i + 1) % count,
            Some(i) => (i + count - 1) % count,
        });
    }

    fn quit_now(&mut self) {
        self.quitting = true;
        #[cfg(target_arch = "wasm32")]
        quit_zellij();
    }

    fn ask_before_quitting(&mut self, busy: Vec<BusyProgram>) {
        self.busy = busy;
        self.admin_view = None;
        self.resources_open = false;
        self.help_open = false;
        #[cfg(target_arch = "wasm32")]
        switch_tab_to(1);
        self.confirmation = Some(Request { action: "quit", catalog: "@quit".into(), lab: String::new(), target: None });
    }

    /// F10 (#479): Zellij sends `dsoxlab_quit` instead of quitting. Ask the host which programs
    /// run in a lab terminal; quit at once only when the answer is "none".
    pub fn quit_requested(&mut self) {
        if self.confirmation.as_ref().is_some_and(|r| r.action == "quit") { return; }
        if self.pending || !self.allowed || !self.valid() {
            // Another command runs, or no probe can be run: ask, never quit blind.
            self.ask_before_quitting(Vec::new());
            return;
        }
        self.command("busy", &["busy".into()]);
    }

    /// The probe's answer. A failed or unreadable probe proves nothing: it asks.
    pub fn receive_busy(&mut self, ok: bool, stdout: &[u8]) {
        self.pending = false;
        let answer = if ok { serde_json::from_slice::<BusyAnswer>(stdout).ok().filter(|a| a.schema == 1) } else { None };
        match answer {
            Some(a) if a.busy.is_empty() => self.quit_now(),
            Some(a) => self.ask_before_quitting(a.busy),
            None => self.ask_before_quitting(Vec::new()),
        }
    }

    fn confirm(&mut self) {
        if self.confirmation.as_ref().is_some_and(|r| r.action == "quit") {
            self.confirmation = None;
            self.quit_now();
            return;
        }
        let Some(req) = self.confirmation.as_ref() else { return };
        let Some(target) = self.request_target(req) else { return };
        let Some(req) = self.confirmation.take() else { return };
        // The language is a workstation setting (#482): the dashboard speaks it at once, and so do
        // the commands it starts. `auto` takes effect at the next launch.
        if req.action == "config_edit" && req.lab == "interface.lang" && matches!(target.as_str(), "fr" | "en") {
            self.lang = target.clone();
        }
        // A start closes a tab left on an environment that is gone (#459).
        if matches!(req.action, "clean" | "reset" | "start") { self.close_lab_tab(&req.catalog, &req.lab); }
        // A reset reopens the tab on the lab just reset (#476): the pane resumes it.
        self.opening_tab = if matches!(req.action, "start" | "resume" | "reset") { lab_tab_name(&req.catalog, &req.lab) } else { String::new() };
        if self.panes && PANE_ACTIONS.contains(&req.action) {
            self.command("pane", &["pane".into(), req.action.into(), req.catalog, req.lab, target]);
            return;
        }
        self.command("request", &["request".into(), self.mailbox.clone(),
            req.action.into(), req.catalog, req.lab, target]);
    }

    fn admin_rows(&self) -> usize {
        self.data.as_ref().map_or(0, |d| match self.admin_view {
            Some(AdminView::Settings) => d.admin.settings.as_ref().map_or(0, Vec::len),
            Some(AdminView::Logs) => d.admin.traces.as_ref().map_or(0, Vec::len),
            None => 0,
        })
    }

    fn admin_request(&mut self, action: &'static str) {
        if self.admin_view.is_none() || self.pending || !self.allowed || self.confirmation.is_some() { return; }
        let item = match action {
            "doctor" | "support" => Some(String::new()),
            "config_edit" | "config_reset" if self.admin_view == Some(AdminView::Settings) =>
                self.data.as_ref().and_then(|d| d.admin.settings.as_ref()?.get(self.admin_cursor)).map(|r| r.key.clone()),
            "show_log" if self.admin_view == Some(AdminView::Logs) =>
                self.data.as_ref().and_then(|d| d.admin.traces.as_ref()?.get(self.admin_cursor)).map(|r| r.id.clone()),
            _ => None,
        };
        if let Some(item) = item {
            // A closed setting opens on its current value (#481).
            let target = if action == "config_edit" {
                self.data.as_ref().and_then(|d| d.admin.settings.as_ref()?.iter().find(|r| r.key == item))
                    .and_then(|r| {
                        let current = r.value.as_str().map(str::to_owned).unwrap_or_else(|| r.value.to_string());
                        r.choices.iter().position(|c| *c == current).or((!r.choices.is_empty()).then_some(0))
                    })
            } else { None };
            self.confirmation = Some(Request { action, catalog: "@admin".into(), lab: item, target });
        }
    }

    fn admin_key(&mut self, key: Key) -> bool {
        match key {
            Key::Esc | Key::Char('1') => self.activate(Intent::Catalogs),
            Key::Char('2') => self.activate(Intent::Labs),
            Key::Char('3') => self.activate(Intent::Global),
            Key::Char('4') => self.activate(Intent::Admin(AdminView::Settings)),
            Key::Char('5') => self.activate(Intent::Admin(AdminView::Logs)),
            Key::Char('6') => self.activate(Intent::Resources),
            Key::Up => self.admin_cursor = self.admin_cursor.saturating_sub(1),
            Key::Down => self.admin_cursor = (self.admin_cursor + 1).min(self.admin_rows().saturating_sub(1)),
            Key::Home => self.admin_cursor = 0,
            Key::End => self.admin_cursor = self.admin_rows().saturating_sub(1),
            Key::Enter => self.admin_request(if self.admin_view == Some(AdminView::Settings) { "config_edit" } else { "show_log" }),
            Key::Char('x') => self.admin_request("config_reset"),
            Key::Char('d') => self.admin_request("doctor"),
            Key::Char('b') => self.admin_request("support"),
            Key::Char('R') => { self.admin_cursor = 0; self.refresh(); }
            _ => return false,
        }
        true
    }

    fn activate(&mut self, intent: Intent) {
        // The help needs no data and no command: it answers even while a refresh runs.
        if matches!(intent, Intent::Help) { self.help_open = true; return; }
        // The resources window opens at once and fills in when the probe answers.
        if matches!(intent, Intent::Resources) { self.open_resources(); return; }
        if self.resources_open && matches!(intent, Intent::ResourceRow(_)) {
            if let Intent::ResourceRow(i) = intent { self.resources_cursor = i; }
            return;
        }
        if self.pending || !self.allowed { return; }
        if self.confirmation.is_some() && !matches!(intent, Intent::Confirm | Intent::Cancel | Intent::TargetNext | Intent::TargetPrev) { return; }
        if matches!(intent, Intent::Admin(_) | Intent::Global | Intent::Catalogs | Intent::Catalog(_)) { self.remember_lab(); }
        match intent {
            Intent::Admin(view) => { self.admin_view = Some(view); self.global_view = false; self.search = false; self.admin_cursor = 0; }
            Intent::AdminRow(i) => self.admin_cursor = i.min(self.admin_rows().saturating_sub(1)),
            Intent::AdminAction(action) => self.admin_request(action),
            Intent::Global => { self.admin_view = None; self.global_view = true; self.search = false; }
            Intent::GlobalHit(i) => self.open_global_hit(i),
            Intent::Catalogs => { self.admin_view = None; self.global_view = false; self.catalog_view = true; self.cursor = self.data.as_ref().and_then(|d| d.catalogs.iter().position(|c| c.id == self.selected)).unwrap_or(0); self.search = false; }
            Intent::Labs => if self.catalog().is_some_and(|c| c.installed) { self.admin_view = None; self.global_view = false; self.catalog_view = false; self.search = false; self.cursor = self.opening_lab_position().unwrap_or(0); },
            Intent::Catalog(i) => {
                if let Some(c) = self.data.as_ref().and_then(|d| d.catalogs.get(i)) {
                    self.selected = c.id.clone();
                    // An installed catalogue opens on its labs; the others stay on their details to install.
                    self.catalog_view = !c.installed;
                    self.cursor = 0;
                    self.query.clear();
                    self.focus_lab.clear();
                    self.data = None;
                    self.refresh();
                }
            }
            Intent::Lab(i) => self.cursor = i,
            Intent::Search => if !self.catalog_view || self.global_view { self.search = true; },
            Intent::Filter => { self.filter = (self.filter + 1) % 5; self.cursor = 0; }
            Intent::Refresh => self.refresh(),
            Intent::CopyGuide => if let Some(url) = self.selected_lab().map(|l| l.guide_url.clone()).filter(|u| !u.is_empty()) {
                #[cfg(target_arch = "wasm32")]
                copy_to_clipboard(url.clone());
                self.notice = format!("{} {url}", if self.fr() { "Lien du guide copié :" } else { "Guide link copied:" });
            },
            Intent::CheckUpdates => self.check_updates(),
            Intent::Help | Intent::Resources => {}
            Intent::ResourceRow(i) => self.resources_cursor = i,
            Intent::ResourceAction(action) => self.resource_action(action),
            Intent::ResourceRefresh => self.open_resources(),
            Intent::Request(action) => self.request(action),
            Intent::Confirm => { self.confirm(); self.back_to_resources(); }
            Intent::Cancel => { self.confirmation = None; self.back_to_resources(); }
            Intent::TargetNext => self.change_target(true),
            Intent::TargetPrev => self.change_target(false),
        }
    }

    fn key(&mut self, key: Key) -> bool {
        if self.resources_open {
            let count = self.resource_items().len();
            match key {
                Key::Esc | Key::Char('q') | Key::Char('6') => self.resources_open = false,
                Key::Char('R') => self.open_resources(),
                Key::Down | Key::Char('j') => self.resources_cursor = (self.resources_cursor + 1).min(count.saturating_sub(1)),
                Key::Up | Key::Char('k') => self.resources_cursor = self.resources_cursor.saturating_sub(1),
                Key::Home => self.resources_cursor = 0,
                Key::End => self.resources_cursor = count.saturating_sub(1),
                Key::Char('a') => self.resource_action("resource_stop"),
                Key::Char('p') => self.resource_action("resource_pause"),
                Key::Char('s') => self.resource_action("resource_start"),
                Key::Char('d') => self.resource_action("resource_destroy"),
                _ => return false,
            }
            return true;
        }
        if self.help_open {
            match key {
                Key::Esc | Key::Char('q') | Key::Char('?') => self.help_open = false,
                Key::Down | Key::Char('j') => self.help_scroll += 1,
                Key::Up | Key::Char('k') => self.help_scroll = self.help_scroll.saturating_sub(1),
                Key::Char(' ') => self.help_scroll += 10,
                Key::Char('b') => self.help_scroll = self.help_scroll.saturating_sub(10),
                Key::Home => self.help_scroll = 0,
                Key::End => self.help_scroll = self.help_max,
                _ => return false,
            }
            self.help_scroll = self.help_scroll.min(self.help_max);
            return true;
        }
        if self.pending || !self.allowed { return false; }
        if self.confirmation.is_some() {
            match key {
                Key::Esc => self.activate(Intent::Cancel),
                Key::Enter => self.activate(Intent::Confirm),
                Key::Down => self.activate(Intent::TargetNext),
                Key::Up => self.activate(Intent::TargetPrev),
                _ => return false,
            }
            return true;
        }
        // Alt+q goes back to this tab from a lab tab, so the dashboard quits on its own key.
        // It asks first: one key must not close every lab tab. F10 is bound to Zellij's
        // Quit and still quits at once.
        if key == Key::Char('q') && !self.search {
            self.confirmation = Some(Request { action: "quit", catalog: "@quit".into(), lab: String::new(), target: None });
            return true;
        }
        if self.admin_view.is_some() { return self.admin_key(key); }
        if self.global_view { return self.global_key(key); }
        if self.search {
            match key {
                Key::Esc | Key::Enter => self.search = false,
                Key::Backspace => { self.query.pop(); self.cursor = 0; }
                Key::Char(c) if !c.is_control() && self.query.chars().count() < 128 => {
                    self.query.push(c); self.cursor = 0;
                }
                _ => return false,
            }
            return true;
        }
        let count = if self.catalog_view { self.data.as_ref().map_or(0, |d| d.catalogs.len()) } else { self.matches().len() };
        match key {
            Key::Up => self.cursor = self.cursor.saturating_sub(1),
            Key::Down => self.cursor = (self.cursor + 1).min(count.saturating_sub(1)),
            Key::Home => self.cursor = 0,
            Key::End => self.cursor = count.saturating_sub(1),
            Key::Enter if self.catalog_view => self.activate(Intent::Catalog(self.cursor)),
            Key::Enter => {
                let resume = self.selected_lab().is_some_and(|l|
                    self.data.as_ref().and_then(|d| d.resume_lab.as_deref()) == Some(l.id.as_str()));
                self.request(if resume { "resume" } else { "start" });
            }
            Key::Char('1') => self.activate(Intent::Catalogs),
            Key::Char('2') => self.activate(Intent::Labs),
            Key::Char('3') => self.activate(Intent::Global),
            Key::Char('4') => self.activate(Intent::Admin(AdminView::Settings)),
            Key::Char('5') => self.activate(Intent::Admin(AdminView::Logs)),
            Key::Char('6') => self.activate(Intent::Resources),
            Key::Char('/') => self.activate(Intent::Search),
            Key::Char('?') => self.activate(Intent::Help),
            Key::Char('f') => self.activate(Intent::Filter),
            Key::Char('R') => self.activate(Intent::Refresh),
            Key::Char('U') => self.activate(Intent::CheckUpdates),
            Key::Char('i') => self.request("install"),
            Key::Char('e') => self.request("install_external"),
            Key::Char('u') => self.request("update"),
            Key::Char('A') => self.request("update_all"),
            Key::Char('d') => self.request("remove"),
            Key::Char('a') => self.request("use"),
            Key::Char('m') => self.request("provider"),
            Key::Char('s') => self.request("start"),
            Key::Char('r') => self.request("resume"),
            Key::Char('x') => self.request("clean"),
            Key::Char('z') => self.request("reset"),
            Key::Char('v') => self.request("submit"),
            Key::Char('l') => self.request("login"),
            Key::Char('o') => self.request("logout"),
            Key::Char('p') => self.request("push"),
            _ => return false,
        }
        true
    }

    fn global_key(&mut self, key: Key) -> bool {
        if self.search {
            match key {
                Key::Esc | Key::Enter => self.search = false,
                Key::Backspace => { self.global_query.pop(); self.global_cursor = 0; }
                Key::Char(c) if !c.is_control() && self.global_query.chars().count() < 128 => {
                    self.global_query.push(c); self.global_cursor = 0;
                }
                _ => return false,
            }
            return true;
        }
        let count = self.global_matches().len();
        match key {
            Key::Up => self.global_cursor = self.global_cursor.saturating_sub(1),
            Key::Down => self.global_cursor = (self.global_cursor + 1).min(count.saturating_sub(1)),
            Key::Home => self.global_cursor = 0,
            Key::End => self.global_cursor = count.saturating_sub(1),
            Key::Enter => self.activate(Intent::GlobalHit(self.global_cursor)),
            Key::Char('/') => self.search = true,
            Key::Char('1') | Key::Esc => self.activate(Intent::Catalogs),
            Key::Char('2') => self.activate(Intent::Labs),
            Key::Char('4') => self.activate(Intent::Admin(AdminView::Settings)),
            Key::Char('5') => self.activate(Intent::Admin(AdminView::Logs)),
            Key::Char('6') => self.activate(Intent::Resources),
            Key::Char('R') => self.refresh(),
            _ => return false,
        }
        true
    }

    #[cfg(target_arch = "wasm32")]
    pub fn update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                self.refresh();
                self.arm_timer();
            }
            Event::PermissionRequestResult(PermissionStatus::Denied) => {
                self.allowed = false;
                self.notice = "Permission refusée / denied".into();
            }
            Event::TabUpdate(tabs) => {
                self.tab_ids = tabs.iter().map(|t| (t.name.clone(), t.tab_id)).collect();
                let names: Vec<String> = tabs.into_iter().map(|t| t.name).collect();
                if names == self.tab_names { return false; }
                self.tabs_changed(names);
            }
            Event::Timer(_) => {
                self.timer_armed = false;
                if self.should_refresh() { self.refresh_with("periodic"); }
                self.arm_timer();
            }
            Event::CommandPaneExited(pane, code, context) if context.get("dashboard").map(String::as_str) == Some("pane") => {
                // A pane that ended well has nothing left to show; a failure stays for reading.
                #[cfg(target_arch = "wasm32")]
                if code == Some(0) {
                    close_terminal_pane(pane);
                    if let Some(file) = context.get("layout_file").filter(|f| !f.is_empty()) { self.read_layout(file, context.get("tab").map_or("", String::as_str)); }
                }
                #[cfg(not(target_arch = "wasm32"))]
                let _ = pane;
                self.notice = format!("{} · {}", context.get("title").map_or("dsoxlab", String::as_str),
                    code.map_or("?".to_owned(), |c| format!("exit {c}")));
                self.refresh();
                // An action of the Resources window: show the new state of the machines.
                if self.resources_open { self.resources_doc = None; self.resources_failed = false; }
            }
            #[cfg(target_arch = "wasm32")]
            Event::RunCommandResult(code, stdout, _, context) if context.get("dashboard").map(String::as_str) == Some("layout") => {
                if code == Some(0) && stdout.len() < 256 * 1024 {
                    if let Ok(layout) = String::from_utf8(stdout) {
                        // A named tab, so that `s`/`r` find it again instead of opening a duplicate.
                        let tab = context.get("tab").map_or("", String::as_str);
                        let named = (!tab.is_empty()).then(|| layout_in_named_tab(&layout, tab)).flatten();
                        new_tabs_with_layout(named.as_deref().unwrap_or(&layout));
                        if named.is_some() { self.tab_opened(tab); }
                    }
                } else { self.notice = "Layout unavailable / Disposition indisponible".into(); }
                if let Some(file) = context.get("layout_file") {
                    run_command_with_env_variables_and_cwd(&["rm", "-rf", "--", file.trim_end_matches("/layout.kdl")],
                        BTreeMap::new(), self.root.clone().into(), BTreeMap::from([("dashboard".into(), "cleanup".into())]));
                }
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                let Some(kind) = context.get("dashboard") else { return false };
                if kind == "cleanup" { return false; }
                if kind == "busy" { self.receive_busy(code == Some(0), &stdout); return true; }
                self.pending = false;
                if code != Some(0) || stdout.len() > 8 * 1024 * 1024 {
                    self.notice = "Action failed / Action en échec".into();
                    if kind == "resources" { self.resources_failed = true; }
                } else if kind == "snapshot" || kind == "check-updates" || kind == "periodic" {
                    self.receive(&stdout);
                } else if kind == "resources" {
                    self.receive_resources(&stdout);
                } else if kind == "pane" {
                    self.open_pane(&stdout);
                } else if kind == "request" {
                    let valid = serde_json::from_slice::<serde_json::Value>(&stdout).ok()
                        .is_some_and(|v| v["schema"] == 1 && v["accepted"] == true);
                    if valid { quit_zellij(); }
                    else { self.notice = "Invalid handoff / Transfert invalide".into(); }
                }
                // The window opened while another command ran: probe now that it is done.
                if self.resources_open && self.resources_doc.is_none() && !self.resources_failed && kind != "resources" {
                    self.command("resources", &["resources".into()]);
                }
            }
            Event::Key(key) if key.key_modifiers.iter().all(|m| *m == KeyModifier::Shift) => {
                return self.key(crate::key_of(key.bare_key));
            }
            Event::Mouse(Mouse::LeftClick(row, col)) if self.resources_open => {
                match self.frame.click(row, col) {
                    Some(Control::CloseHelp) => self.resources_open = false,
                    Some(Control::Dashboard(i)) => {
                        if let Some(intent) = self.actions.get(i).cloned() { self.activate(intent); }
                    }
                    _ => return false,
                }
            }
            Event::Mouse(Mouse::ScrollUp(n)) if self.resources_open => self.resources_cursor = self.resources_cursor.saturating_sub(n.max(1)),
            Event::Mouse(Mouse::ScrollDown(n)) if self.resources_open => {
                let count = self.resource_items().len();
                self.resources_cursor = (self.resources_cursor + n.max(1)).min(count.saturating_sub(1));
            }
            Event::Mouse(Mouse::LeftClick(row, col)) if self.help_open => {
                if self.frame.click(row, col) != Some(Control::CloseHelp) { return false; }
                self.help_open = false;
            }
            Event::Mouse(Mouse::ScrollUp(n)) if self.help_open => self.help_scroll = self.help_scroll.saturating_sub(n.max(1) * 3),
            Event::Mouse(Mouse::ScrollDown(n)) if self.help_open => self.help_scroll = (self.help_scroll + n.max(1) * 3).min(self.help_max),
            Event::Mouse(Mouse::LeftClick(row, col)) => {
                if let Some(Control::Dashboard(i)) = self.frame.click(row, col) {
                    if let Some(intent) = self.actions.get(i).cloned() { self.activate(intent); }
                } else { return false; }
            }
            Event::Mouse(Mouse::ScrollUp(n)) if self.admin_view.is_some() => self.admin_cursor = self.admin_cursor.saturating_sub(n),
            Event::Mouse(Mouse::ScrollDown(n)) if self.admin_view.is_some() => self.admin_cursor = self.admin_cursor.saturating_add(n).min(self.admin_rows().saturating_sub(1)),
            Event::Mouse(Mouse::ScrollUp(n)) if self.global_view => self.global_cursor = self.global_cursor.saturating_sub(n),
            Event::Mouse(Mouse::ScrollDown(n)) if self.global_view => self.global_cursor = self.global_cursor.saturating_add(n).min(self.global_matches().len().saturating_sub(1)),
            Event::Mouse(Mouse::ScrollUp(n)) => self.cursor = self.cursor.saturating_sub(n),
            Event::Mouse(Mouse::ScrollDown(n)) => {
                let count = if self.catalog_view { self.data.as_ref().map_or(0, |d| d.catalogs.len()) } else { self.matches().len() };
                self.cursor = self.cursor.saturating_add(n).min(count.saturating_sub(1));
            }
            _ => return false,
        }
        true
    }

    fn receive(&mut self, bytes: &[u8]) {
        match serde_json::from_slice::<Snapshot>(bytes) {
            Ok(data) if data.schema == 1 => {
                self.selected = data.selected.clone();
                if let Some(checked) = data.remote_checked {
                    self.notice = if checked { "Références Git récupérées / Upstream fetched" } else { "Vérification distante échouée / Remote check failed" }.into();
                }
                self.data = Some(data);
                self.admin_cursor = self.admin_cursor.min(self.admin_rows().saturating_sub(1));
                if !self.catalog().is_some_and(|c| c.installed) { self.catalog_view = true; }
                self.cursor = if self.catalog_view {
                    self.data.as_ref().and_then(|d| d.catalogs.iter().position(|c| c.id == self.selected)).unwrap_or(0)
                } else {
                    let matches = self.matches();
                    let index = self.data.as_ref().and_then(|d| matches.iter().position(|i| d.labs[*i].id == self.focus_lab))
                        .or_else(|| (self.placed_catalog != self.selected).then(|| self.opening_lab_position()).flatten());
                    index.unwrap_or_else(|| self.cursor.min(matches.len().saturating_sub(1)))
                };
                if !self.catalog_view { self.placed_catalog = self.selected.clone(); }
                self.focus_lab.clear();
                let matches = self.global_matches();
                let index = self.global_focus.take().and_then(|(catalog, id)| self.data.as_ref().and_then(|d| matches.iter().position(|i| { let hit = &d.search_index[*i]; hit.catalog == catalog && hit.id == id })));
                self.global_cursor = index.unwrap_or_else(|| self.global_cursor.min(matches.len().saturating_sub(1)));
            }
            _ => { self.notice = "Invalid dashboard schema / Schéma invalide".into(); self.data = None; }
        }
    }

    fn button(actions: &mut Vec<Intent>, frame: &mut Frame, label: &str,
              action: Intent, style: Style, enabled: bool) {
        let i = actions.len();
        actions.push(action);
        frame.button(label, Control::Dashboard(i), style, enabled);
    }

    /// A key cap and its label, as in the wide layout's menus and the lab reader.
    /// `? Aide` at the right end of the band: the same button as on the lab header.
    fn help_button(frame: &mut Frame, actions: &mut Vec<Intent>, row: usize, fr: bool, version: &str) {
        let label = ui::translator(fr)("Aide", "Help");
        let control = Self::push(actions, Intent::Help);
        frame.band_end(row, version, "?", label, control);
    }

    fn act(actions: &mut Vec<Intent>, frame: &mut Frame, key: &str, label: &str,
           action: Intent, enabled: bool, primary: bool) {
        frame.action(key, label, Self::push(actions, action), enabled, primary);
    }

    fn compact_confirm(&self, frame: &mut Frame, actions: &mut Vec<Intent>, cols: usize) {
        let fr = self.fr();
        let tr = ui::translator(fr);
        let Some(req) = &self.confirmation else { return };
        for (text, style) in self.confirm_lines(req, fr) {
            frame.line(&ui::clip(&text, cols), style);
        }
        if req.action == "start" {
            if let Some(lab) = self.data.as_ref().and_then(|d| d.labs.iter().find(|l| l.id == req.lab)) {
                frame.line(&format!(" {} : {}", tr("Exécution", "Runtime"), lab.runtime), Style::Muted);
                if !lab.targets.is_empty() {
                    let label = req.target.and_then(|i| lab.targets.get(i))
                        .map(|t| format!("{} · {}", t.label, t.id))
                        .unwrap_or_else(|| tr("Choisir une cible", "Choose a target").into());
                    frame.line(&ui::clip(&label, cols), Style::H2);
                    if let Some(t) = req.target.and_then(|i| lab.targets.get(i)) {
                        frame.line(&ui::clip(&t.hosts.join(", "), cols), Style::Normal);
                    }
                    Self::act(actions, frame, "↑", tr("Précédente", "Previous"), Intent::TargetPrev, lab.targets.len() > 1, false);
                    Self::act(actions, frame, "↓", tr("Suivante", "Next"), Intent::TargetNext, lab.targets.len() > 1, false);
                    frame.end_buttons();
                }
            }
        }
        frame.newline();
        Self::act(actions, frame, tr("Entrée", "Enter"), tr("Confirmer", "Confirm"), Intent::Confirm, self.request_target(req).is_some(), true);
        Self::act(actions, frame, "Esc", tr("Annuler", "Cancel"), Intent::Cancel, true, false);
        frame.hint_bar(&hints::confirm(tr));
    }

    fn compact_catalogs(&self, frame: &mut Frame, actions: &mut Vec<Intent>, data: &Snapshot, rows: usize, cols: usize, ready: bool) {
        let fr = self.fr();
        let tr = ui::translator(fr);
        let catalog = self.focused_catalog();
            frame.line(tr(" Choisir un catalogue (↑↓ puis Entrée)", " Select a catalog (↑↓ then Enter)"), Style::H2);
            let known: Vec<&Progress> = data.catalogs.iter().filter_map(|c| c.progress.as_ref()).collect();
            let missing = data.catalogs.iter().filter(|c| c.installed && c.progress.is_none()).count();
            if !known.is_empty() {
                let totals = known.iter().fold(Progress::default(), |mut acc, p| {
                    acc.total += p.total; acc.passed += p.passed; acc.attempted += p.attempted;
                    acc.failed += p.failed; acc.unknown += p.unknown; acc
                });
                frame.line(&format!(" {} {}/{} · {} {} · {} {}", tr("Validés", "Passed"),
                    totals.passed, totals.total, tr("Tentés", "Attempted"), totals.attempted,
                    tr("À reprendre", "To redo"), totals.failed), Style::Normal);
                frame.gauge(totals.passed, totals.total);
            }
            if missing > 0 {
                frame.line(&format!(" {} {missing}", tr("Catalogues non mesurés :", "Unavailable catalogs:")), Style::Warn);
            }
            // Fixed room for actions, account and footer.
            let (start, count) = ui::window(rows.saturating_sub(frame.row() + 14), self.cursor);
            for (i, c) in data.catalogs.iter().enumerate().skip(start).take(count) {
                let state = if c.installed { if c.active { tr("actif", "active") } else { tr("installé", "installed") } }
                    else { tr("disponible", "available") };
                let progress = c.progress.as_ref().map(|p| format!(" {}/{}", p.passed, p.total)).unwrap_or_else(|| if c.installed { " ?".into() } else { String::new() });
                let dot = if c.installed { ("● ", if c.active { Style::Good } else { Style::Normal }) } else { ("○ ", Style::Muted) };
                let tail = format!(" {state}{progress}");
                let title_w = cols.saturating_sub(2 + 2 + UnicodeWidthStr::width(tail.as_str())).max(6);
                frame.item(&[(dot.0.to_owned(), dot.1), (padded(&c.title, title_w), Style::Normal), (tail, Style::Muted)],
                    Self::push(actions, Intent::Catalog(i)), i == self.cursor, ready);
            }
            if let Some(c) = catalog {
                frame.line(&ui::clip(&format!("{} {}", tr("Sélection :", "Selected:"), c.title), cols), Style::H3);
                if !c.description.is_empty() { frame.line(&ui::clip(&c.description, cols), Style::Muted); }
                if let Some(lab) = &c.active_lab {
                    frame.line(&ui::clip(&format!("{} {lab}", tr("Lab actif :", "Active lab:")), cols), Style::Warn);
                }
                if let Some(git) = &c.git {
                    frame.line(&ui::clip(&format!(" {} : {}", tr("Dernières refs Git locales", "Last fetched Git refs"), git.label(fr)), cols), Style::Muted);
                    frame.line(&ui::clip(&git.check_label(fr), cols), if git.check_ok == Some(false) { Style::Warn } else { Style::Muted });
                }
                Self::act(actions, frame, "U", tr("Vérifier", "Check"), Intent::CheckUpdates, ready && c.installed && c.managed, false);
                Self::act(actions, frame, "i", tr("Installer", "Install"), Intent::Request("install"), ready && !c.installed, true);
                Self::act(actions, frame, "u", tr("Mettre à jour", "Update"), Intent::Request("update"), ready && c.installed && c.managed && c.idle() && data.error.is_none(), false);
                Self::act(actions, frame, "a", tr("Activer", "Activate"), Intent::Request("use"), ready && c.installed && c.managed, false);
                if c.providers.len() > 1 {
                    Self::act(actions, frame, "m", tr("Provider", "Provider"), Intent::Request("provider"), ready && c.installed, c.provider_to_choose());
                }
                Self::act(actions, frame, "d", tr("Retirer", "Remove"), Intent::Request("remove"), ready && c.installed && c.managed && c.idle() && data.error.is_none(), false);
                frame.end_buttons();
            }
    }

    fn compact_labs(&self, frame: &mut Frame, actions: &mut Vec<Intent>, data: &Snapshot, rows: usize, cols: usize, ready: bool) {
        let fr = self.fr();
        let tr = ui::translator(fr);
        let catalog = self.catalog();
            let title = catalog.map(|c| c.title.as_str()).unwrap_or("");
            frame.line(&format!(" {title}"), Style::H1);
            let total = data.labs.len();
            let passed = data.labs.iter().filter(|l| l.state == "passed").count();
            let failed = data.labs.iter().filter(|l| l.state == "failed").count();
            let attempted = data.labs.iter().filter(|l| l.state != "new").count();
            if data.error.is_none() {
                frame.line(&format!(" {} {attempted}/{total} · {} {passed} · {} {failed}",
                    tr("Tentés", "Attempted"), tr("Validés", "Passed"), tr("À reprendre", "To redo")), Style::Normal);
                frame.gauge(passed as u64, total as u64);
            }
            let filter = match self.filter { 1 => tr("À faire", "New"), 2 => tr("À reprendre", "To redo"),
                3 => tr("Validés", "Passed"), 4 => "Challenges", _ => tr("Tous", "All") };
            Self::button(actions, frame, &format!(" / {}{}", self.query, if self.search { "▏" } else { "" }), Intent::Search, Style::Button, ready);
            Self::button(actions, frame, &format!("f {filter}"), Intent::Filter, Style::Button, ready);
            frame.end_buttons();
            let matches = self.matches();
            frame.line(&format!(" {} {} · {}", matches.len(), tr("labs", "labs"), tr("Titre / état / score", "Title / state / score")), Style::TableHead);
            let (start, count) = ui::window(rows.saturating_sub(frame.row() + 10), self.cursor);
            for (i, index) in matches.iter().enumerate().skip(start).take(count) {
                let l = &data.labs[*index];
                let state = match l.state.as_str() {
                    "passed" => "✓", "failed" => "✗", "new" => "○", _ => "?"
                };
                let score = l.best.as_ref().map(|s| format!("{}/{}", s.score, s.max)).unwrap_or_else(|| "—".into());
                let tone = match l.state.as_str() { "passed" => Style::Good, "failed" => Style::Bad, "new" => Style::Muted, _ => Style::Warn };
                let title_w = cols.saturating_sub(2 + 2 + 8 + 2).max(6);
                frame.item(&[(format!("{state} "), tone), (format!("{score:>8}  "), tone), (padded(&l.title, title_w), Style::Normal)],
                    Self::push(actions, Intent::Lab(i)), i == self.cursor, ready);
            }
            if let Some(l) = self.selected_lab() {
                let bloc = l.bloc.map_or(String::new(), |b| format!(" · B{b}"));
                frame.line(&format!(" {} / {}{} · {} · {}", l.section, l.level, bloc, l.kind, l.duration), Style::Muted);
                let can_start = data.active_lab.as_deref() != Some(l.id.as_str()) && data.error.is_none() && (l.runtime == "shell" || !l.targets.is_empty());
                let can_resume = data.resume_lab.as_deref() == Some(l.id.as_str());
                Self::act(actions, frame, "s", tr("Lancer", "Start"), Intent::Request("start"), ready && can_start, true);
                Self::act(actions, frame, "r", tr("Reprendre", "Resume"), Intent::Request("resume"), ready && can_resume, false);
                Self::act(actions, frame, "x", tr("Nettoyer", "Clean"), Intent::Request("clean"), ready && can_resume, false);
                Self::act(actions, frame, "z", tr("Remettre à zéro", "Reset"), Intent::Request("reset"), ready && can_resume, false);
                Self::act(actions, frame, "v", tr("Soumettre", "Submit"), Intent::Request("submit"), ready && can_resume, false);
                frame.end_buttons();
            }
    }

    pub fn build(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::themed(rows, cols, self.theme, None);
        if self.help_open {
            self.actions.clear();
            return crate::help_page(frame, rows, cols, self.theme, self.fr(), &mut self.help_scroll, &mut self.help_max);
        }
        if self.resources_open {
            return self.resources_page(frame, rows, cols);
        }
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        frame.brand_bar(tr("Votre espace de formation", "Your learning workspace"));
        if rows < 16 || cols < 32 {
            frame.line(tr(" Agrandir le terminal", " Enlarge the terminal"), Style::Warn);
            self.actions.clear();
            return frame;
        }
        let wide = rows >= WIDE_ROWS && cols >= WIDE_COLS
            && self.data.as_ref().is_some_and(|d| d.error.is_none());
        if wide && self.confirmation.is_some() { return self.build_wide_confirm(rows, cols); }
        if wide && self.global_view { return self.build_wide_global(rows, cols); }
        if wide { if let Some(view) = self.admin_view { return self.build_wide_admin(rows, cols, view); } }
        if self.global_view { return self.build_global(frame, rows, cols); }
        if self.confirmation.is_some() {
            self.compact_confirm(&mut frame, &mut actions, cols);
            self.actions = actions;
            return frame;
        }
        if let Some(view) = self.admin_view { return self.build_admin(frame, rows, cols, view); }
        if rows >= WIDE_ROWS && cols >= WIDE_COLS && self.data.as_ref().is_some_and(|d| d.error.is_none()) {
            return self.build_wide(rows, cols);
        }
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Catalogues", "1 Catalogs"), Intent::Catalogs, if self.catalog_view { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, "2 Labs", Intent::Labs, if !self.catalog_view { Style::Active } else { Style::Button }, ready && self.catalog().is_some_and(|c| c.installed));
        Self::button(&mut actions, &mut frame, tr("3 Recherche", "3 Search"), Intent::Global, Style::Button, ready);
        frame.end_buttons();
        Self::button(&mut actions, &mut frame, tr("4 Paramètres", "4 Settings"), Intent::Admin(AdminView::Settings), Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("5 Journaux", "5 Logs"), Intent::Admin(AdminView::Logs), Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("6 Ressources", "6 Resources"), Intent::Resources, Style::Button, self.allowed);
        frame.end_buttons();
        if let Some(data) = &self.data { Self::active_banner(&mut frame, data, fr); }
        if self.catalog_view {
            Self::act(&mut actions, &mut frame, "e", tr("Catalogue externe", "External catalogue"), Intent::Request("install_external"), ready, false);
            Self::act(&mut actions, &mut frame, "A", tr("Tout mettre à jour", "Update all"), Intent::Request("update_all"), ready && self.data.as_ref().is_some_and(|d| d.catalogs.iter().any(|c| c.installed && c.managed)), false);
            frame.end_buttons();
        }
        if self.pending {
            frame.line(tr(" Chargement…", " Loading…"), Style::Muted);
        } else if !self.allowed {
            frame.line(tr(" Autorisation nécessaire", " Permission required"), Style::Warn);
        } else if !self.notice.is_empty() {
            frame.line(&self.notice, Style::Muted);
        }
        if let Some(data) = &self.data {
            if data.error.is_some() {
                frame.line(tr(" Catalogue indisponible", " Catalog unavailable"), Style::Bad);
            }
            let catalog = self.catalog();
            if self.catalog_view {
                self.compact_catalogs(&mut frame, &mut actions, data, rows, cols, ready);
            } else {
                self.compact_labs(&mut frame, &mut actions, data, rows, cols, ready);
            }
            if frame.row() < rows.saturating_sub(2) {
                Self::account_state(&mut frame, &mut actions, data, fr, ready);
                let available = ready && data.account.state != "unavailable" && data.error.is_none();
                Self::act(&mut actions, &mut frame, "l", tr("Connexion", "Login"), Intent::Request("login"), available, false);
                Self::act(&mut actions, &mut frame, "p", tr("Envoyer", "Push"), Intent::Request("push"), available && matches!(data.account.state.as_str(), "local_session" | "expired"), false);
                Self::act(&mut actions, &mut frame, "o", tr("Déconnexion", "Logout"), Intent::Request("logout"), available && matches!(data.account.state.as_str(), "local_session" | "expired"), false);
                frame.end_buttons();
            }
        }
        frame.hint_bar(&hints::main(tr));
        self.actions = actions;
        frame
    }


    /// Two-panel layout: segmented header, tab bar, one summary gauge, then the
    /// list on the left and the details of the selection on the right. Same
    /// intents and hit regions as the stacked layout.
    fn build_wide(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::themed(rows, cols, self.theme, None);
        let mut actions: Vec<Intent> = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let ready = self.allowed && !self.pending;
        let Some(data) = self.data.as_ref() else { return frame; };
        let cat_ok = self.catalog().is_some_and(|c| c.installed);
        Self::chrome(&mut frame, &mut actions, (!self.self_url.is_empty()).then_some(self.version.as_str()), fr, ready, cat_ok,
            if self.catalog_view { Tab::Catalogs } else { Tab::Labs });
        Self::active_banner(&mut frame, data, fr);

        // Summary: the catalogues' totals, or the selected catalogue's labs.
        let (passed, total, attempted, failed) = if self.catalog_view {
            data.catalogs.iter().filter_map(|c| c.progress.as_ref()).fold((0, 0, 0, 0), |a, p| {
                (a.0 + p.passed, a.1 + p.total, a.2 + p.attempted, a.3 + p.failed)
            })
        } else {
            let n = |f: &dyn Fn(&Lab) -> bool| data.labs.iter().filter(|l| f(l)).count() as u64;
            (n(&|l| l.state == "passed"), data.labs.len() as u64, n(&|l| l.state != "new"), n(&|l| l.state == "failed"))
        };
        if self.pending || !self.allowed || !self.notice.is_empty() {
            self.status_line(&mut frame, fr);
        } else {
            frame.line(&format!(" {} {attempted}/{total}  ·  {} {passed}  ·  {} {failed}",
                tr("Tentés", "Attempted"), tr("Validés", "Passed"), tr("À reprendre", "To redo")), Style::Normal);
        }
        if total > 0 {
            frame.gauge_labeled(passed, total, &format!("{passed}/{total} · {} %", passed * 100 / total));
        } else { frame.newline(); }

        let y = frame.row();
        let h = rows.saturating_sub(y + 1);
        let lw = (cols * 11 / 20).clamp(40, cols.saturating_sub(34));
        let rw = cols - lw;
        let catalog = self.focused_catalog();
        let tw = rw.saturating_sub(4);

        if self.catalog_view {
            frame.panel(0, y, lw, h, &format!("{} · {}", tr("Catalogues", "Catalogs"), data.catalogs.len()), "", true);
            frame.region(y + 1, 2, lw - 2);
            let inner = lw.saturating_sub(4);
            let cat_w = inner.saturating_sub(23).max(8);
            frame.line(&padded(&format!("   {:<cat_w$} {:<11} {:>7}", tr("Catalogue", "Catalog"), tr("État", "State"), tr("Validés", "Passed")), inner), Style::TableHead);
            let (start, count) = ui::window(h.saturating_sub(5), self.cursor);
            for (i, c) in data.catalogs.iter().enumerate().skip(start).take(count) {
                let (state, dot) = if c.installed {
                    if c.active { (tr("actif", "active"), ("●", Style::Good)) } else { (tr("installé", "installed"), ("●", Style::Normal)) }
                } else { (tr("disponible", "available"), ("○", Style::Muted)) };
                let progress = c.progress.as_ref().map(|p| format!("{}/{}", p.passed, p.total))
                    .unwrap_or_else(|| if c.installed { "?".into() } else { String::new() });
                let title_w = cat_w;
                frame.item(&[
                    (format!("{} ", dot.0), dot.1),
                    (format!(" {} ", padded(&c.title, title_w)), Style::Normal),
                    (format!("{:<11} ", state), Style::Muted),
                    (format!("{progress:>7}"), Style::Normal),
                ], Self::push(&mut actions, Intent::Catalog(i)), i == self.cursor, ready);
            }
            frame.region(y + h - 3, 2, lw - 2);
            frame.hline(1, y + h - 4, lw.saturating_sub(2));
            frame.key_item("e", tr("Ajouter un catalogue externe", "Add an external catalogue"), Self::push(&mut actions, Intent::Request("install_external")), ready, false);
            frame.key_item("A", tr("Tout mettre à jour", "Update all"), Self::push(&mut actions, Intent::Request("update_all")), ready && data.catalogs.iter().any(|c| c.installed && c.managed), false);

            frame.panel(lw, y, rw, h, tr("Détails", "Details"), "", false);
            frame.region(y + 1, lw + 2, cols - 2);
            if let Some(c) = catalog {
                frame.line(&ui::clip(&c.title, tw), Style::H1);
                let state = if c.installed { if c.active { tr("actif", "active") } else { tr("installé", "installed") } } else { tr("disponible", "available") };
                frame.line(&format!("{state}{}", c.progress.as_ref().map(|p| format!(" · {} {}/{}", tr("validés", "passed"), p.passed, p.total)).unwrap_or_default()), Style::Muted);
                if let Some(lab) = &c.active_lab {
                    frame.line(&ui::clip(&format!("{} {lab}", tr("Lab actif :", "Active lab:")), tw), Style::Warn);
                }
                frame.newline();
                if !c.description.trim().is_empty() {
                    for part in crate::markdown::wrap_plain(&c.description, tw).into_iter().take(4) { frame.line(&part, Style::Normal); }
                }
                if !c.repository.is_empty() { frame.line(&ui::clip(&c.repository, tw), Style::Muted); }
                if let Some(git) = &c.git {
                    if !c.description.trim().is_empty() || !c.repository.is_empty() { frame.newline(); }
                    frame.line(&ui::clip(&format!("Git : {}", git.label(fr)), tw), Style::Muted);
                    frame.line(&ui::clip(&git.check_label(fr), tw), if git.check_ok == Some(false) { Style::Warn } else { Style::Muted });
                }
                if c.providers.len() > 1 {
                    // #480: which provider the labs of this catalogue will run on.
                    let label = if c.provider.is_empty() { tr("à choisir (m)", "to choose (m)").to_owned() } else { c.provider.clone() };
                    frame.line(&ui::clip(&format!("Provider : {label}"), tw), if c.provider.is_empty() { Style::Warn } else { Style::Muted });
                }
                frame.newline();
                let managed = c.installed && c.managed;
                frame.key_item("i", tr("Installer", "Install"), Self::push(&mut actions, Intent::Request("install")), ready && !c.installed, !c.installed);
                frame.key_item("a", tr("Activer", "Activate"), Self::push(&mut actions, Intent::Request("use")), ready && managed, false);
                if c.providers.len() > 1 {
                    frame.key_item("m", tr("Choisir le provider", "Choose the provider"), Self::push(&mut actions, Intent::Request("provider")), ready && c.installed, c.provider_to_choose());
                }
                frame.key_item("U", tr("Vérifier les mises à jour", "Check for updates"), Self::push(&mut actions, Intent::CheckUpdates), ready && managed, false);
                frame.key_item("u", tr("Mettre à jour", "Update"), Self::push(&mut actions, Intent::Request("update")), ready && managed && c.idle(), false);
                frame.key_item("d", tr("Retirer", "Remove"), Self::push(&mut actions, Intent::Request("remove")), ready && managed && c.idle(), false);
            }
        } else {
            let matches = self.matches();
            let filter = match self.filter { 1 => tr("À faire", "New"), 2 => tr("À reprendre", "To redo"),
                3 => tr("Validés", "Passed"), 4 => "Challenges", _ => tr("Tous", "All") };
            let position = if matches.is_empty() { String::new() } else { format!("{}/{}", self.cursor.min(matches.len() - 1) + 1, matches.len()) };
            frame.panel(0, y, lw, h, &format!("Labs · {}", matches.len()), &position, true);
            frame.region(y + 1, 2, lw - 2);
            frame.tab(&format!("/ {}{}", if self.query.is_empty() { tr("rechercher", "search") } else { self.query.as_str() }, if self.search { "▏" } else { "" }), Self::push(&mut actions, Intent::Search), self.search, ready);
            frame.tab(&format!("f {filter}"), Self::push(&mut actions, Intent::Filter), self.filter != 0, ready);
            frame.end_buttons();
            let inner = lw.saturating_sub(4);
            let level_w = matches.iter().map(|i| UnicodeWidthStr::width(data.labs[*i].level.as_str())).max().unwrap_or(3).clamp(3, 6);
            let title_w = inner.saturating_sub(19 + level_w).max(10);
            frame.line(&padded(&format!("  {:>8}  {:<title_w$} {:<level_w$} {:>5}", "Score", tr("Titre", "Title"), tr("Niv", "Lvl"), tr("Durée", "Time")), inner), Style::TableHead);
            let (start, count) = ui::window(h.saturating_sub(5), self.cursor);
            for (i, index) in matches.iter().enumerate().skip(start).take(count) {
                let l = &data.labs[*index];
                let (mark, tone) = match l.state.as_str() {
                    "passed" => ("✓", Style::Good), "failed" => ("✗", Style::Bad), "new" => ("○", Style::Muted), _ => ("?", Style::Warn),
                };
                let running = data.active_lab.as_deref() == Some(l.id.as_str());
                // `►`, not `▶`: the latter has an emoji form that some terminals draw two
                // cells wide, which pushed the whole row of the running lab one column right.
                let (mark, tone) = if running { ("►", Style::Warn) } else { (mark, tone) };
                let score = l.best.as_ref().map(|s| format!("{}/{}", s.score, s.max)).unwrap_or_else(|| "—".into());
                frame.item(&[
                    (format!("{mark} "), tone),
                    (format!("{score:>8}  "), tone),
                    (format!("{} ", padded(&l.title, title_w)), if running { Style::Strong } else { Style::Normal }),
                    (format!("{} ", padded(&short_level(&l.level, level_w), level_w)), Style::Muted),
                    (format!("{:>5}", l.duration), Style::Muted),
                ], Self::push(&mut actions, Intent::Lab(i)), i == self.cursor, ready);
            }
            if matches.is_empty() { frame.line(tr("Aucun lab ne correspond.", "No lab matches."), Style::Muted); }

            frame.panel(lw, y, rw, h, tr("Détails", "Details"), "", false);
            frame.region(y + 1, lw + 2, cols - 2);
            if let Some(l) = self.selected_lab() {
                for part in crate::markdown::wrap_plain(&l.title, tw).into_iter().take(2) { frame.line(&part, Style::H1); }
                let bloc = l.bloc.map_or(String::new(), |b| format!(" · B{b}"));
                frame.line(&ui::clip(&format!("{} / {}{} · {} · {}", l.section, l.level, bloc, l.kind, l.duration), tw), Style::Muted);
                frame.newline();
                let best = l.best.as_ref().map(|s| format!(" · {}/{}", s.score, s.max)).unwrap_or_default();
                let (text, style) = match l.state.as_str() {
                    "passed" => (format!("✓ {}{best}", tr("Validé", "Passed")), Style::Good),
                    "failed" => (format!("✗ {}{best}", tr("À reprendre", "To redo")), Style::Bad),
                    "new" => (format!("○ {}", tr("À faire", "To do")), Style::Normal),
                    _ => (format!("? {}", tr("État inconnu", "Unknown state")), Style::Warn),
                };
                frame.line(&text, style);
                if let Some(s) = &l.best { frame.gauge_labeled(s.score, s.max.max(1), &format!("{}/{}", s.score, s.max)); frame.region(frame.row(), lw + 2, cols - 2); }
                if !l.skills.is_empty() {
                    for part in crate::markdown::wrap_plain(&format!("{} : {}", tr("Compétences", "Skills"), l.skills.join(", ")), tw).into_iter().take(2) {
                        frame.line(&part, Style::Normal);
                    }
                }
                if !l.guide_url.is_empty() {
                    // The end of the address is what tells guides apart: shorten the middle, copy the whole on click.
                    let copy = tr("(clic : copier)", "(click: copy)");
                    let room = tw.saturating_sub(UnicodeWidthStr::width("Guide :  ") + 2 + UnicodeWidthStr::width(copy) + 1);
                    let label = format!("{} : {}", tr("Guide", "Guide"), short_url(&l.guide_url, room));
                    frame.button(&label, Self::push(&mut actions, Intent::CopyGuide), Style::Note, ready);
                    frame.span(copy, Style::Muted);
                    frame.end_buttons();
                }
                let target = if l.targets.is_empty() { String::new() } else { format!(" · {} {}", l.targets.len(), tr("cible(s)", "target(s)")) };
                frame.line(&ui::clip(&format!("{} : {}{target}", tr("Exécution", "Runtime"), l.runtime), tw), Style::Muted);
                frame.newline();
                let can_start = data.active_lab.as_deref() != Some(l.id.as_str()) && data.error.is_none() && (l.runtime == "shell" || !l.targets.is_empty());
                let can_resume = data.resume_lab.as_deref() == Some(l.id.as_str());
                frame.key_item("s", tr("Lancer le lab", "Start the lab"), Self::push(&mut actions, Intent::Request("start")), ready && can_start, true);
                frame.key_item("r", tr("Reprendre", "Resume"), Self::push(&mut actions, Intent::Request("resume")), ready && can_resume, false);
                frame.key_item("x", tr("Nettoyer", "Clean"), Self::push(&mut actions, Intent::Request("clean")), ready && can_resume, false);
                frame.key_item("z", tr("Remettre à zéro", "Reset"), Self::push(&mut actions, Intent::Request("reset")), ready && can_resume, false);
                frame.key_item("v", tr("Soumettre", "Submit"), Self::push(&mut actions, Intent::Request("submit")), ready && can_resume, false);
            }
        }

        // The account block sits at the bottom of the right panel.
        let top = y + h.saturating_sub(8);
        if top > frame.row() + 1 {
            frame.hline(lw + 1, top, rw.saturating_sub(2));
            frame.region(top + 1, lw + 2, cols - 2);
            frame.line(tr("Compte", "Account"), Style::H3);
            Self::account_state(&mut frame, &mut actions, data, fr, ready);
            if data.account.state == "unavailable" {
                frame.line(&ui::clip(tr("Ce catalogue ne déclare aucun portail.", "This catalogue declares no portal."), tw), Style::Warn);
            }
            if !data.account.last_sync.is_empty() {
                frame.line(&ui::clip(&format!("{} : {}", tr("Dernier envoi", "Last send"), data.account.last_sync), tw), Style::Muted);
            }
            let available = ready && data.account.state != "unavailable";
            let session = matches!(data.account.state.as_str(), "local_session" | "expired");
            frame.key_item("l", tr("Se connecter", "Log in"), Self::push(&mut actions, Intent::Request("login")), available, false);
            frame.key_item("p", tr("Envoyer mes résultats", "Push my results"), Self::push(&mut actions, Intent::Request("push")), available && session, false);
            frame.key_item("o", tr("Se déconnecter", "Log out"), Self::push(&mut actions, Intent::Request("logout")), available && session, false);
        }
        frame.full_width();
        frame.hint_bar(&hints::main(tr));
        self.actions = actions;
        frame
    }

    /// The account badge on its own line; a click on a red or orange one logs in.
    fn account_state(frame: &mut Frame, actions: &mut Vec<Intent>, data: &Snapshot, fr: bool, ready: bool) {
        match account_badge(fr, &data.account.state) {
            // Connected: nothing to do, so a badge and not a button.
            Some((label, Style::BadgeOk)) => frame.span(&format!(" {label} "), Style::BadgeOk),
            Some((label, style)) => {
                let available = ready && data.error.is_none();
                frame.button(label, Self::push(actions, Intent::Request("login")), style, available);
            }
            None => frame.span(account_label(fr, &data.account.state), Style::Muted),
        }
        frame.end_buttons();
    }

    fn push(actions: &mut Vec<Intent>, intent: Intent) -> Control {
        actions.push(intent);
        Control::Dashboard(actions.len() - 1)
    }

    /// Segmented header and tab bar shared by every wide screen (rows 0 and 1).
    fn chrome(frame: &mut Frame, actions: &mut Vec<Intent>, help: Option<&str>, fr: bool,
              ready: bool, cat_ok: bool, active: Tab) {
        let cols = frame.width();
        let tr = ui::translator(fr);
        // Official icon on the left when there is room: it spans five rows,
        // the title sits on its second row and the tabs on its third.
        let logo = frame.height() >= 26 && cols >= 70;
        let (title_row, tabs_row) = if logo { (1, 2) } else { (0, 1) };
        let icon = |frame: &mut Frame, i: usize| {
            if logo { frame.span(crate::brand::ICON[i], Style::H2); }
        };
        let offset = if logo { crate::brand::ICON[0].chars().count() } else { 0 };
        if logo {
            icon(frame, 0);
            frame.newline();
            icon(frame, 1);
        }
        // The same band as the stacked layout and the lab reader, beside the logo when it shows.
        frame.region(title_row, offset, cols);
        frame.brand_bar(tr("Votre espace de formation", "Your learning workspace"));
        if let Some(version) = help { Self::help_button(frame, actions, title_row, fr, version); }
        if logo { frame.region(tabs_row, 0, cols); icon(frame, 2); }
        frame.region(tabs_row, offset, cols);
        frame.tab(tr("1 Catalogues", "1 Catalogs"), Self::push(actions, Intent::Catalogs), active == Tab::Catalogs, ready);
        frame.tab("2 Labs", Self::push(actions, Intent::Labs), active == Tab::Labs, ready && cat_ok);
        frame.tab(tr("3 Recherche", "3 Search"), Self::push(actions, Intent::Global), active == Tab::Search, ready);
        frame.tab(tr("4 Paramètres", "4 Settings"), Self::push(actions, Intent::Admin(AdminView::Settings)), active == Tab::Settings, ready);
        frame.tab(tr("5 Journaux", "5 Logs"), Self::push(actions, Intent::Admin(AdminView::Logs)), active == Tab::Logs, ready);
        frame.tab(tr("6 Ressources", "6 Resources"), Self::push(actions, Intent::Resources), false, true);
        if logo { frame.full_width(); }
        frame.end_buttons();
        if logo {
            for i in 3..crate::brand::ICON.len() { icon(frame, i); frame.newline(); }
        }
    }

    /// The active environment is the one thing to see first: a full-width band under the tabs.
    fn active_banner(frame: &mut Frame, data: &Snapshot, fr: bool) {
        let Some(active) = &data.active_lab else { return };
        let title = data.labs.iter().find(|l| &l.id == active).map_or(active.as_str(), |l| l.title.as_str());
        let cols = frame.width();
        frame.region(frame.row(), 0, cols);
        let label = if fr { " ► LAB ACTIF " } else { " ► ACTIVE LAB " };
        frame.span(label, Style::Active);
        // The band only names the active lab (#499). Resume and Clean act on the
        // selected lab, so their keys live in the details and the key bar, never here.
        let room = cols.saturating_sub(UnicodeWidthStr::width(label) + 1);
        frame.span(&format!(" {}", ui::clip(title, room)), Style::Strong);
        frame.full_width();
        frame.newline();
    }

    /// Notice line under the tabs: loading, missing permission or the last message.
    fn status_line(&self, frame: &mut Frame, fr: bool) {
        let tr = ui::translator(fr);
        if self.pending {
            frame.line(tr(" Chargement…", " Loading…"), Style::Muted);
        } else if !self.allowed {
            frame.line(tr(" Autorisation nécessaire", " Permission required"), Style::Warn);
        } else if !self.notice.is_empty() {
            frame.line(&format!(" {}", self.notice), Style::Muted);
        } else {
            frame.newline();
        }
    }

    /// What is about to run, in the words of the menus: the action, then the title of
    /// its lab or catalogue. An identifier shows only when nothing better is known.
    fn request_summary(&self, req: &Request, fr: bool) -> String {
        let data = self.data.as_ref();
        let catalog = data.and_then(|d| d.catalogs.iter().find(|c| c.id == req.catalog))
            .map_or(req.catalog.as_str(), |c| c.title.as_str());
        let subject = if matches!(req.action, "start" | "resume" | "clean" | "reset" | "submit") {
            data.and_then(|d| d.labs.iter().find(|l| l.id == req.lab)).map_or(req.lab.as_str(), |l| l.title.as_str())
        } else if req.lab.is_empty() { catalog } else { req.lab.as_str() };
        let mut parts = vec![action_label(fr, req.action).to_owned()];
        if !subject.is_empty() { parts.push(subject.to_owned()); }
        if subject != catalog && !catalog.is_empty() && matches!(req.action, "start" | "resume" | "clean" | "reset" | "submit") {
            parts.push(catalog.to_owned());
        }
        parts.join(" · ")
    }

    /// The warning and context lines of the pending confirmation, shared by both layouts.
    fn confirm_lines(&self, req: &Request, fr: bool) -> Vec<(String, Style)> {
        let tr = ui::translator(fr);
        let mut out: Vec<(String, Style)> = vec![
            (tr(" Confirmer l'action", " Confirm action").into(), Style::H1),
            (format!(" {}", self.request_summary(req, fr)), Style::Normal),
        ];
        if let Some(c) = self.data.as_ref().and_then(|d| d.catalogs.iter().find(|c| c.id == req.catalog)) {
            out.push((c.repository.clone(), Style::Muted));
            if matches!(req.action, "login" | "logout" | "push") {
                if let Some(d) = &self.data { out.push((d.account.portal.clone(), Style::Note)); }
            }
        }
        let warn = |text: &'static str, en: &'static str| (if fr { text } else { en }.to_owned(), Style::Warn);
        match req.action {
            "remove" | "clean" => out.push(warn(" Attention : le travail local peut être supprimé.", " Warning: local work may be removed.")),
            "submit" => out.push(warn(" Les tests sont rejoués, et cette soumission est enregistrée telle quelle.",
                " The tests run again, and this submission is recorded as it stands.")),
            "reset" => out.push(warn(" Attention : le travail local est supprimé, et le lab repart de zéro.",
                " Warning: local work is removed, and the lab starts again from scratch.")),
            "install" | "install_external" => out.push(warn(" Installez uniquement un catalogue de confiance.", " Install only a trusted catalog.")),
            "show_log" => out.push(warn(" Trace locale potentiellement sensible. Ne pas partager sans relecture.", " Potentially sensitive local trace. Review before sharing.")),
            "update_all" => out.push(warn(" Tous les catalogues gérés, sauf les labs actifs.", " All managed catalogues except active labs.")),
            "quit" => {
                for b in &self.busy {
                    out.push((if fr { format!(" {} tourne encore dans le lab {} : ce qu'il n'a pas enregistré sera perdu.", b.program, b.lab) }
                        else { format!(" {} is still running in the lab {}: what it has not saved will be lost.", b.program, b.lab) }, Style::Warn));
                }
                out.push(warn(" Les onglets de lab se ferment. Les machines des labs restent allumées.",
                " The lab tabs close. The lab machines keep running."));
            }
            "resource_destroy" => out.push(warn(" Attention : la ressource et ses disques sont supprimés, sans retour possible.",
                " Warning: the resource and its disks are removed, with no way back.")),
            _ => {}
        }
        let info = |text: &'static str, en: &'static str| (if fr { text } else { en }.to_owned(), Style::Normal);
        match req.action {
            "install_external" => out.push(info(" Vous saisirez l’URL HTTPS dans le terminal hôte.", " Enter the HTTPS URL in the host terminal.")),
            "config_edit" if self.setting_choices(&req.lab).is_empty() =>
                out.push(info(" Saisissez la nouvelle valeur dans le terminal hôte.", " Enter the new value in the host terminal.")),
            "provider" => {
                let value = self.request_target(req).unwrap_or_default();
                out.push((format!(" Provider : ‹ {value} ›"), Style::H2));
                out.push(info(" ↑ ↓ pour choisir, Entrée pour appliquer.", " ↑ ↓ to choose, Enter to apply."));
            }
            "config_edit" => {
                let value = self.request_target(req).unwrap_or_default();
                out.push((format!(" {} : ‹ {value} ›", tr("Nouvelle valeur", "New value")), Style::H2));
                out.push(info(" ↑ ↓ pour choisir, Entrée pour appliquer.", " ↑ ↓ to choose, Enter to apply."));
            }
            _ => {}
        }
        if self.panes && PANE_ACTIONS.contains(&req.action) {
            let tab = matches!(req.action, "start" | "resume");
            out.push((if tab { tr(" Le lab s'ouvre dans un nouvel onglet de cette session (Alt+q : retour ici).", " The lab opens in a new tab of this session (Alt+q: back here).") }
                else { tr(" La commande s'ouvre dans un panneau à côté de l'espace de formation.", " The command opens in a pane next to the learning workspace.") }.into(), Style::Muted));
        }
        out
    }

    /// Confirmation as a centred panel; the choice stays a key cap menu.
    fn build_wide_confirm(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::themed(rows, cols, self.theme, None);
        let mut actions: Vec<Intent> = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let Some(data) = self.data.as_ref() else { return frame; };
        let Some(req) = self.confirmation.as_ref() else { return frame; };
        let cat_ok = self.catalog().is_some_and(|c| c.installed);
        Self::chrome(&mut frame, &mut actions, (!self.self_url.is_empty()).then_some(self.version.as_str()), fr, false, cat_ok,
            if self.catalog_view { Tab::Catalogs } else { Tab::Labs });
        frame.newline();
        let w = (cols.saturating_sub(8)).min(84);
        let x = (cols - w) / 2;
        let y = frame.row() + 1;
        let h = rows.saturating_sub(y + 2).min(if req.action == "start" { 14 } else { 10 });
        let danger = matches!(req.action, "remove" | "clean" | "reset");
        frame.full_width();
        frame.panel(x, y, w, h, tr("Confirmer", "Confirm"), "", true);
        frame.region(y + 1, x + 2, x + w - 2);
        let tw = w.saturating_sub(4);
        for (i, (text, style)) in self.confirm_lines(req, fr).into_iter().enumerate().skip(1) {
            if i == 1 { frame.line(&ui::clip(text.trim(), tw), if danger { Style::Warn } else { Style::H1 }); continue; }
            for part in crate::markdown::wrap_plain(text.trim(), tw) { frame.line(&part, style); }
        }
        if req.action == "start" {
            if let Some(lab) = data.labs.iter().find(|l| l.id == req.lab) {
                frame.newline();
                frame.line(&ui::clip(&format!("{} : {}", tr("Exécution", "Runtime"), lab.runtime), tw), Style::Muted);
                if !lab.targets.is_empty() {
                    let label = req.target.and_then(|i| lab.targets.get(i))
                        .map(|t| format!("{} · {}", t.label, t.id))
                        .unwrap_or_else(|| tr("Choisir une cible", "Choose a target").into());
                    frame.line(&ui::clip(&label, tw), Style::H2);
                    if let Some(t) = req.target.and_then(|i| lab.targets.get(i)) {
                        frame.line(&ui::clip(&t.hosts.join(", "), tw), Style::Normal);
                    }
                    let several = lab.targets.len() > 1;
                    frame.key_item("↑", tr("Cible précédente", "Previous target"), Self::push(&mut actions, Intent::TargetPrev), several, false);
                    frame.key_item("↓", tr("Cible suivante", "Next target"), Self::push(&mut actions, Intent::TargetNext), several, false);
                }
            }
        }
        frame.newline();
        let can = self.request_target(req).is_some();
        frame.key_item(tr("Entrée", "Enter"), tr("Confirmer", "Confirm"), Self::push(&mut actions, Intent::Confirm), can, !danger);
        frame.key_item("Esc", tr("Annuler", "Cancel"), Self::push(&mut actions, Intent::Cancel), true, danger);
        frame.full_width();
        frame.hint_bar(&hints::confirm(tr));
        self.actions = actions;
        frame
    }

    fn build_wide_admin(&mut self, rows: usize, cols: usize, view: AdminView) -> Frame {
        let mut frame = Frame::themed(rows, cols, self.theme, None);
        let mut actions: Vec<Intent> = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let ready = self.allowed && !self.pending;
        let Some(data) = self.data.as_ref() else { return frame; };
        let cat_ok = self.catalog().is_some_and(|c| c.installed);
        Self::chrome(&mut frame, &mut actions, (!self.self_url.is_empty()).then_some(self.version.as_str()), fr, ready, cat_ok,
            if view == AdminView::Settings { Tab::Settings } else { Tab::Logs });
        self.status_line(&mut frame, fr);
        frame.full_width();
        let y = frame.row();
        let h = rows.saturating_sub(y + 1);
        let lw = (cols * 11 / 20).clamp(40, cols.saturating_sub(34));
        let rw = cols - lw;
        let tw = rw.saturating_sub(4);
        let inner = lw.saturating_sub(4);
        let (start, count) = ui::window(h.saturating_sub(4), self.admin_cursor);

        if view == AdminView::Settings {
            let settings = data.admin.settings.as_ref();
            let n = settings.map_or(0, Vec::len);
            frame.panel(0, y, lw, h, &format!("{} · {n}", tr("Paramètres", "Settings")), if n == 0 { "" } else { "↑↓" }, true);
            frame.region(y + 1, 2, lw - 2);
            let key_w = (inner / 2).max(10);
            frame.line(&padded(&format!("  {:<key_w$} {}", tr("Clé", "Key"), tr("Valeur · origine", "Value · source")), inner), Style::TableHead);
            if let Some(list) = settings {
                for (i, row) in list.iter().enumerate().skip(start).take(count) {
                    let value = row.value.as_str().map(str::to_owned).unwrap_or_else(|| row.value.to_string());
                    frame.item(&[
                        (format!("{} ", if row.source == "default" { "○" } else { "●" }), if row.source == "default" { Style::Muted } else { Style::Good }),
                        (format!("{} ", padded(&row.key, key_w)), Style::Normal),
                        (format!("{value} "), Style::Strong),
                        (format!("[{}]", row.source), Style::Muted),
                    ], Self::push(&mut actions, Intent::AdminRow(i)), i == self.admin_cursor, ready);
                }
            } else {
                frame.line(tr("Service de configuration indisponible", "Preference service unavailable"), Style::Warn);
            }
            frame.panel(lw, y, rw, h, tr("Détails", "Details"), "", false);
            frame.region(y + 1, lw + 2, cols - 2);
            if let Some(row) = settings.and_then(|l| l.get(self.admin_cursor)) {
                frame.line(&ui::clip(&row.key, tw), Style::H1);
                let value = row.value.as_str().map(str::to_owned).unwrap_or_else(|| row.value.to_string());
                frame.line(&ui::clip(&format!("{} : {value}", tr("Valeur", "Value")), tw), Style::Strong);
                frame.line(&ui::clip(&format!("{} : {}", tr("Origine", "Source"), row.source), tw), Style::Muted);
                frame.line(&ui::clip(&format!("{} : {}", tr("Variable d'environnement", "Environment variable"), row.environment), tw), Style::Muted);
                frame.newline();
                frame.key_item(tr("Entrée", "Enter"), tr("Modifier la valeur", "Edit the value"), Self::push(&mut actions, Intent::AdminAction("config_edit")), ready && n > 0, true);
                frame.key_item("x", tr("Revenir à la valeur par défaut", "Reset to default"), Self::push(&mut actions, Intent::AdminAction("config_reset")), ready && n > 0, false);
            }
        } else {
            let traces = data.admin.traces.as_ref();
            let n = traces.map_or(0, Vec::len);
            frame.panel(0, y, lw, h, &format!("{} · {n}", tr("Traces Ansible locales", "Local Ansible traces")), if n == 0 { "" } else { "↑↓" }, true);
            frame.region(y + 1, 2, lw - 2);
            let id_w = inner.saturating_sub(2 + 20 + 1 + 9).max(8);
            frame.line(&padded(&format!("  {:<20} {:>8} {}", tr("Date (UTC)", "Date (UTC)"), tr("Taille", "Size"), tr("Identifiant", "Identifier")), inner), Style::TableHead);
            if let Some(list) = traces {
                for (i, row) in list.iter().enumerate().skip(start).take(count) {
                    frame.item(&[
                        ("▪ ".to_owned(), Style::Muted),
                        (format!("{:<20} ", row.modified), Style::Normal),
                        (format!("{:>8} ", format!("{} o", row.size)), Style::Muted),
                        (padded(&row.id, id_w), Style::Normal),
                    ], Self::push(&mut actions, Intent::AdminRow(i)), i == self.admin_cursor, ready);
                }
                if list.is_empty() { frame.line(tr("Aucune trace conservée.", "No retained traces."), Style::Muted); }
            } else {
                frame.line(tr("Service de journaux indisponible", "Log service unavailable"), Style::Warn);
            }
            frame.panel(lw, y, rw, h, tr("Détails", "Details"), "", false);
            frame.region(y + 1, lw + 2, cols - 2);
            if let Some(row) = traces.and_then(|l| l.get(self.admin_cursor)) {
                frame.line(&ui::clip(&row.id, tw), Style::H1);
                frame.line(&ui::clip(&format!("{} · {} o", row.modified, row.size), tw), Style::Muted);
                frame.newline();
                frame.line(tr("Trace locale, potentiellement sensible :", "Local trace, possibly sensitive:"), Style::Warn);
                frame.line(tr("relisez-la avant de la partager.", "review it before sharing."), Style::Warn);
                frame.newline();
            }
            frame.key_item(tr("Entrée", "Enter"), tr("Lire la trace", "Read the trace"), Self::push(&mut actions, Intent::AdminAction("show_log")), ready && n > 0, true);
            frame.key_item("d", tr("Diagnostic de l'installation", "Run the installation check"), Self::push(&mut actions, Intent::AdminAction("doctor")), ready, false);
            frame.key_item("b", tr("Rapport de support", "Support report"), Self::push(&mut actions, Intent::AdminAction("support")), ready, false);
        }
        frame.full_width();
        frame.hint_bar(&hints::admin(tr));
        self.actions = actions;
        frame
    }

    /// Global search: results on the left, the selected lab on the right.
    fn build_wide_global(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::themed(rows, cols, self.theme, None);
        let mut actions: Vec<Intent> = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let ready = self.allowed && !self.pending;
        let Some(data) = self.data.as_ref() else { return frame; };
        let cat_ok = self.catalog().is_some_and(|c| c.installed);
        Self::chrome(&mut frame, &mut actions, (!self.self_url.is_empty()).then_some(self.version.as_str()), fr, ready, cat_ok, Tab::Search);
        self.status_line(&mut frame, fr);
        frame.full_width();
        let y = frame.row();
        let h = rows.saturating_sub(y + 1);
        let lw = (cols * 11 / 20).clamp(40, cols.saturating_sub(34));
        let rw = cols - lw;
        let tw = rw.saturating_sub(4);
        let inner = lw.saturating_sub(4);
        let matches = self.global_matches();
        let position = if matches.is_empty() { String::new() } else { format!("{}/{}", self.global_cursor.min(matches.len() - 1) + 1, matches.len()) };
        frame.panel(0, y, lw, h, &format!("{} · {}", tr("Résultats", "Results"), matches.len()), &position, true);
        frame.region(y + 1, 2, lw - 2);
        frame.tab(&format!("/ {}{}", if self.global_query.is_empty() { tr("rechercher dans les catalogues installés", "search the installed catalogues") } else { self.global_query.as_str() }, if self.search { "▏" } else { "" }),
            Self::push(&mut actions, Intent::Search), self.search, ready);
        frame.end_buttons();
        let missing = data.catalogs.iter().filter(|c| c.installed && c.progress.is_none()).count();
        if missing > 0 { frame.line(&format!("{} {missing}", tr("Catalogues indisponibles :", "Unavailable catalogues:")), Style::Warn); }
        let (start, count) = ui::window(h.saturating_sub(5), self.global_cursor);
        let cat_w = 14usize.min(inner / 3);
        let level_w = matches.iter().map(|i| UnicodeWidthStr::width(data.search_index[*i].level.as_str())).max().unwrap_or(3).clamp(3, 6);
        let title_w = inner.saturating_sub(2 + cat_w + 1 + level_w + 1).max(8);
        for (i, index) in matches.iter().enumerate().skip(start).take(count) {
            let item = &data.search_index[*index];
            let (mark, tone) = match item.state.as_str() {
                "passed" => ("✓", Style::Good), "failed" => ("✗", Style::Bad), "new" => ("○", Style::Muted), _ => ("?", Style::Warn),
            };
            frame.item(&[
                (format!("{mark} "), tone),
                (format!("{} ", padded(&item.title, title_w)), Style::Normal),
                (format!("{} ", padded(&item.catalog, cat_w)), Style::Muted),
                (padded(&short_level(&item.level, level_w), level_w), Style::Muted),
            ], Self::push(&mut actions, Intent::GlobalHit(i)), i == self.global_cursor, ready);
        }
        if matches.is_empty() { frame.line(tr("Aucun lab ne correspond.", "No lab matches."), Style::Muted); }

        frame.panel(lw, y, rw, h, tr("Détails", "Details"), "", false);
        frame.region(y + 1, lw + 2, cols - 2);
        if let Some(item) = matches.get(self.global_cursor).and_then(|i| data.search_index.get(*i)) {
            for part in crate::markdown::wrap_plain(&item.title, tw).into_iter().take(2) { frame.line(&part, Style::H1); }
            frame.line(&ui::clip(&format!("{} · {} / {} · {}", item.catalog, item.section, item.level, item.kind), tw), Style::Muted);
            frame.newline();
            if !item.skills.is_empty() {
                for part in crate::markdown::wrap_plain(&format!("{} : {}", tr("Compétences", "Skills"), item.skills.join(", ")), tw).into_iter().take(2) {
                    frame.line(&part, Style::Normal);
                }
            }
            if !item.difficulty.is_empty() { frame.line(&format!("{} : {}", tr("Difficulté", "Difficulty"), item.difficulty), Style::Muted); }
            frame.newline();
            frame.key_item(tr("Entrée", "Enter"), tr("Ouvrir ce lab", "Open this lab"), Self::push(&mut actions, Intent::GlobalHit(self.global_cursor)), ready, true);
        }
        frame.full_width();
        frame.hint_bar(&hints::search(tr));
        self.actions = actions;
        frame
    }

    fn build_admin(&mut self, mut frame: Frame, rows: usize, cols: usize, view: AdminView) -> Frame {
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Retour", "1 Back"), Intent::Catalogs, Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("4 Paramètres", "4 Settings"), Intent::Admin(AdminView::Settings), if view == AdminView::Settings { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, tr("5 Journaux", "5 Logs"), Intent::Admin(AdminView::Logs), if view == AdminView::Logs { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, tr("6 Ressources", "6 Resources"), Intent::Resources, Style::Button, self.allowed);
        frame.end_buttons();
        if self.pending {
            frame.line(tr(" Chargement…", " Loading…"), Style::Muted);
        } else if !self.notice.is_empty() { frame.line(&self.notice, Style::Muted); }
        let (start, count) = ui::window(rows.saturating_sub(frame.row() + 6), self.admin_cursor);
        if view == AdminView::Settings {
            frame.line(tr(" Préférences effectives · valeur / provenance", " Effective preferences · value / source"), Style::H2);
            if let Some(settings) = self.data.as_ref().and_then(|d| d.admin.settings.as_ref()) {
                for (i, row) in settings.iter().enumerate().skip(start).take(count) {
                    let value = row.value.as_str().map(str::to_owned).unwrap_or_else(|| row.value.to_string());
                    let label = ui::clip(&format!("{} = {} [{}]", row.key, value, row.source), cols.saturating_sub(3));
                    Self::button(&mut actions, &mut frame, &label, Intent::AdminRow(i), if i == self.admin_cursor { Style::Active } else { Style::Button }, ready);
                    frame.end_buttons();
                }
                if let Some(row) = settings.get(self.admin_cursor) {
                    frame.line(&ui::clip(&format!("Env: {}", row.environment), cols), Style::Muted);
                }
            } else { frame.line(tr(" Service de configuration indisponible", " Preference service unavailable"), Style::Warn); }
            Self::act(&mut actions, &mut frame, tr("Entrée", "Enter"), tr("Modifier", "Edit"), Intent::AdminAction("config_edit"), ready && self.admin_rows() > 0, true);
            Self::act(&mut actions, &mut frame, "x", tr("Réinitialiser", "Reset"), Intent::AdminAction("config_reset"), ready && self.admin_rows() > 0, false);
        } else {
            frame.line(tr(" Traces Ansible locales · date UTC / taille", " Local Ansible traces · UTC date / size"), Style::H2);
            if let Some(traces) = self.data.as_ref().and_then(|d| d.admin.traces.as_ref()) {
                for (i, row) in traces.iter().enumerate().skip(start).take(count) {
                    let label = ui::clip(&format!("{} {} B {}", row.modified, row.size, row.id), cols.saturating_sub(3));
                    Self::button(&mut actions, &mut frame, &label, Intent::AdminRow(i), if i == self.admin_cursor { Style::Active } else { Style::Button }, ready);
                    frame.end_buttons();
                }
                if traces.is_empty() { frame.line(tr(" Aucune trace conservée", " No retained traces"), Style::Muted); }
                if let Some(row) = traces.get(self.admin_cursor) { frame.line(&ui::clip(&row.id, cols), Style::Muted); }
            } else { frame.line(tr(" Service de journaux indisponible", " Log service unavailable"), Style::Warn); }
            Self::act(&mut actions, &mut frame, tr("Entrée", "Enter"), tr("Lire", "Read"), Intent::AdminAction("show_log"), ready && self.admin_rows() > 0, true);
            Self::act(&mut actions, &mut frame, "d", tr("Diagnostic", "Doctor"), Intent::AdminAction("doctor"), ready, false);
            Self::act(&mut actions, &mut frame, "b", tr("Rapport de support", "Support report"), Intent::AdminAction("support"), ready, false);
        }
        frame.end_buttons();
        frame.hint_bar(&hints::admin(tr));
        self.actions = actions;
        frame
    }

    fn build_global(&mut self, mut frame: Frame, rows: usize, cols: usize) -> Frame {
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = ui::translator(fr);
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Catalogues", "1 Catalogs"), Intent::Catalogs, Style::Button, ready);
        Self::button(&mut actions, &mut frame, "2 Labs", Intent::Labs, Style::Button, ready && self.catalog().is_some_and(|c| c.installed));
        Self::button(&mut actions, &mut frame, tr("3 Recherche", "3 Search"), Intent::Global, Style::Active, ready);
        frame.end_buttons();
        frame.line(tr(" Recherche dans les catalogues installés", " Search installed catalogues"), Style::H1);
        Self::button(&mut actions, &mut frame, &ui::clip(&format!(" / {}{}", self.global_query,
            if self.search { "▏" } else { "" }), cols.saturating_sub(4)),
            Intent::Search, Style::Button, ready);
        frame.end_buttons();
        if self.pending {
            frame.line(tr(" Chargement…", " Loading…"), Style::Muted);
        } else if let Some(data) = &self.data {
            let matches = self.global_matches();
            let missing = data.catalogs.iter().filter(|c| c.installed && c.progress.is_none()).count();
            frame.line(&format!(" {} {}", matches.len(), tr("résultats", "results")), Style::TableHead);
            if missing > 0 {
                frame.line(&format!(" {} {missing}", tr("Catalogues indisponibles :", "Unavailable catalogues:")), Style::Warn);
            }
            let (start, count) = ui::window(rows.saturating_sub(frame.row() + 4), self.global_cursor);
            for (i, index) in matches.iter().enumerate().skip(start).take(count) {
                let item = &data.search_index[*index];
                let mark = match item.state.as_str() { "passed" => "✓", "failed" => "✗", "new" => "○", _ => "?" };
                let label = ui::clip(&format!("{mark} [{}] {}", item.catalog, item.title), cols.saturating_sub(3));
                Self::button(&mut actions, &mut frame, &label, Intent::GlobalHit(i),
                    if i == self.global_cursor { Style::Active } else { Style::Button }, ready);
                frame.end_buttons();
            }
            if matches.is_empty() {
                frame.line(tr(" Aucun lab correspondant", " No matching labs"), Style::Muted);
            }
            if let Some(item) = matches.get(self.global_cursor).and_then(|i| data.search_index.get(*i)) {
                frame.line(&ui::clip(&format!(" {} / {} · {}", item.section, item.level, item.id), cols), Style::Muted);
            }
        } else {
            frame.line(tr(" Index indisponible : actualiser avec R", " Index unavailable: refresh with R"), Style::Warn);
        }
        frame.hint_bar(&hints::search(tr));
        self.actions = actions;
        frame
    }

    #[cfg(target_arch = "wasm32")]
    pub fn render(&mut self, rows: usize, cols: usize) {
        self.frame = self.build(rows.min(512), cols.min(512));
        print!("{}", self.frame.ansi());
    }

    #[cfg(not(target_arch = "wasm32"))]
    /// Demonstration data of the developer preview, also used by the layout tests.
    fn preview_json() -> String {
        let lab = |id: &str, title: &str, level: &str, kind: &str, skills: &str, state: &str, best: &str| format!(
            r#"{{"id":"{id}","title":"{title}","section":"linux","level":"{level}","kind":"{kind}","bloc":1,"skills":[{skills}],"difficulty":"","duration":"30m","runtime":"shell","state":"{state}","best":{best},"guide_allowed":true,"guide_url":"https://exemple.fr/guides/{id}/"}}"#);
        let labs = [
            lab("a", "DEMONSTRATION Services systemd", "l1", "lab", r#""systemd","journalctl""#, "passed", r#"{"score":100,"max":100}"#),
            lab("b", "DEMONSTRATION Permissions et utilisateurs", "l1", "lab", r#""chmod","chown","umask""#, "failed", r#"{"score":40,"max":100}"#),
            lab("c", "DEMONSTRATION Gestion des paquets", "l1", "lab", r#""apt","dnf""#, "new", "null"),
            lab("d", "DEMONSTRATION Réseau et pare-feu", "l2", "lab", r#""nftables","ip""#, "new", "null"),
            lab("e", "DEMONSTRATION Stockage LVM", "l2", "lab", r#""lvm","mkfs""#, "new", "null"),
            lab("f", "DEMONSTRATION Épreuve : réparer un service", "l2", "challenge", r#""systemd","nginx""#, "passed", r#"{"score":80,"max":100}"#),
            lab("g", "DEMONSTRATION Durcissement SSH", "l3", "lab", r#""sshd""#, "new", "null"),
        ].join(",");
        let json = format!(
            r#"{{"schema":1,"selected":"{sel}","catalogs":[
{{"id":"demo","title":"DEMONSTRATION Linux","installed":true,"managed":true,"active":true,"description":"Administration Linux : RHCSA et LFCS, en laboratoires pratiques.","repository":"github.com/exemple/linux-training","progress":{{"total":7,"attempted":3,"passed":2,"failed":1,"unknown":0}},"git":{{"revision":"a1b2c3d","state":"behind","ahead":0,"behind":2,"dirty":false,"checked_at":"2026-12-09 18:00","check_ok":true}}}},
{{"id":"k8s","title":"DEMONSTRATION Kubernetes","installed":true,"managed":true,"active":false,"description":"Cluster kubeadm et exploitation.","repository":"github.com/exemple/kubernetes-training","progress":{{"total":12,"attempted":0,"passed":0,"failed":0,"unknown":0}}}},
{{"id":"tf","title":"DEMONSTRATION Terraform","installed":false,"managed":true,"active":false,"description":"Infrastructure as code.","repository":"github.com/exemple/terraform-training"}}],
"labs":[{labs}],"search_index":[
{{"catalog":"DEMONSTRATION Linux","id":"a","title":"DEMONSTRATION Services systemd","section":"linux","level":"l1","kind":"lab","skills":["systemd","journalctl"],"difficulty":"débutant","state":"passed"}},
{{"catalog":"DEMONSTRATION Linux","id":"d","title":"DEMONSTRATION Réseau et pare-feu","section":"linux","level":"l2","kind":"lab","skills":["nftables","ip"],"difficulty":"","state":"new"}},
{{"catalog":"DEMONSTRATION Kubernetes","id":"k1","title":"DEMONSTRATION Premier déploiement","section":"k8s","level":"l1","kind":"lab","skills":["kubectl"],"difficulty":"","state":"failed"}}],
"admin":{{"settings":[
{{"key":"lang","value":"fr","source":"user","environment":"DSOXLAB_LANG"}},
{{"key":"pager","value":"less -R","source":"default","environment":"DSOXLAB_PAGER"}},
{{"key":"update_check","value":true,"source":"default","environment":"DSOXLAB_UPDATE_CHECK"}}],
"traces":[
{{"id":"ansible-20261209-181500-setup","size":48213,"modified":"2026-12-09 18:15"}},
{{"id":"ansible-20261209-120300-clean","size":9120,"modified":"2026-12-09 12:03"}}]}},
"active_lab":"b","resume_lab":"b","account":{{"state":"local_session","portal":"portail.exemple.fr","last_sync":"2026-12-09 18:20 · envoyé · +3"}},"error":null}}"#,
            sel = "demo");
        json
    }

    #[cfg(not(target_arch = "wasm32"))]
    pub fn preview(rows: usize, cols: usize, screen: &str) -> String {
        Self::demo(screen).build(rows, cols).ansi()
    }

    /// The dashboard filled with demonstration data and put on `screen`: shared by `--preview`
    /// and the reference-screen test, so both draw exactly the same thing.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn demo(screen: &str) -> Self {
        let catalogs = screen == "catalogs";
        let mut d = Self { lang: "fr".into(), allowed: true, ..Self::default() };
        let json = Self::preview_json();
        d.receive(json.as_bytes());
        // Enter the catalogue view the way a user does, so the cursor lands on the
        // selected catalogue and not on the position the labs view left behind.
        if catalogs {
            d.activate(Intent::Catalogs);
        }
        match screen {
            "settings" => d.admin_view = Some(AdminView::Settings),
            "logs" => d.admin_view = Some(AdminView::Logs),
            "search" => { d.global_view = true; d.global_query = "demo".into(); }
            "confirm" => d.confirmation = Some(Request { action: "start", catalog: "demo".into(), lab: "d".into(), target: None }),
            "confirm-clean" => d.confirmation = Some(Request { action: "clean", catalog: "demo".into(), lab: "b".into(), target: None }),
            "resources" => {
                d.resources_open = true;
                d.receive_resources(Self::preview_resources().as_bytes());
            }
            "resources-confirm" => {
                d.resources_open = true;
                d.receive_resources(Self::preview_resources().as_bytes());
                d.resource_action("resource_destroy");
            }
            _ => {}
        }
        d
    }

    /// A bridge answer as `dsoxlab.services.workspace resources` prints it, for the previews.
    #[cfg(not(target_arch = "wasm32"))]
    fn preview_resources() -> String {
        serde_json::json!({"schema": 1,
            "host": {"memory_total": 50_000_000_000u64, "memory_available": 12_000_000_000u64,
                     "cpu_percent": 37.5, "cpus": 16, "load": [2.15, 1.88, 1.96],
                     "disks": [{"label": "/", "total": 980_000_000_000u64, "used": 745_000_000_000u64},
                               {"label": "pool default", "total": 983_000_000_000u64, "used": 365_000_000_000u64}]},
            "dsoxlab_memory_used": 7_700_000_000u64,
            "sources": [
                {"type": "kvm", "status": "measured", "detail": "", "resources": [
                    {"id": "kvm:alma-1.lab", "name": "alma-1.lab", "catalog": "linux", "state": "running",
                     "memory_allocated": 2_147_483_648u64, "memory_used": 966_000_000u64},
                    {"id": "kvm:web.lab", "name": "web.lab", "catalog": "dns", "state": "paused",
                     "memory_allocated": 805_306_368u64, "memory_used": 400_000_000u64},
                    {"id": "kvm:old.lab", "name": "old.lab", "catalog": "dns", "state": "stopped",
                     "memory_allocated": 805_306_368u64, "memory_used": 0}]},
                {"type": "incus", "status": "absent", "detail": "", "resources": []},
                {"type": "docker", "status": "not_measured", "detail": "Cannot connect to the Docker daemon", "resources": []}]
        }).to_string()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn key_six_opens_the_resources_window_and_esc_closes_it() {
        let mut d = Dashboard::demo("dashboard");
        assert!(d.key(Key::Char('6')));
        assert!(d.resources_open && d.resources_doc.is_none(), "the window opens before the probe answers");
        let text = d.build(30, 100).visible_rows().join("\n");
        assert!(text.contains("Inventaire en cours"), "{text}");
        assert!(d.key(Key::Esc));
        assert!(!d.resources_open);
    }

    #[test]
    fn the_resources_window_draws_gauges_and_the_list() {
        let text = Dashboard::demo("resources").build(36, 120).visible_rows().join("\n");
        for expected in ["Ressources du poste", "CPU", "Mémoire", "Charge", "Disque", "█", "dsoxlab",
                         "alma-1.lab", "en cours", "en pause", "arrêtée", "non mesuré", "Détruire"] {
            assert!(text.contains(expected), "{expected} missing:\n{text}");
        }
    }

    #[test]
    fn an_unreadable_answer_says_so_instead_of_an_empty_window() {
        let mut d = Dashboard::demo("dashboard");
        d.resources_open = true;
        d.receive_resources(b"not json");
        assert!(d.resources_failed);
        let text = d.build(30, 100).visible_rows().join("\n");
        assert!(text.contains("pas pu être lu"), "{text}");
    }

    #[test]
    fn the_menu_offers_the_resources_window() {
        for (rows, cols) in [(36, 120), (22, 70)] {
            let text = Dashboard::demo("dashboard").build(rows, cols).visible_rows().join("\n");
            assert!(text.contains("6 Ressources"), "{cols}x{rows}: {text}");
        }
    }

    #[test]
    fn actions_follow_the_state_of_the_selected_resource() {
        assert!(Dashboard::resource_allows("running", "resource_stop"));
        assert!(Dashboard::resource_allows("running", "resource_pause"));
        assert!(!Dashboard::resource_allows("running", "resource_start"));
        assert!(Dashboard::resource_allows("paused", "resource_start"));
        assert!(!Dashboard::resource_allows("stopped", "resource_stop"));
        assert!(!Dashboard::resource_allows("stopped", "resource_pause"));
        for state in ["running", "paused", "stopped"] {
            assert!(Dashboard::resource_allows(state, "resource_destroy"));
        }
    }

    #[test]
    fn a_refused_action_sends_nothing() {
        let mut d = Dashboard::demo("resources");
        d.resources_cursor = 2; // old.lab, stopped
        d.resource_action("resource_stop");
        assert!(d.confirmation.is_none() && !d.pending, "a stopped machine cannot be stopped");
    }

    #[test]
    fn destroying_asks_first_with_a_warning() {
        let mut d = Dashboard::demo("resources");
        assert!(d.key(Key::Char('d')));
        let req = d.confirmation.as_ref().expect("a confirmation");
        assert_eq!((req.action, req.catalog.as_str(), req.lab.as_str()), ("resource_destroy", "@resources", "kvm:alma-1.lab"));
        assert!(!d.pending, "nothing runs before the learner confirms");
        let text = d.build(30, 100).visible_rows().join("\n");
        assert!(text.contains("sans retour possible") && text.contains("kvm:alma-1.lab"), "{text}");
        assert!(d.key(Key::Esc));
        assert!(d.confirmation.is_none());
        assert!(d.resources_open, "cancelling brings the Resources window back");
    }

    #[test]
    fn confirming_a_destruction_comes_back_to_the_resources_window() {
        let mut d = Dashboard::demo("resources");
        d.panes = true;
        d.python = "/usr/bin/python3".into(); d.root = "/tmp".into(); d.mailbox = "/tmp/m".into();
        assert!(d.key(Key::Char('d')));
        assert!(!d.resources_open);
        assert!(d.key(Key::Enter));
        assert!(d.confirmation.is_none() && d.pending, "the destruction is on its way");
        assert!(d.resources_open, "the window is back, it refreshes when the pane ends");
    }

    #[test]
    fn stopping_runs_at_once_in_a_pane() {
        let mut d = Dashboard::demo("resources");
        d.panes = true;
        d.python = "/usr/bin/python3".into(); d.root = "/tmp".into(); d.mailbox = "/tmp/m".into();
        assert!(d.key(Key::Char('a')));
        assert!(d.confirmation.is_none(), "stop is reversible: no confirmation");
        assert!(d.pending, "the pane request is on its way");
    }

    #[test]
    fn q_asks_before_quitting_like_f10() {
        let mut d = Dashboard::demo("dashboard");
        assert!(d.key(Key::Char('q')));
        let req = d.confirmation.as_ref().expect("q asks first");
        assert_eq!(req.action, "quit");
        let text = d.build(30, 100).visible_rows().join("\n");
        assert!(text.contains("Quitter DSOXLab") && text.contains("restent allumées"), "{text}");
        assert!(d.key(Key::Esc));
        assert!(d.confirmation.is_none(), "Esc keeps the workspace open");
        d.key(Key::Char('q'));
        assert!(d.key(Key::Enter));
        assert!(d.confirmation.is_none() && !d.pending, "Enter quits, without any host command");
    }

    #[test]
    fn the_cursor_walks_the_resources_and_stays_in_bounds() {
        let mut d = Dashboard::demo("resources");
        for _ in 0..10 { d.key(Key::Down); }
        assert_eq!(d.resources_cursor, 2);
        d.key(Key::Home);
        assert_eq!(d.resources_cursor, 0);
    }

    #[test]
    fn refresh_is_an_action_of_the_bottom_bar_not_a_tab() {
        for screen in ["dashboard", "catalogs"] {
            for (rows, cols) in [(36, 120), (22, 70)] {
                let text = Dashboard::preview(rows, cols, screen);
                assert!(!text.contains("R Actualiser"), "{screen} {cols}: R is still drawn as a tab or button");
                let last = text.lines().last().unwrap_or("");
                assert!(last.contains("Actualiser") && last.contains("q") , "{screen} {cols}: {last}");
            }
        }
    }

    #[test]
    fn the_dashboard_follows_the_chosen_theme() {
        let mut dark = Dashboard { lang: "fr".into(), allowed: true, ..Dashboard::default() };
        let mut light = Dashboard { lang: "fr".into(), allowed: true, theme: Theme::Light, ..Dashboard::default() };
        assert_ne!(dark.build(24, 100).ansi(), light.build(24, 100).ansi());
    }

    #[test]
    fn a_check_date_reads_without_seconds_offset_or_t() {
        assert_eq!(short_date("2026-12-09T20:30:23+00:00"), "2026-12-09 20:30");
        assert_eq!(short_date("2026-12-09 18:00"), "2026-12-09 18:00");
    }

    #[test]
    fn the_account_is_a_green_or_red_badge_without_the_portal_address() {
        assert_eq!(account_badge(true, "local_session"), Some(("● Connecté", Style::BadgeOk)));
        assert_eq!(account_badge(true, "disconnected"), Some(("○ Non connecté", Style::BadgeBad)));
        assert_eq!(account_badge(false, "expired").map(|b| b.1), Some(Style::BadgeWarn));
        assert_eq!(account_badge(true, "unavailable"), None, "no portal, no account to show");
        // The demo data declares a portal and a valid session.
        let rows = Dashboard::demo("dashboard").build(36, 120).visible_rows();
        let screen = rows.join("\n");
        assert!(!screen.contains("portail.exemple.fr"), "the address is gone:\n{screen}");
        assert!(!screen.contains("Session locale valide"), "not in the header any more:\n{screen}");
        assert!(rows.iter().filter(|r| r.contains("● Connecté")).count() == 1, "{screen}");
    }

    #[test]
    fn a_red_badge_logs_in_when_clicked() {
        let mut d = Dashboard::demo("dashboard");
        let json = Dashboard::preview_json().replace(r#""state":"local_session""#, r#""state":"disconnected""#);
        d.receive(json.as_bytes());
        let frame = d.build(36, 120);
        let rows = frame.visible_rows();
        let (row, line) = rows.iter().enumerate().find(|(_, r)| r.contains("○ Non connecté")).expect("red badge");
        let col = UnicodeWidthStr::width(&line[..line.find("○ Non connecté").unwrap()]) + 1;
        let Some(Control::Dashboard(i)) = frame.click(row as isize, col) else { panic!("the badge is a button") };
        assert!(matches!(d.actions.get(i), Some(Intent::Request("login"))));
    }

    #[test]
    fn a_long_level_is_shortened_with_an_ellipsis_in_the_labs_table() {
        let mut d = Dashboard::default();
        d.receive(br#"{"schema":1,"selected":"c","catalogs":[{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}],"labs":[{"id":"a","title":"Un lab","section":"s","level":"kubernetes-fundamentals","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"shell","state":"new","best":null}],"account":{"state":"unavailable","portal":""},"error":null}"#);
        let rows: Vec<String> = d.build(30, 110).visible_rows();
        assert!(rows.iter().any(|r| r.contains("kuber…")), "{rows:?}");
    }

    #[test]
    fn search_combines_title_and_skills_without_case() {
        let mut d = Dashboard::default();
        d.receive(br#"{"schema":1,"selected":"linux","catalogs":[],"labs":[{"id":"a","title":"Services","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":["systemd"],"difficulty":"","duration":"","state":"new","best":null}],"account":{"state":"unavailable","portal":""},"error":null}"#);
        d.query = "SERVICES systemd".into();
        assert_eq!(d.matches(), vec![0]);
        d.filter = 3;
        assert!(d.matches().is_empty());
    }
    #[test]
    fn multi_target_start_requires_explicit_choice() {
        let mut d = Dashboard { allowed: true, ..Dashboard::default() };
        d.receive(br#"{"schema":1,"selected":"demo","catalogs":[{"id":"demo","title":"Linux","installed":true,"managed":true,"active":true,"description":"","repository":"","progress":{"total":1,"attempted":0,"passed":0,"failed":0,"unknown":0}}],"labs":[{"id":"a","title":"Services","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"","state":"new","best":null,"runtime":"vm","targets":[{"id":"ubuntu","label":"Ubuntu","hosts":["host1"]},{"id":"rhel","label":"RHEL","hosts":["host2"]}]}],"account":{"state":"unavailable","portal":""},"error":null}"#);
        d.catalog_view = false;
        d.request("start");
        assert!(d.request_target(d.confirmation.as_ref().unwrap()).is_none());
        d.change_target(true);
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("ubuntu"));
        d.change_target(true);
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("rhel"));
    }

    #[test]
    fn the_learning_workspace_has_the_help_button_at_the_right_of_its_band() {
        let data = br#"{"schema":1,"selected":"demo","catalogs":[{"id":"demo","title":"Linux","installed":true,"managed":true,"active":true,"description":"","repository":"","progress":{"total":1,"attempted":0,"passed":0,"failed":0,"unknown":0}}],"labs":[],"account":{"state":"unavailable","portal":""},"error":null}"#;
        let mut d = Dashboard { allowed: true, lang: "fr".into(), ..Dashboard::default() };
        d.receive(data);
        assert!(!d.build(36, 120).visible_rows().iter().any(|r| r.contains("Aide")), "sans adresse, pas de bouton");
        d.self_url = "file:/x/dsoxlab-ui.wasm".into();
        let frame = d.build(36, 120);
        let rows = frame.visible_rows();
        let (row, line) = rows.iter().enumerate().find(|(_, r)| r.contains("Aide")).expect("bouton Aide absent");
        assert!(line.contains("Votre espace de formation"), "sur la bande : {line}");
        let col = unicode_width::UnicodeWidthStr::width(&line[..line.find("Aide").unwrap()]);
        assert!(col > 90, "à droite : colonne {col}");
        let Some(Control::Dashboard(i)) = frame.click(row as isize, col) else { panic!("pas cliquable") };
        assert!(matches!(d.actions[i], Intent::Help));
    }

    #[test]
    fn global_search_scopes_duplicate_lab_ids() {
        let mut d = Dashboard { allowed: true, global_view: true, ..Dashboard::default() };
        d.receive(br#"{"schema":1,"selected":"a","catalogs":[],"labs":[],"search_index":[{"catalog":"linux","id":"same","title":"Services","section":"linux","level":"l1","kind":"lab","skills":["systemd"],"difficulty":"","state":"new"},{"catalog":"kubernetes","id":"same","title":"Services","section":"network","level":"l1","kind":"lab","skills":["kube-proxy"],"difficulty":"","state":"passed"}],"account":{"state":"unavailable","portal":""},"error":null}"#);
        d.global_query = "services KUBERNETES".into();
        assert_eq!(d.global_matches(), vec![1]);
        d.request("push");
        assert!(d.confirmation.is_none());
        d.open_global_hit(0);
        assert_eq!(d.selected, "kubernetes");
        assert_eq!(d.focus_lab, "same");
        assert!(d.data.is_none());
        assert!(!d.global_view);
    }

    #[test]
    fn external_install_available_without_catalogues() {
        let mut d = Dashboard { allowed: true, catalog_view: true, ..Dashboard::default() };
        d.request("install_external");
        let req = d.confirmation.as_ref().unwrap();
        assert_eq!(req.catalog, "@external");
        assert_eq!(req.action, "install_external");
        assert_eq!(d.request_target(req).as_deref(), Some(""));
        d.activate(Intent::Cancel);
        assert!(d.confirmation.is_none());
    }

    #[test]
    fn refresh_interval_can_be_disabled() {
        let map = BTreeMap::from([("refresh_interval".into(), "0".into())]);
        assert_eq!(Dashboard::from_map(&map).refresh_interval, 0);
        let map = BTreeMap::from([("refresh_interval".into(), "9999".into())]);
        assert_eq!(Dashboard::from_map(&map).refresh_interval, 60);
    }

    #[test]
    fn refresh_is_deferred_during_search_or_confirmation() {
        let mut d = Dashboard { allowed: true, ..Dashboard::default() };
        assert!(d.should_refresh());
        d.search = true;
        assert!(!d.should_refresh());
        d.search = false;
        d.pending = true;
        assert!(!d.should_refresh());
        d.pending = false;
        d.confirmation = Some(Request { action: "install", catalog: "demo".into(), lab: String::new(), target: None });
        assert!(!d.should_refresh());
    }

    #[test]
    fn admin_actions_use_only_selected_metadata() {
        let mut d = Dashboard { allowed: true, admin_view: Some(AdminView::Settings), ..Dashboard::default() };
        d.receive(br#"{"schema":1,"selected":"","catalogs":[],"labs":[],"account":{"state":"unavailable","portal":""},"admin":{"settings":[{"key":"ansible.verbosity","value":2,"source":"user","environment":"DSOXLAB_ANSIBLE_VERBOSITY"}],"traces":[]}}"#);
        d.admin_request("show_log");
        assert!(d.confirmation.is_none());
        d.admin_request("config_edit");
        let req = d.confirmation.as_ref().unwrap();
        assert_eq!(req.lab, "ansible.verbosity");
        assert_eq!(req.catalog, "@admin");
        d.activate(Intent::Cancel);
        assert!(d.confirmation.is_none());
    }

    #[test]
    fn invalid_schema_never_becomes_a_catalog() {
        let mut d = Dashboard::default();
        d.receive(br#"{"schema":2}"#);
        assert!(d.data.is_none());
    }
    #[test]
    fn no_action_without_permission() {
        let mut d = Dashboard::default();
        d.request("push");
        assert!(d.confirmation.is_none());
    }

    #[test]
    fn confirmed_lab_action_goes_to_a_pane_unless_disabled() {
        assert!(PANE_ACTIONS.contains(&"start") && PANE_ACTIONS.contains(&"config_edit"));
        let mut d = Dashboard::default();
        d.open_pane(br#"{"schema":1,"accepted":false,"reason":"Nettoyez d'abord"}"#);
        assert_eq!(d.notice, "Nettoyez d'abord");
        d.open_pane(b"not json");
        assert!(d.notice.contains("Invalid"));
        d.open_pane(br#"{"schema":1,"accepted":true,"title":"start lab","argv":["/usr/bin/python3","-c","x","start"]}"#);
        assert!(d.notice.starts_with("► start lab"));
        let map = BTreeMap::from([("panes".into(), "false".into()), ("pane_mode".into(), "tiled".into())]);
        let d = Dashboard::from_map(&map);
        assert!(!d.panes && !d.floating);
        let d = Dashboard::from_map(&BTreeMap::new());
        assert!(d.panes && d.floating);
    }

    #[test]
    fn a_long_guide_address_keeps_its_end_and_a_click_copies_it() {
        let url = "https://www.stephane-robert.info/docs/conteneurs/modele-de-travail/lancer-un-conteneur/";
        let short = short_url(url, 40);
        assert!(short.chars().count() <= 40 && short.contains('…') && short.ends_with("lancer-un-conteneur"));
        assert_eq!(short_url("https://exemple.fr/g/", 40), "exemple.fr/g");
        let mut d = Dashboard::default();
        d.receive(br#"{"schema":1,"selected":"c","catalogs":[{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}],"labs":[{"id":"a","title":"A","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"1m","runtime":"shell","state":"new","best":null,"guide_allowed":true,"guide_url":"https://www.stephane-robert.info/docs/conteneurs/modele-de-travail/lancer-un-conteneur/"}],"active_lab":null,"resume_lab":null,"account":{"state":"unavailable","portal":""},"error":null}"#);
        d.catalog_view = false;
        d.allowed = true;
        d.activate(Intent::CopyGuide);
        assert!(d.notice.contains("stephane-robert.info/docs/conteneurs/modele-de-travail/lancer-un-conteneur/"));
    }

    #[test]
    fn the_logo_shows_on_tall_screens_only() {
        let tall = Dashboard::preview(36, 120, "dashboard");
        let short = Dashboard::preview(22, 120, "dashboard");
        assert!(tall.contains(crate::brand::ICON[0].trim()));
        assert!(tall.contains(crate::brand::ICON[4].trim()));
        assert!(!short.contains(crate::brand::ICON[0].trim()));
    }

    fn preview_rows(rows: usize, cols: usize, screen: &str) -> (Dashboard, Vec<String>) {
        let mut d = Dashboard { lang: "fr".into(), allowed: true, ..Dashboard::default() };
        // Same data as the developer preview: lab `b` is active.
        d.receive(Dashboard::preview_json().as_bytes());
        match screen {
            "settings" => d.admin_view = Some(AdminView::Settings),
            "search" => d.global_view = true,
            "confirm" => d.confirmation = Some(Request { action: "clean", catalog: "demo".into(), lab: "b".into(), target: None }),
            _ => {}
        }
        let text = d.build(rows, cols).visible_rows();
        (d, text)
    }

    #[test]
    fn the_stacked_layout_shares_the_header_and_the_active_lab_band() {
        let (_, wide) = preview_rows(36, 120, "dashboard");
        let (_, small) = preview_rows(22, 70, "dashboard");
        for rows in [&wide, &small] {
            assert!(rows.iter().any(|r| r.contains("⬢ DSOXLab   Votre espace de formation")), "{rows:?}");
            // The title of the active lab, never its bare identifier.
            let band = rows.iter().find(|r| r.contains("LAB ACTIF")).unwrap();
            assert!(band.contains("DEMONSTRATION Permissions et utilisateurs"), "{band}");
            // #499: the band names the active lab and nothing else. The keys act on the
            // selected lab, so printed next to the active one they promised the wrong target.
            assert!(!band.contains("Reprendre") && !band.contains("Nettoyer"), "{band}");
            assert!(!rows.iter().any(|r| r.contains("Environnement actif")));
            assert!(rows.last().unwrap().contains(" q  Quitter"));
        }
        // Key caps, not tab-like buttons: the cap and its label are two cells apart.
        assert!(small.iter().any(|r| r.contains(" s  Lancer") && r.contains(" r  Reprendre") && r.contains(" x  Nettoyer")));
        assert!(small.iter().any(|r| r.contains(" l  Connexion")));
    }

    #[test]
    fn every_screen_says_how_to_go_back_and_how_to_quit_in_the_same_words() {
        for (rows, cols) in [(36, 120), (22, 70)] {
            for screen in ["settings", "search"] {
                let (_, text) = preview_rows(rows, cols, screen);
                let bar = text.last().unwrap();
                assert!(bar.contains(" Esc  Retour") && bar.contains(" q  Quitter"), "{screen} {cols}: {bar}");
            }
            let (_, text) = preview_rows(rows, cols, "confirm");
            let bar = text.last().unwrap();
            assert!(bar.contains(" Entrée  Confirmer") && bar.contains(" Esc  Annuler"), "{cols}: {bar}");
            assert!(!text.iter().any(|r| r.contains('↵') || r.contains("[Entrée]")));
            // The action and its lab in plain words, never `clean · demo · b`.
            assert!(text.iter().any(|r| r.contains("Nettoyer le lab · DEMONSTRATION Permissions et utilisateurs")), "{text:?}");
            assert!(!text.iter().any(|r| r.contains("clean · demo")));
        }
    }

    #[test]
    fn the_last_send_line_and_the_guide_link_carry_no_stray_mark() {
        let (_, rows) = preview_rows(36, 120, "dashboard");
        let send = rows.iter().find(|r| r.contains("Dernier envoi")).unwrap();
        assert!(send.contains("envoyé") && !send.contains("written"));
        let guide = rows.iter().find(|r| r.contains("Guide :")).unwrap();
        assert!(!guide.contains('▏') && !guide.contains(" | "));
        assert!(guide.contains("(clic : copier)"));
    }

    fn ready_dashboard() -> Dashboard {
        Dashboard { allowed: true, lang: "fr".into(), python: "/usr/bin/python3".into(),
            root: "/tmp".into(), mailbox: "/tmp/boite".into(), ..Dashboard::default() }
    }

    /// Catalogue `c` with labs `a`, `b`, `d`; `b` is the active lab.
    fn three_labs(d: &mut Dashboard) {
        let lab = |id: &str| format!(r#"{{"id":"{id}","title":"Lab {id}","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"shell","state":"new","best":null}}"#);
        d.receive(format!(r#"{{"schema":1,"selected":"c","catalogs":[{{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}}],"labs":[{},{},{}],"active_lab":"b","resume_lab":"b","account":{{"state":"unavailable","portal":""}},"error":null}}"#, lab("a"), lab("b"), lab("d")).as_bytes());
        assert!(d.data.is_some() && !d.pending);
    }

    #[test]
    fn the_labs_view_opens_on_the_active_lab() {
        // #497: the active lab was named in the banner, but the list opened on its first lab.
        let mut d = ready_dashboard();
        three_labs(&mut d);
        assert_eq!(d.selected_lab().map(|l| l.id.as_str()), Some("b"), "first opening");
        d.activate(Intent::Catalogs);
        d.activate(Intent::Labs);
        assert_eq!(d.selected_lab().map(|l| l.id.as_str()), Some("b"), "back from the catalogues");
    }

    #[test]
    fn the_labs_view_keeps_the_lab_chosen_before_another_view() {
        // #497: going to Catalogs, Search, Settings or Logs and back lost the selection.
        let mut d = ready_dashboard();
        three_labs(&mut d);
        assert!(d.key(Key::Down));
        assert_eq!(d.selected_lab().map(|l| l.id.as_str()), Some("d"));
        for view in [Intent::Catalogs, Intent::Global, Intent::Admin(AdminView::Settings), Intent::Admin(AdminView::Logs)] {
            d.activate(view);
            d.activate(Intent::Labs);
            assert_eq!(d.selected_lab().map(|l| l.id.as_str()), Some("d"));
        }
        // A new snapshot of the same catalogue keeps it too.
        d.pending = false;
        d.data = None;
        three_labs(&mut d);
        assert_eq!(d.selected_lab().map(|l| l.id.as_str()), Some("d"), "after a refresh");
    }

    #[test]
    fn a_refused_start_reads_the_state_again() {
        // N26: the lab may have ended elsewhere since the last snapshot. A refused `s`
        // keeps its reason on screen and reads the state again.
        let mut d = ready_dashboard();
        d.receive(br#"{"schema":1,"selected":"c","catalogs":[{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}],"labs":[{"id":"a","title":"Un lab","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"shell","state":"new","best":null}],"active_lab":"a","resume_lab":"a","account":{"state":"unavailable","portal":""},"error":null}"#);
        assert!(d.data.is_some() && !d.pending);
        d.request("start");
        assert!(d.confirmation.is_none(), "an active lab is not started twice");
        assert!(d.notice.contains("déjà actif"), "{}", d.notice);
        assert!(d.pending && d.data.is_none(), "the state is read again");
    }

    #[test]
    fn a_start_refused_by_the_host_reads_the_state_again() {
        let mut d = ready_dashboard();
        d.open_pane(br#"{"schema":1,"accepted":false,"reason":"Un autre lab est actif"}"#);
        assert_eq!(d.notice, "Un autre lab est actif");
        assert!(d.pending, "the state is read again after the host refused");
    }

    /// Lab `a` of catalogue `c`, either idle or active and resumable.
    fn lab_snapshot(d: &mut Dashboard, active: bool) {
        let state = if active { r#""active_lab":"a","resume_lab":"a""# } else { r#""active_lab":null,"resume_lab":null"# };
        d.receive(format!(r#"{{"schema":1,"selected":"c","catalogs":[{{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}}],"labs":[{{"id":"a","title":"Un lab","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"shell","state":"new","best":null}}],{state},"account":{{"state":"unavailable","portal":""}},"error":null}}"#).as_bytes());
        assert!(d.data.is_some() && !d.pending);
    }

    #[test]
    fn a_lab_layout_opens_in_a_tab_named_after_its_catalogue_and_lab() {
        let layout = "layout {\n    pane split_direction=\"vertical\" {\n        pane\n    }\n}\n";
        let named = layout_in_named_tab(layout, &lab_tab_name("c", "a")).unwrap();
        assert!(named.starts_with("layout {\n    tab name=\"a · c\" {\n    pane split_direction"), "{named}");
        assert!(named.trim_end().ends_with("}\n    }\n}"), "{named}");
        // A name cannot break out of its KDL string.
        let odd = layout_in_named_tab(layout, "x\" { pane command=\"rm\\").unwrap();
        assert!(odd.contains(r#"tab name="x\" { pane command=\"rm\\" {"#), "{odd}");
        // A layout that already names its tabs is kept; one that cannot be read is not wrapped.
        let tabs = "layout {\n    tab name=\"t\" {\n        pane\n    }\n}\n";
        assert_eq!(layout_in_named_tab(tabs, "a · c").as_deref(), Some(tabs));
        assert!(layout_in_named_tab("pane\n", "a · c").is_none());
    }

    #[test]
    fn resuming_a_lab_whose_tab_is_open_goes_to_that_tab() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.tabs_changed(vec!["Tab #1".into(), lab_tab_name("c", "a")]);
        d.request("resume");
        assert!(d.confirmation.is_none() && !d.pending, "no second tab is asked for");
        assert_eq!(d.notice, "► a · c");
        // Without the tab, resuming asks for a confirmation as before.
        d.tabs_changed(vec!["Tab #1".into()]);
        d.request("resume");
        assert!(d.confirmation.is_some());
    }

    #[test]
    fn a_confirmed_clean_closes_the_lab_tab_itself() {
        // Reported 2026-12-12: `x` answered "close the terminal first", with no way to do
        // it from the dashboard. Cleaning closes the tab, then cleans.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        d.tab_ids = BTreeMap::from([(tab.clone(), 7)]);
        d.request("clean");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "clean"), "{}", d.notice);
        d.confirm();
        assert!(d.pending, "the clean runs");
        assert!(!d.tab_names.contains(&tab) && d.tab_ids.is_empty() && d.lab_tabs.is_empty());
        // Zellij then reports the tab gone: that is not a manual closure.
        d.tabs_changed(vec!["Tab #1".into()]);
        assert!(!d.notice.contains("fermé"), "{}", d.notice);
    }

    #[test]
    fn z_resets_the_lab_from_the_workspace_and_reopens_its_tab() {
        // #476, the course of capture N26 of the video tutorial, without a second terminal:
        // the lab tab is open, `z` asks for a confirmation with the warning, the confirmed reset
        // closes the tab, runs, and reopens the tab on the lab just reset (no `x` needed).
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        d.tab_ids = BTreeMap::from([(tab.clone(), 7)]);

        assert!(d.key(Key::Char('z')));
        let req = d.confirmation.as_ref().expect("z asks for a confirmation");
        assert_eq!(req.action, "reset", "{}", d.notice);
        assert_eq!(req.lab, "a");
        assert!(d.confirm_lines(req, true).iter().any(|(l, _)| l.contains("travail local")),
            "the confirmation warns that the work is erased");
        d.confirm();
        assert!(d.pending, "the reset runs");
        assert!(!d.tab_names.contains(&tab), "the old tab is closed before the reset");
        assert_eq!(d.opening_tab, tab, "the tab reopens on the lab once reset");
    }

    #[test]
    fn v_submits_the_active_lab_after_a_confirmation() {
        // #477 (video tutorial v2, S04-09: "Submit has no key").
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        assert!(d.key(Key::Char('v')));
        let req = d.confirmation.as_ref().expect("v asks for a confirmation");
        assert_eq!((req.action, req.lab.as_str()), ("submit", "a"), "{}", d.notice);
        assert!(d.confirm_lines(req, true).iter().any(|(l, _)| l.contains("soumission")));
        d.confirm();
        assert!(d.pending, "the submit runs");
    }

    #[test]
    fn v_is_refused_with_a_reason_on_a_lab_that_is_not_active() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, false);
        assert!(d.key(Key::Char('v')));
        assert!(d.confirmation.is_none());
        assert!(!d.notice.is_empty(), "a key that does nothing says why");
    }

    #[test]
    fn r_from_the_catalogues_view_resumes_the_active_lab() {
        // #478 (video tutorial v2, S04B-03): from Catalogues, `r` answered "This lab is not the
        // active environment" while the lab WAS active. It now goes to the lab and resumes it.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.catalog_view = true;
        d.cursor = 0;
        assert!(d.key(Key::Char('r')));
        assert!(!d.catalog_view, "r leaves Catalogues for the lab");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "resume" && r.lab == "a"), "{}", d.notice);
        assert!(!d.notice.contains("environnement actif"), "{}", d.notice);
    }

    #[test]
    fn r_from_the_catalogues_view_goes_to_the_open_lab_tab() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        d.catalog_view = true;
        d.cursor = 0;
        assert!(d.key(Key::Char('r')));
        assert!(d.confirmation.is_none());
        assert_eq!(d.notice, format!("► {tab}"));
    }

    #[test]
    fn r_from_the_catalogues_view_without_an_active_lab_says_so() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, false);
        d.catalog_view = true;
        d.cursor = 0;
        assert!(d.key(Key::Char('r')));
        assert!(d.confirmation.is_none());
        assert!(d.notice.contains("Aucun lab à reprendre"), "{}", d.notice);
    }

    #[test]
    fn z_is_refused_with_a_reason_on_a_lab_that_is_not_active() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, false);
        assert!(d.key(Key::Char('z')));
        assert!(d.confirmation.is_none());
        assert!(!d.notice.is_empty(), "a key that does nothing says why");
    }

    #[test]
    fn after_a_reset_elsewhere_the_workspace_can_still_clean_and_restart_the_lab() {
        // #469, the course of capture N26 of the video tutorial: `dsoxlab reset` typed in another
        // terminal, the lab tab still open. Since 0.13.5, reset leaves the lab active AND resumable,
        // which is the snapshot below. Then: `s` goes back to the open tab, a confirmed `x` closes
        // the tab and cleans, and once the lab is cleaned `s` asks to start it again.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        d.tab_ids = BTreeMap::from([(tab.clone(), 7)]);

        d.request("start");
        assert!(d.confirmation.is_none() && d.notice == format!("► {tab}"), "s goes back to the open tab");

        d.request("clean");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "clean"), "x is accepted: {}", d.notice);
        d.confirm();
        assert!(!d.tab_names.contains(&tab), "the tab is closed before the clean");

        // The clean ran: the host now reports no active lab.
        d.pending = false;
        lab_snapshot(&mut d, false);
        d.tabs_changed(vec!["Tab #1".into()]);
        d.request("start");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "start"), "s asks to start: {}", d.notice);
    }

    #[test]
    fn an_active_lab_whose_environment_is_gone_starts_again() {
        // Reported on #459 (2026-12-18): the VM of the active lab destroyed from Resources. The
        // lab stays active but is no longer resumable, and its old tab shows a dead SSH prompt.
        // `s` said "resume it (r)", `r` said "not the active environment": a dead end that only
        // `dsoxlab start` in a terminal left. `s` starts the lab again, closing the dead tab.
        let mut d = ready_dashboard();
        d.receive(br#"{"schema":1,"selected":"c","catalogs":[{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}],"labs":[{"id":"a","title":"Un lab","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"shell","state":"new","best":null}],"active_lab":"a","resume_lab":null,"account":{"state":"unavailable","portal":""},"error":null}"#);
        assert!(d.data.is_some() && !d.pending);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        d.tab_ids = BTreeMap::from([(tab.clone(), 7)]);

        d.request("resume");
        assert!(d.notice.contains("(s)"), "r points to s: {}", d.notice);

        d.notice.clear();
        d.request("start");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "start"),
            "s asks to start the lab again, not to go to its dead tab: {}", d.notice);
        d.confirm();
        assert!(!d.tab_names.contains(&tab), "the dead tab is closed before the start");
    }

    #[test]
    fn a_tab_of_another_catalogue_does_not_stand_for_this_lab() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, false);
        d.tabs_changed(vec![lab_tab_name("autre", "a")]);
        d.request("start");
        assert!(d.confirmation.as_ref().is_some_and(|r| r.action == "start" && r.catalog == "c"),
            "lab `a` of catalogue `autre` is another lab");
    }

    #[test]
    fn a_lab_tab_closed_by_hand_is_reported_and_nothing_is_destroyed() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        let tab = lab_tab_name("c", "a");
        d.tab_opened(&tab);
        // A report from before the tab existed does not count as a closure.
        d.tabs_changed(vec!["Tab #1".into()]);
        assert!(d.notice.is_empty() && !d.pending);
        d.tabs_changed(vec!["Tab #1".into(), tab.clone()]);
        assert!(d.notice.is_empty());
        d.tabs_changed(vec!["Tab #1".into()]);
        assert!(d.notice.contains("fermé") && d.notice.contains("reprenez-le"), "{}", d.notice);
        assert!(d.confirmation.is_none(), "closing a tab asks for no destructive action");
        assert!(d.pending && d.data.is_none(), "the state is read again");
        assert!(d.lab_tabs.is_empty());
    }

    #[test]
    fn a_catalogue_key_acts_on_the_highlighted_catalogue() {
        // Reported 2026-12-12: `linux` highlighted, `u` updated `ardoise`, opened before.
        let mut d = ready_dashboard();
        d.catalog_view = true;
        d.receive(br#"{"schema":1,"selected":"ardoise","catalogs":[{"id":"ardoise","title":"Ardoise","installed":true,"managed":true,"active":true,"description":"","repository":""},{"id":"linux","title":"Linux","installed":true,"managed":true,"active":false,"description":"","repository":""}],"labs":[],"active_lab":null,"resume_lab":null,"account":{"state":"unavailable","portal":""},"error":null}"#);
        assert_eq!(d.cursor, 0);
        assert!(d.key(Key::Down));
        d.request("update");
        assert_eq!(d.confirmation.as_ref().map(|r| r.catalog.as_str()), Some("linux"));
        assert_eq!(d.focused_catalog().map(|c| c.id.as_str()), Some("linux"), "the details show it too");
    }

    #[test]
    fn a_catalogue_with_an_active_lab_is_not_updated() {
        // Reported 2026-12-12: `u` on `linux` was offered while its lab l1-first-terminal
        // was active, because the check read the catalogue opened before (`ardoise`).
        let mut d = ready_dashboard();
        d.catalog_view = true;
        d.receive(br#"{"schema":1,"selected":"ardoise","catalogs":[{"id":"ardoise","title":"Ardoise","installed":true,"managed":true,"active":true,"description":"","repository":""},{"id":"linux","title":"Linux","installed":true,"managed":true,"active":false,"description":"","repository":"","active_lab":"l1-first-terminal"}],"labs":[],"active_lab":null,"resume_lab":null,"account":{"state":"unavailable","portal":""},"error":null}"#);
        assert!(d.key(Key::Down));
        d.request("update");
        assert!(d.confirmation.is_none(), "the host would refuse it");
        assert!(d.notice.contains("nettoyez-le d'abord"), "{}", d.notice);
        // The catalogue opened before has no active lab: it may still be updated.
        assert!(d.key(Key::Up));
        d.request("update");
        assert_eq!(d.confirmation.as_ref().map(|r| r.catalog.as_str()), Some("ardoise"));
    }

    #[test]
    fn a_refused_key_explains_itself() {
        let mut d = Dashboard { allowed: true, lang: "fr".into(), ..Dashboard::default() };
        d.receive(br#"{"schema":1,"selected":"c","catalogs":[{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":""}],"labs":[],"active_lab":null,"resume_lab":null,"account":{"state":"unavailable","portal":""},"error":null}"#);
        d.request("login");
        assert!(d.confirmation.is_none());
        assert!(d.notice.contains("aucun portail"));
    }

    const SETTINGS_481: &[u8] = br#"{"schema":1,"selected":"","catalogs":[],"labs":[],"account":{"state":"unavailable","portal":""},"admin":{"settings":[
        {"key":"logging.level","value":"warning","source":"default","environment":"DSOXLAB_LOG","choices":["debug","info","warning","error"]},
        {"key":"interface.mouse","value":true,"source":"default","environment":"DSOXLAB_IMMERSIVE_MOUSE","choices":["true","false"]},
        {"key":"interface.refresh_interval_seconds","value":60,"source":"default","environment":"DSOXLAB_REFRESH_INTERVAL","choices":[]}
    ],"traces":[]}}"#;

    #[test]
    fn enter_on_a_closed_setting_offers_its_values_instead_of_a_prompt() {
        // #481: a value picked from a closed list is chosen, not typed in the host terminal.
        let mut d = ready_dashboard();
        d.admin_view = Some(AdminView::Settings);
        d.receive(SETTINGS_481);
        assert!(d.key(Key::Enter));
        let req = d.confirmation.as_ref().expect("Enter opens the choice");
        assert_eq!((req.action, req.lab.as_str()), ("config_edit", "logging.level"));
        assert_eq!(d.request_target(req).as_deref(), Some("warning"), "the list starts on the current value");
        assert!(!d.confirm_lines(req, true).iter().any(|(l, _)| l.contains("terminal hôte")),
            "no prompt is announced for a closed list");
        assert!(d.key(Key::Down));
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("error"));
        assert!(d.key(Key::Down));
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("debug"), "the list wraps");
        assert!(d.key(Key::Enter));
        assert!(d.confirmation.is_none() && d.pending, "the chosen value is applied");
    }

    #[test]
    fn a_boolean_setting_is_a_choice_too() {
        let mut d = ready_dashboard();
        d.admin_view = Some(AdminView::Settings);
        d.receive(SETTINGS_481);
        d.admin_cursor = 1;
        d.admin_request("config_edit");
        let req = d.confirmation.as_ref().unwrap();
        assert_eq!(d.request_target(req).as_deref(), Some("true"));
        d.activate(Intent::TargetNext);
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("false"));
    }

    #[test]
    fn a_wide_range_is_still_typed() {
        let mut d = ready_dashboard();
        d.admin_view = Some(AdminView::Settings);
        d.receive(SETTINGS_481);
        d.admin_cursor = 2;
        d.admin_request("config_edit");
        let req = d.confirmation.as_ref().unwrap();
        assert_eq!(d.request_target(req).as_deref(), Some(""), "no value is sent: it is typed");
        assert!(d.confirm_lines(req, true).iter().any(|(l, _)| l.contains("terminal hôte")));
    }

    #[test]
    fn choosing_the_language_switches_the_dashboard_at_once() {
        // #482: the language is a workstation setting, chosen in the list (#481), and the
        // dashboard speaks it at once, as do the commands it starts (DSOXLAB_LANG).
        let mut d = ready_dashboard();
        d.admin_view = Some(AdminView::Settings);
        d.receive(br#"{"schema":1,"selected":"","catalogs":[],"labs":[],"account":{"state":"unavailable","portal":""},"admin":{"settings":[
            {"key":"interface.lang","value":"auto","source":"default","environment":"DSOXLAB_INTERFACE_LANG","choices":["auto","fr","en"]}],"traces":[]}}"#);
        assert_eq!(d.lang, "fr");
        assert!(d.key(Key::Enter));
        assert!(d.key(Key::Down) && d.key(Key::Down));
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("en"));
        assert!(d.key(Key::Enter));
        assert_eq!(d.lang, "en", "the dashboard switches to the chosen language");
    }

    #[test]
    fn auto_keeps_the_current_language_until_the_next_launch() {
        let mut d = ready_dashboard();
        d.admin_view = Some(AdminView::Settings);
        d.receive(br#"{"schema":1,"selected":"","catalogs":[],"labs":[],"account":{"state":"unavailable","portal":""},"admin":{"settings":[
            {"key":"interface.lang","value":"en","source":"user","environment":"DSOXLAB_INTERFACE_LANG","choices":["auto","fr","en"]}],"traces":[]}}"#);
        assert!(d.key(Key::Enter));
        assert!(d.key(Key::Down));
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("auto"));
        assert!(d.key(Key::Enter));
        assert_eq!(d.lang, "fr");
    }

    fn two_providers_snapshot(d: &mut Dashboard, provider: &str) {
        let json = format!(r#"{{"schema":1,"selected":"c","catalogs":[{{"id":"c","title":"C","installed":true,"managed":true,"active":true,"description":"","repository":"","providers":["kvm","incus"],"provider":"{provider}"}}],"labs":[{{"id":"a","title":"Un lab","section":"s","level":"l1","kind":"lab","bloc":1,"skills":[],"difficulty":"","duration":"30m","runtime":"vm","state":"new","best":null,"targets":[{{"id":"rhel","label":"Alma","hosts":["h.lab"]}}]}}],"active_lab":null,"resume_lab":null,"account":{{"state":"unavailable","portal":""}},"error":null}}"#);
        d.receive(json.as_bytes());
        assert!(d.data.is_some(), "snapshot parsed");
    }

    #[test]
    fn s_on_a_vm_lab_without_a_provider_offers_the_choice_first() {
        // #480: a catalogue that declares two providers and has none chosen. `s` used to fail
        // in the pane; it now opens the provider choice, applied by `use --provider`.
        let mut d = ready_dashboard();
        two_providers_snapshot(&mut d, "");
        assert!(d.key(Key::Char('s')));
        let req = d.confirmation.as_ref().expect("s opens the provider choice");
        assert_eq!((req.action, req.catalog.as_str()), ("provider", "c"));
        assert_eq!(d.request_target(req).as_deref(), Some("kvm"));
        assert!(d.notice.contains("provider"), "{}", d.notice);
        assert!(d.key(Key::Down));
        assert_eq!(d.request_target(d.confirmation.as_ref().unwrap()).as_deref(), Some("incus"));
        assert!(d.key(Key::Enter));
        assert!(d.pending, "the choice is applied");
    }

    #[test]
    fn m_changes_the_provider_and_s_starts_once_it_is_chosen() {
        let mut d = ready_dashboard();
        two_providers_snapshot(&mut d, "incus");
        assert!(d.key(Key::Char('m')));
        let req = d.confirmation.as_ref().expect("m opens the provider choice");
        assert_eq!(d.request_target(req).as_deref(), Some("incus"), "the list opens on the current provider");
        d.activate(Intent::Cancel);
        assert!(d.key(Key::Char('s')));
        assert_eq!(d.confirmation.as_ref().map(|r| r.action), Some("start"));
    }

    #[test]
    fn m_is_refused_with_a_reason_on_a_single_provider_catalogue() {
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, false);
        assert!(d.key(Key::Char('m')));
        assert!(d.confirmation.is_none());
        assert!(!d.notice.is_empty());
    }

    #[test]
    fn f10_with_nano_open_in_a_lab_asks_before_quitting() {
        // #479, the course of S04B-03 of the video tutorial: nano open in the lab terminal, F10.
        // Nothing closes without an answer, and the confirmation names the program and the lab.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.quit_requested();
        assert!(d.pending, "F10 asks the host which programs run");
        d.receive_busy(true, br#"{"schema":1,"busy":[{"program":"nano","lab":"l1-choose-distro"}]}"#);
        assert!(!d.quitting, "nothing is closed without an answer");
        let req = d.confirmation.as_ref().expect("a confirmation is shown");
        assert_eq!(req.action, "quit");
        let lines = d.confirm_lines(req, true);
        assert!(lines.iter().any(|(l, _)| l.contains("nano") && l.contains("l1-choose-distro")), "{lines:?}");
        d.confirm();
        assert!(d.quitting, "Enter quits anyway");
    }

    #[test]
    fn f10_with_resting_shells_quits_at_once() {
        // The decision of #447 holds for the common case: no question when nothing runs.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.quit_requested();
        d.receive_busy(true, br#"{"schema":1,"busy":[]}"#);
        assert!(d.quitting && d.confirmation.is_none());
    }

    #[test]
    fn f10_asks_when_the_probe_cannot_answer() {
        // A probe that failed proves nothing: ask, never quit blind.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.quit_requested();
        d.receive_busy(false, b"");
        assert!(!d.quitting);
        assert_eq!(d.confirmation.as_ref().map(|r| r.action), Some("quit"));
        // While another command runs, F10 asks at once.
        let mut d = ready_dashboard();
        lab_snapshot(&mut d, true);
        d.pending = true;
        d.quit_requested();
        assert!(!d.quitting);
        assert_eq!(d.confirmation.as_ref().map(|r| r.action), Some("quit"));
    }
}
