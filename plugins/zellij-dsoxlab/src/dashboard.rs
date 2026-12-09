//! Catalogue explorer. The host owns catalogue discovery, grading, tokens,
//! and all mutations. The WASM keeps a read-only projection and typed intents.
use std::{collections::BTreeMap, path::Path};
use serde::Deserialize;
use crate::{Key, ui::{self, Control, Frame, Style}};
#[cfg(target_arch = "wasm32")]
use zellij_tile::prelude::*;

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
}

#[derive(Clone, Debug, Deserialize)]
struct GitStatus {
    revision: Option<String>, state: String, ahead: Option<u64>, behind: Option<u64>, dirty: Option<bool>,
    #[serde(default)]
    checked_at: Option<String>,
    #[serde(default)]
    check_ok: Option<bool>,
}

impl GitStatus {
    fn check_label(&self, fr: bool) -> String {
        match (&self.checked_at, self.check_ok) {
            (Some(at), Some(ok)) => format!("{} · {at}", if ok {
                if fr { "Vérifié" } else { "Checked" }
            } else {
                if fr { "Échec vérification" } else { "Check failed" }
            }),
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
struct Account { state: String, portal: String }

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
struct SettingRow { key: String, value: serde_json::Value, source: String, environment: String }

#[derive(Clone, Debug, Deserialize)]
struct TraceRow { id: String, size: u64, modified: String }

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum AdminView { Settings, Logs }

#[derive(Clone, Debug, PartialEq, Eq)]
enum Intent {
    Catalogs, Labs, Catalog(usize), Lab(usize), Search, Filter, Refresh,
    Request(&'static str), Confirm, Cancel, TargetNext, TargetPrev,
    Global, GlobalHit(usize), CheckUpdates, Admin(AdminView), AdminRow(usize), AdminAction(&'static str),
}

#[derive(Clone, Debug)]
struct Request {
    action: &'static str,
    catalog: String,
    lab: String,
    target: Option<usize>,
}

#[derive(Default)]
pub struct Dashboard {
    python: String,
    root: String,
    mailbox: String,
    lang: String,
    selected: String,
    focus_lab: String,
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
}

impl Dashboard {
    pub fn from_map(map: &BTreeMap<String, String>) -> Self {
        let get = |key: &str| map.get(key).cloned().unwrap_or_default();
        Self { python: get("python"), root: get("root"), mailbox: get("mailbox"),
            selected: get("selected"), focus_lab: get("focus_lab"), lang: get("lang"), notice: get("notice"),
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

    fn selected_lab(&self) -> Option<&Lab> {
        let i = *self.matches().get(self.cursor)?;
        self.data.as_ref()?.labs.get(i)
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
        if self.catalog_view && self.catalog().is_some_and(|c| c.installed && c.managed) {
            self.command("check-updates", &["check-updates".into(), self.selected.clone()]);
        }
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
        if self.catalog_view && matches!(action, "install_external" | "update_all") {
            if action == "update_all" && !self.data.as_ref().is_some_and(|d| d.catalogs.iter().any(|c| c.installed && c.managed)) { return; }
            let catalog = if action == "update_all" { "@all" } else { "@external" };
            self.confirmation = Some(Request { action, catalog: catalog.into(), lab: String::new(), target: None });
            return;
        }
        let Some(catalog) = self.catalog() else { return };
        let Some(data) = self.data.as_ref() else { return };
        let lab = self.selected_lab();
        let lab_action = matches!(action, "start" | "resume" | "clean" | "guide");
        if lab_action && lab.is_none() { return; }
        let id = lab.map(|l| l.id.as_str()).unwrap_or("");
        let permitted = match action {
            "install" => !catalog.installed,
            "update" | "remove" => catalog.installed && catalog.managed && data.active_lab.is_none() && data.error.is_none(),
            "use" => catalog.installed && catalog.managed,
            "login" => catalog.installed && data.error.is_none() && data.account.state != "unavailable",
            "logout" | "push" => catalog.installed && data.error.is_none() && matches!(data.account.state.as_str(), "local_session" | "expired"),
            "start" => !self.catalog_view && data.active_lab.is_none() && data.error.is_none()
                && lab.is_some_and(|l| l.runtime == "shell" || !l.targets.is_empty()),
            "resume" => !self.catalog_view && data.resume_lab.as_deref() == Some(id),
            "clean" => !self.catalog_view && data.active_lab.as_deref() == Some(id) && data.resume_lab.as_deref() == Some(id),
            "guide" => !self.catalog_view && lab.is_some_and(|l| l.guide_allowed),
            _ => false,
        };
        if permitted {
            self.confirmation = Some(Request { action, catalog: catalog.id.clone(),
                lab: if lab_action { id.to_owned() } else { String::new() },
                target: lab.filter(|l| action == "start" && l.targets.len() == 1).map(|_| 0) });
        }
    }

    fn request_target(&self, req: &Request) -> Option<String> {
        if req.action != "start" { return Some(String::new()); }
        let lab = self.data.as_ref()?.labs.iter().find(|l| l.id == req.lab)?;
        if lab.runtime == "shell" { return Some(String::new()); }
        Some(lab.targets.get(req.target?)?.id.clone())
    }

    fn change_target(&mut self, forward: bool) {
        let Some(req) = &mut self.confirmation else { return };
        if req.action != "start" { return; }
        let count = self.data.as_ref().and_then(|d| d.labs.iter().find(|l| l.id == req.lab)).map_or(0, |l| l.targets.len());
        if count == 0 { return; }
        req.target = Some(match req.target {
            None => if forward { 0 } else { count - 1 },
            Some(i) if forward => (i + 1) % count,
            Some(i) => (i + count - 1) % count,
        });
    }

    fn confirm(&mut self) {
        let Some(req) = self.confirmation.as_ref() else { return };
        let Some(target) = self.request_target(req) else { return };
        let Some(req) = self.confirmation.take() else { return };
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
            self.confirmation = Some(Request { action, catalog: "@admin".into(), lab: item, target: None });
        }
    }

    fn admin_key(&mut self, key: Key) -> bool {
        match key {
            Key::Esc | Key::Char('1') => self.activate(Intent::Catalogs),
            Key::Char('2') => self.activate(Intent::Labs),
            Key::Char('3') => self.activate(Intent::Global),
            Key::Char('4') => self.activate(Intent::Admin(AdminView::Settings)),
            Key::Char('5') => self.activate(Intent::Admin(AdminView::Logs)),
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
        if self.pending || !self.allowed { return; }
        if self.confirmation.is_some() && !matches!(intent, Intent::Confirm | Intent::Cancel | Intent::TargetNext | Intent::TargetPrev) { return; }
        match intent {
            Intent::Admin(view) => { self.admin_view = Some(view); self.global_view = false; self.search = false; self.admin_cursor = 0; }
            Intent::AdminRow(i) => self.admin_cursor = i.min(self.admin_rows().saturating_sub(1)),
            Intent::AdminAction(action) => self.admin_request(action),
            Intent::Global => { self.admin_view = None; self.global_view = true; self.search = false; }
            Intent::GlobalHit(i) => self.open_global_hit(i),
            Intent::Catalogs => { self.admin_view = None; self.global_view = false; self.catalog_view = true; self.cursor = self.data.as_ref().and_then(|d| d.catalogs.iter().position(|c| c.id == self.selected)).unwrap_or(0); self.search = false; }
            Intent::Labs => if self.catalog().is_some_and(|c| c.installed) { self.admin_view = None; self.global_view = false; self.catalog_view = false; self.cursor = 0; self.search = false; },
            Intent::Catalog(i) => {
                if let Some(c) = self.data.as_ref().and_then(|d| d.catalogs.get(i)) {
                    self.selected = c.id.clone();
                    self.catalog_view = true;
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
            Intent::CheckUpdates => self.check_updates(),
            Intent::Request(action) => self.request(action),
            Intent::Confirm => self.confirm(),
            Intent::Cancel => self.confirmation = None,
            Intent::TargetNext => self.change_target(true),
            Intent::TargetPrev => self.change_target(false),
        }
    }

    fn key(&mut self, key: Key) -> bool {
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
            Key::Char('/') => self.activate(Intent::Search),
            Key::Char('f') => self.activate(Intent::Filter),
            Key::Char('R') => self.activate(Intent::Refresh),
            Key::Char('U') => self.activate(Intent::CheckUpdates),
            Key::Char('i') => self.request("install"),
            Key::Char('e') => self.request("install_external"),
            Key::Char('u') => self.request("update"),
            Key::Char('A') => self.request("update_all"),
            Key::Char('d') => self.request("remove"),
            Key::Char('a') => self.request("use"),
            Key::Char('s') => self.request("start"),
            Key::Char('r') => self.request("resume"),
            Key::Char('x') => self.request("clean"),
            Key::Char('g') => self.request("guide"),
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
            Event::Timer(_) => {
                self.timer_armed = false;
                if self.should_refresh() { self.refresh_with("periodic"); }
                self.arm_timer();
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                let Some(kind) = context.get("dashboard") else { return false };
                self.pending = false;
                if code != Some(0) || stdout.len() > 8 * 1024 * 1024 {
                    self.notice = "Action failed / Action en échec".into();
                } else if kind == "snapshot" || kind == "check-updates" || kind == "periodic" {
                    self.receive(&stdout);
                } else if kind == "request" {
                    let valid = serde_json::from_slice::<serde_json::Value>(&stdout).ok()
                        .is_some_and(|v| v["schema"] == 1 && v["accepted"] == true);
                    if valid { quit_zellij(); }
                    else { self.notice = "Invalid handoff / Transfert invalide".into(); }
                }
            }
            Event::Key(key) if key.key_modifiers.iter().all(|m| *m == KeyModifier::Shift) => {
                return self.key(crate::key_of(key.bare_key));
            }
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
                    let index = self.data.as_ref().and_then(|d| matches.iter().position(|i| d.labs[*i].id == self.focus_lab));
                    index.unwrap_or_else(|| self.cursor.min(matches.len().saturating_sub(1)))
                };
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

    pub fn build(&mut self, rows: usize, cols: usize) -> Frame {
        let mut frame = Frame::new(rows, cols);
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
        frame.line(tr(" dsoxlab / Espace de formation", " dsoxlab / Learning workspace"), Style::Header);
        if rows < 16 || cols < 32 {
            frame.line(tr(" Agrandir le terminal", " Enlarge the terminal"), Style::Warn);
            self.actions.clear();
            return frame;
        }
        if self.global_view { return self.build_global(frame, rows, cols); }
        if let Some(req) = &self.confirmation {
            frame.line(tr(" Confirmer l'action", " Confirm action"), Style::H1);
            frame.line(&format!(" {} · {} · {}", req.action, req.catalog, req.lab), Style::Normal);
            if let Some(c) = self.catalog() {
                frame.line(&ui::clip(&c.repository, cols.saturating_sub(2)), Style::Muted);
                if matches!(req.action, "login" | "logout" | "push") {
                    if let Some(d) = &self.data { frame.line(&d.account.portal, Style::Note); }
                }
            }
            if req.action == "remove" || req.action == "clean" {
                frame.line(tr(" Attention : le travail local peut être supprimé.", " Warning: local work may be removed."), Style::Warn);
            }
            if matches!(req.action, "install" | "install_external") {
                frame.line(tr(" Installez uniquement un catalogue de confiance.", " Install only a trusted catalog."), Style::Warn);
            }
            if req.action == "install_external" {
                frame.line(tr(" Vous saisirez l’URL HTTPS dans le terminal hôte.", " Enter the HTTPS URL in the host terminal."), Style::Normal);
            }
            if req.action == "show_log" {
                frame.line(tr(" Trace locale potentiellement sensible. Ne pas partager sans relecture.", " Potentially sensitive local trace. Review before sharing."), Style::Warn);
            }
            if req.action == "config_edit" {
                frame.line(tr(" Saisissez la nouvelle valeur dans le terminal hôte.", " Enter the new value in the host terminal."), Style::Normal);
            }
            if req.action == "update_all" {
                frame.line(tr(" Tous les catalogues gérés, sauf les labs actifs.", " All managed catalogues except active labs."), Style::Warn);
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
                        Self::button(&mut actions, &mut frame, tr("↑ Précédente", "↑ Previous"), Intent::TargetPrev, Style::Button, lab.targets.len() > 1);
                        Self::button(&mut actions, &mut frame, tr("↓ Suivante", "↓ Next"), Intent::TargetNext, Style::Button, lab.targets.len() > 1);
                        frame.end_buttons();
                    }
                }
            }
            frame.newline();
            Self::button(&mut actions, &mut frame, tr(" Confirmer [Entrée]", " Confirm [Enter]"), Intent::Confirm, Style::Primary, self.request_target(req).is_some());
            Self::button(&mut actions, &mut frame, tr(" Annuler [Esc]", " Cancel [Esc]"), Intent::Cancel, Style::Button, true);
            self.actions = actions;
            return frame;
        }
        if let Some(view) = self.admin_view { return self.build_admin(frame, rows, cols, view); }
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Catalogues", "1 Catalogs"), Intent::Catalogs, if self.catalog_view { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, "2 Labs", Intent::Labs, if !self.catalog_view { Style::Active } else { Style::Button }, ready && self.catalog().is_some_and(|c| c.installed));
        Self::button(&mut actions, &mut frame, tr("3 Recherche", "3 Search"), Intent::Global, Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("R Actualiser", "R Refresh"), Intent::Refresh, Style::Button, ready);
        frame.end_buttons();
        Self::button(&mut actions, &mut frame, tr("4 Paramètres", "4 Settings"), Intent::Admin(AdminView::Settings), Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("5 Journaux", "5 Logs"), Intent::Admin(AdminView::Logs), Style::Button, ready);
        frame.end_buttons();
        if self.catalog_view {
            Self::button(&mut actions, &mut frame, tr("e + Catalogue externe", "e + External catalogue"), Intent::Request("install_external"), Style::Button, ready);
            Self::button(&mut actions, &mut frame, tr("A Tout mettre à jour", "A Update all"), Intent::Request("update_all"), Style::Button, ready && self.data.as_ref().is_some_and(|d| d.catalogs.iter().any(|c| c.installed && c.managed)));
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
                let count = rows.saturating_sub(frame.row() + 14).max(1);
                let start = self.cursor.saturating_sub(count - 1);
                for (i, c) in data.catalogs.iter().enumerate().skip(start).take(count) {
                    let state = if c.installed { if c.active { tr("actif", "active") } else { tr("installé", "installed") } }
                        else { tr("disponible", "available") };
                    let progress = c.progress.as_ref().map(|p| format!(" {}/{}", p.passed, p.total)).unwrap_or_else(|| if c.installed { " ?".into() } else { String::new() });
                    let label = ui::clip(&format!("{}  {}  ·  {}{}", if i == self.cursor { "›" } else { " " }, c.title, state, progress), cols.saturating_sub(3));
                    Self::button(&mut actions, &mut frame, &label, Intent::Catalog(i), if i == self.cursor { Style::Active } else { Style::Button }, ready);
                    frame.end_buttons();
                }
                if let Some(c) = catalog {
                    frame.line(&ui::clip(&format!("{} {}", tr("Sélection :", "Selected:"), c.title), cols), Style::H3);
                    if !c.description.is_empty() { frame.line(&ui::clip(&c.description, cols), Style::Muted); }
                    if let Some(git) = &c.git {
                        frame.line(&ui::clip(&format!(" {} : {}", tr("Dernières refs Git locales", "Last fetched Git refs"), git.label(fr)), cols), Style::Muted);
                        frame.line(&ui::clip(&git.check_label(fr), cols), if git.check_ok == Some(false) { Style::Warn } else { Style::Muted });
                    }
                    Self::button(&mut actions, &mut frame, tr("U Vérifier", "U Check"), Intent::CheckUpdates, Style::Button, ready && c.installed && c.managed);
                    Self::button(&mut actions, &mut frame, tr("i Installer", "i Install"), Intent::Request("install"), Style::Primary, ready && !c.installed);
                    Self::button(&mut actions, &mut frame, tr("u Mettre à jour", "u Update"), Intent::Request("update"), Style::Button, ready && c.installed && c.managed && data.active_lab.is_none() && data.error.is_none());
                    Self::button(&mut actions, &mut frame, tr("a Activer", "a Activate"), Intent::Request("use"), Style::Button, ready && c.installed && c.managed);
                    Self::button(&mut actions, &mut frame, tr("d Retirer", "d Remove"), Intent::Request("remove"), Style::Button, ready && c.installed && c.managed && data.active_lab.is_none() && data.error.is_none());
                    frame.end_buttons();
                }
            } else {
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
                Self::button(&mut actions, &mut frame, &format!(" / {}{}", self.query, if self.search { "▏" } else { "" }), Intent::Search, Style::Button, ready);
                Self::button(&mut actions, &mut frame, &format!("f {filter}"), Intent::Filter, Style::Button, ready);
                frame.end_buttons();
                let matches = self.matches();
                frame.line(&format!(" {} {} · {}", matches.len(), tr("labs", "labs"), tr("Titre / état / score", "Title / state / score")), Style::TableHead);
                let count = rows.saturating_sub(frame.row() + 10).max(1);
                let start = self.cursor.saturating_sub(count - 1);
                for (i, index) in matches.iter().enumerate().skip(start).take(count) {
                    let l = &data.labs[*index];
                    let state = match l.state.as_str() {
                        "passed" => "✓", "failed" => "✗", "new" => "○", _ => "?"
                    };
                    let score = l.best.as_ref().map(|s| format!("{}/{}", s.score, s.max)).unwrap_or_else(|| "—".into());
                    let label = ui::clip(&format!("{state} {score:>8}  {}", l.title), cols.saturating_sub(3));
                    let style = if i == self.cursor { Style::Active } else if l.state == "passed" { Style::Good } else if l.state == "failed" { Style::Warn } else { Style::Button };
                    Self::button(&mut actions, &mut frame, &label, Intent::Lab(i), style, ready);
                    frame.end_buttons();
                }
                if let Some(l) = self.selected_lab() {
                    let bloc = l.bloc.map_or(String::new(), |b| format!(" · B{b}"));
                    frame.line(&format!(" {} / {}{} · {} · {}", l.section, l.level, bloc, l.kind, l.duration), Style::Muted);
                    let can_start = data.active_lab.is_none() && data.error.is_none() && (l.runtime == "shell" || !l.targets.is_empty());
                    let can_resume = data.resume_lab.as_deref() == Some(l.id.as_str());
                    Self::button(&mut actions, &mut frame, tr("s Lancer", "s Start"), Intent::Request("start"), Style::Primary, ready && can_start);
                    Self::button(&mut actions, &mut frame, tr("r Reprendre", "r Resume"), Intent::Request("resume"), Style::Button, ready && can_resume);
                    Self::button(&mut actions, &mut frame, "g Guide", Intent::Request("guide"), Style::Button, ready && l.guide_allowed);
                    Self::button(&mut actions, &mut frame, tr("x Nettoyer", "x Clean"), Intent::Request("clean"), Style::Button, ready && can_resume);
                    frame.end_buttons();
                }
                if let Some(active) = &data.active_lab {
                    frame.line(&format!(" {} {active}", tr("Environnement actif :", "Active environment:")), Style::Warn);
                }
            }
            if frame.row() < rows.saturating_sub(2) {
                let account = match data.account.state.as_str() {
                    "local_session" => tr("Session locale valide", "Local session valid"),
                    "expired" => tr("Session à renouveler", "Session needs refresh"),
                    "disconnected" => tr("Non connecté", "Not connected"),
                    _ => tr("Portail indisponible", "Portal unavailable"),
                };
                frame.line(&format!(" {} · {}", account, data.account.portal), Style::Muted);
                let available = ready && data.account.state != "unavailable" && data.error.is_none();
                Self::button(&mut actions, &mut frame, tr("l Connexion", "l Login"), Intent::Request("login"), Style::Button, available);
                Self::button(&mut actions, &mut frame, tr("p Envoyer", "p Push"), Intent::Request("push"), Style::Button, available && matches!(data.account.state.as_str(), "local_session" | "expired"));
                Self::button(&mut actions, &mut frame, tr("o Déconnexion", "o Logout"), Intent::Request("logout"), Style::Button, available && matches!(data.account.state.as_str(), "local_session" | "expired"));
                frame.end_buttons();
            }
        }
        frame.hint_bar(&[("↑↓", tr("Choisir", "Choose"), 0), ("Entrée", tr("Ouvrir", "Open"), 1), ("F10", tr("Quitter", "Quit"), 0)]);
        self.actions = actions;
        frame
    }

    fn build_admin(&mut self, mut frame: Frame, rows: usize, cols: usize, view: AdminView) -> Frame {
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Retour", "1 Back"), Intent::Catalogs, Style::Button, ready);
        Self::button(&mut actions, &mut frame, tr("4 Paramètres", "4 Settings"), Intent::Admin(AdminView::Settings), if view == AdminView::Settings { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, tr("5 Journaux", "5 Logs"), Intent::Admin(AdminView::Logs), if view == AdminView::Logs { Style::Active } else { Style::Button }, ready);
        frame.end_buttons();
        if self.pending {
            frame.line(tr(" Chargement…", " Loading…"), Style::Muted);
        } else if !self.notice.is_empty() { frame.line(&self.notice, Style::Muted); }
        let count = rows.saturating_sub(frame.row() + 6).max(1);
        let start = self.admin_cursor.saturating_sub(count - 1);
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
            Self::button(&mut actions, &mut frame, tr("Entrée Modifier", "Enter Edit"), Intent::AdminAction("config_edit"), Style::Primary, ready && self.admin_rows() > 0);
            Self::button(&mut actions, &mut frame, tr("x Réinitialiser", "x Reset"), Intent::AdminAction("config_reset"), Style::Button, ready && self.admin_rows() > 0);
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
            Self::button(&mut actions, &mut frame, tr("Entrée Lire", "Enter Read"), Intent::AdminAction("show_log"), Style::Primary, ready && self.admin_rows() > 0);
            Self::button(&mut actions, &mut frame, "d Doctor", Intent::AdminAction("doctor"), Style::Button, ready);
            Self::button(&mut actions, &mut frame, "b Support", Intent::AdminAction("support"), Style::Button, ready);
        }
        frame.end_buttons();
        frame.hint_bar(&[("↑↓", tr("Choisir", "Choose"), 0), ("R", tr("Actualiser", "Refresh"), 1), ("Esc", tr("Retour", "Back"), 0)]);
        self.actions = actions;
        frame
    }

    fn build_global(&mut self, mut frame: Frame, rows: usize, cols: usize) -> Frame {
        let mut actions = Vec::new();
        let fr = self.fr();
        let tr = |f: &'static str, e: &'static str| if fr { f } else { e };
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
            let count = rows.saturating_sub(frame.row() + 4).max(1);
            let start = self.global_cursor.saturating_sub(count - 1);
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
        frame.hint_bar(&[("/", tr("Rechercher", "Search"), 0), ("Entrée", tr("Ouvrir", "Open"), 1), ("Esc", tr("Retour", "Back"), 0)]);
        self.actions = actions;
        frame
    }

    #[cfg(target_arch = "wasm32")]
    pub fn render(&mut self, rows: usize, cols: usize) {
        self.frame = self.build(rows.min(512), cols.min(512));
        print!("{}", self.frame.ansi());
    }

    #[cfg(not(target_arch = "wasm32"))]
    pub fn preview(rows: usize, cols: usize) -> String {
        let mut d = Self { lang: "fr".into(), allowed: true, ..Self::default() };
        d.receive(br#"{"schema":1,"selected":"demo","catalogs":[{"id":"demo","title":"DEMONSTRATION Linux","installed":true,"managed":true,"active":true,"description":"Exemple","repository":""}],"labs":[{"id":"a","title":"Services systemd","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":["systemd"],"difficulty":"","duration":"30m","runtime":"shell","state":"passed","best":{"score":100,"max":100}},{"id":"b","title":"Permissions et utilisateurs","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":["chmod"],"difficulty":"","duration":"20m","runtime":"shell","state":"new","best":null}],"active_lab":null,"resume_lab":null,"account":{"state":"disconnected","portal":"example.invalid"},"error":null}"#);
        d.catalog_view = false;
        d.build(rows, cols).ansi()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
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
}
