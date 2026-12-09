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
}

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
}

#[derive(Clone, Debug, Default, Deserialize)]
struct Account { state: String, portal: String }

#[derive(Clone, Debug, Default, Deserialize)]
struct Snapshot {
    schema: u32,
    catalogs: Vec<Catalog>,
    selected: String,
    labs: Vec<Lab>,
    active_lab: Option<String>,
    resume_lab: Option<String>,
    account: Account,
    error: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum Intent {
    Catalogs, Labs, Catalog(usize), Lab(usize), Search, Filter, Refresh,
    Request(&'static str), Confirm, Cancel,
}

#[derive(Clone, Debug)]
struct Request {
    action: &'static str,
    catalog: String,
    lab: String,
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
            catalog_view: get("view") != "labs", ..Self::default() }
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

    fn refresh(&mut self) {
        // Never allow actions using an old catalogue projection while a new one loads.
        if self.pending || !self.allowed || !self.valid() { return; }
        if !self.catalog_view {
            if let Some(lab) = self.selected_lab() { self.focus_lab = lab.id.clone(); }
        }
        self.data = None;
        self.command("snapshot", &["snapshot".into(), self.selected.clone()]);
    }

    fn request(&mut self, action: &'static str) {
        if !self.allowed || self.pending || self.confirmation.is_some() { return; }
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
            "start" => !self.catalog_view && data.active_lab.is_none() && data.error.is_none(),
            "resume" => !self.catalog_view && data.resume_lab.as_deref() == Some(id),
            "clean" => !self.catalog_view && data.active_lab.as_deref() == Some(id) && data.resume_lab.as_deref() == Some(id),
            "guide" => !self.catalog_view && lab.is_some_and(|l| l.guide_allowed),
            _ => false,
        };
        if permitted {
            self.confirmation = Some(Request { action, catalog: catalog.id.clone(),
                lab: if lab_action { id.to_owned() } else { String::new() } });
        }
    }

    fn confirm(&mut self) {
        let Some(req) = self.confirmation.take() else { return };
        self.command("request", &["request".into(), self.mailbox.clone(),
            req.action.into(), req.catalog, req.lab]);
    }

    fn activate(&mut self, intent: Intent) {
        if self.pending || !self.allowed { return; }
        if self.confirmation.is_some() && !matches!(intent, Intent::Confirm | Intent::Cancel) { return; }
        match intent {
            Intent::Catalogs => { self.catalog_view = true; self.cursor = self.data.as_ref().and_then(|d| d.catalogs.iter().position(|c| c.id == self.selected)).unwrap_or(0); self.search = false; }
            Intent::Labs => if self.catalog().is_some_and(|c| c.installed) { self.catalog_view = false; self.cursor = 0; self.search = false; },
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
            Intent::Search => if !self.catalog_view { self.search = true; },
            Intent::Filter => { self.filter = (self.filter + 1) % 5; self.cursor = 0; }
            Intent::Refresh => self.refresh(),
            Intent::Request(action) => self.request(action),
            Intent::Confirm => self.confirm(),
            Intent::Cancel => self.confirmation = None,
        }
    }

    fn key(&mut self, key: Key) -> bool {
        if self.pending || !self.allowed { return false; }
        if self.confirmation.is_some() {
            match key {
                Key::Esc => self.activate(Intent::Cancel),
                Key::Enter => self.activate(Intent::Confirm),
                _ => return false,
            }
            return true;
        }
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
            Key::Char('/') => self.activate(Intent::Search),
            Key::Char('f') => self.activate(Intent::Filter),
            Key::Char('R') => self.activate(Intent::Refresh),
            Key::Char('i') => self.request("install"),
            Key::Char('u') => self.request("update"),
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

    #[cfg(target_arch = "wasm32")]
    pub fn update(&mut self, event: Event) -> bool {
        match event {
            Event::PermissionRequestResult(PermissionStatus::Granted) => {
                self.allowed = true;
                self.refresh();
            }
            Event::PermissionRequestResult(PermissionStatus::Denied) => {
                self.allowed = false;
                self.notice = "Permission refusée / denied".into();
            }
            Event::RunCommandResult(code, stdout, _, context) => {
                let Some(kind) = context.get("dashboard") else { return false };
                self.pending = false;
                if code != Some(0) || stdout.len() > 8 * 1024 * 1024 {
                    self.notice = "Action failed / Action en échec".into();
                } else if kind == "snapshot" {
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
                self.data = Some(data);
                if !self.catalog().is_some_and(|c| c.installed) { self.catalog_view = true; }
                self.cursor = if self.catalog_view {
                    self.data.as_ref().and_then(|d| d.catalogs.iter().position(|c| c.id == self.selected)).unwrap_or(0)
                } else {
                    let matches = self.matches();
                    let index = self.data.as_ref().and_then(|d| matches.iter().position(|i| d.labs[*i].id == self.focus_lab));
                    index.unwrap_or_else(|| self.cursor.min(matches.len().saturating_sub(1)))
                };
                self.focus_lab.clear();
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
            if req.action == "install" {
                frame.line(tr(" Installez uniquement un catalogue de confiance.", " Install only a trusted catalog."), Style::Warn);
            }
            frame.newline();
            Self::button(&mut actions, &mut frame, tr(" Confirmer [Entrée]", " Confirm [Enter]"), Intent::Confirm, Style::Primary, true);
            Self::button(&mut actions, &mut frame, tr(" Annuler [Esc]", " Cancel [Esc]"), Intent::Cancel, Style::Button, true);
            self.actions = actions;
            return frame;
        }
        let ready = self.allowed && !self.pending;
        Self::button(&mut actions, &mut frame, tr("1 Catalogues", "1 Catalogs"), Intent::Catalogs, if self.catalog_view { Style::Active } else { Style::Button }, ready);
        Self::button(&mut actions, &mut frame, "2 Labs", Intent::Labs, if !self.catalog_view { Style::Active } else { Style::Button }, ready && self.catalog().is_some_and(|c| c.installed));
        Self::button(&mut actions, &mut frame, tr("R Actualiser", "R Refresh"), Intent::Refresh, Style::Button, ready);
        frame.end_buttons();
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
                // Fixed room for actions, account and footer.
                let count = rows.saturating_sub(frame.row() + 11).max(1);
                let start = self.cursor.saturating_sub(count - 1);
                for (i, c) in data.catalogs.iter().enumerate().skip(start).take(count) {
                    let state = if c.installed { if c.active { tr("actif", "active") } else { tr("installé", "installed") } }
                        else { tr("disponible", "available") };
                    let label = ui::clip(&format!("{}  {}  ·  {}", if i == self.cursor { "›" } else { " " }, c.title, state), cols.saturating_sub(3));
                    Self::button(&mut actions, &mut frame, &label, Intent::Catalog(i), if i == self.cursor { Style::Active } else { Style::Button }, ready);
                    frame.end_buttons();
                }
                if let Some(c) = catalog {
                    frame.line(&ui::clip(&format!("{} {}", tr("Sélection :", "Selected:"), c.title), cols), Style::H3);
                    if !c.description.is_empty() { frame.line(&ui::clip(&c.description, cols), Style::Muted); }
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
                    let can_start = data.active_lab.is_none() && data.error.is_none();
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

    #[cfg(target_arch = "wasm32")]
    pub fn render(&mut self, rows: usize, cols: usize) {
        self.frame = self.build(rows.min(512), cols.min(512));
        print!("{}", self.frame.ansi());
    }

    #[cfg(not(target_arch = "wasm32"))]
    pub fn preview(rows: usize, cols: usize) -> String {
        let mut d = Self { lang: "fr".into(), allowed: true, ..Self::default() };
        d.receive(br#"{"schema":1,"selected":"demo","catalogs":[{"id":"demo","title":"DEMONSTRATION Linux","installed":true,"managed":true,"active":true,"description":"Exemple","repository":""}],"labs":[{"id":"a","title":"Services systemd","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":["systemd"],"difficulty":"","duration":"30m","state":"passed","best":{"score":100,"max":100}},{"id":"b","title":"Permissions et utilisateurs","section":"linux","level":"l1","kind":"lab","bloc":1,"skills":["chmod"],"difficulty":"","duration":"20m","state":"new","best":null}],"active_lab":null,"resume_lab":null,"account":{"state":"disconnected","portal":"example.invalid"},"error":null}"#);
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
