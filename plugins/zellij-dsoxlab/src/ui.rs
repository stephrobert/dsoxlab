//! Small terminal component toolkit. Layout and mouse hit testing share geometry.
//! ANSI is generated exclusively by this module; untrusted text is never markup.

use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Control {
    Mission, Course, Results, Check, Previous, Next, All, Search,
    FindNext, CloseSearch, Help, CloseHelp, Up, Down,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Style {
    Normal, Header, Active, Button, Primary, Disabled, Muted, Good, Bad, Match,
}

impl Style {
    fn ansi(self) -> &'static str {
        match self {
            Self::Normal => "\x1b[0m",
            Self::Header => "\x1b[1;38;5;231;48;5;24m",
            Self::Active => "\x1b[1;38;5;231;48;5;25m",
            Self::Button => "\x1b[38;5;255;48;5;238m",
            Self::Primary => "\x1b[1;38;5;231;48;5;22m",
            Self::Disabled => "\x1b[38;5;250;48;5;236m",
            Self::Muted => "\x1b[2m",
            Self::Good => "\x1b[1;38;5;40m",
            Self::Bad => "\x1b[1;38;5;203m",
            Self::Match => "\x1b[1;38;5;16;48;5;220m",
        }
    }
}

#[derive(Clone, Debug)]
struct Hit {
    row: usize,
    start: usize,
    end: usize,
    control: Control,
    enabled: bool,
}

#[derive(Default)]
pub struct Frame {
    rows: usize,
    cols: usize,
    lines: Vec<String>,
    hits: Vec<Hit>,
    row: usize,
    col: usize,
}

pub fn safe_line(text: &str) -> String {
    text.chars().filter(|c| !c.is_control()
        && !matches!(*c, '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}')).collect()
}

pub fn clip(text: &str, width: usize) -> String {
    let mut used = 0;
    safe_line(text).chars().take_while(|c| {
        used += c.width().unwrap_or(0);
        used <= width
    }).collect()
}

impl Frame {
    pub fn new(rows: usize, cols: usize) -> Self {
        Self { rows, cols, lines: vec![String::new(); rows], ..Self::default() }
    }

    pub fn row(&self) -> usize { self.row }

    pub fn width(&self) -> usize { self.cols }

    pub fn right(&mut self, text: &str, style: Style) {
        let width = UnicodeWidthStr::width(text);
        let padding = self.cols.saturating_sub(self.col.saturating_add(width));
        self.span(&" ".repeat(padding), Style::Normal);
        self.span(text, style);
    }

    pub fn line(&mut self, text: &str, style: Style) {
        self.span(text, style);
        self.newline();
    }

    pub fn span(&mut self, text: &str, style: Style) {
        if self.row >= self.rows || self.col >= self.cols { return; }
        let text = clip(text, self.cols - self.col);
        self.col += UnicodeWidthStr::width(text.as_str());
        self.lines[self.row].push_str(style.ansi());
        self.lines[self.row].push_str(&text);
        self.lines[self.row].push_str("\x1b[0m");
    }

    pub fn newline(&mut self) {
        self.row += 1;
        self.col = 0;
    }

    /// The painted region (including padding) is exactly the clickable region.
    /// A disabled button has geometry but never produces an action.
    pub fn button(&mut self, label: &str, control: Control, style: Style, enabled: bool) {
        if self.cols == 0 { return; }
        let label = format!(" {} ", safe_line(label));
        let width = UnicodeWidthStr::width(label.as_str()).min(self.cols);
        if self.col > 0 && self.col + width > self.cols {
            self.newline();
        }
        if self.row >= self.rows { return; }
        let start = self.col;
        self.span(&label, if enabled { style } else { Style::Disabled });
        self.hits.push(Hit { row: self.row, start, end: self.col, control, enabled });
        self.span(" ", Style::Normal);
    }

    pub fn end_buttons(&mut self) {
        if self.col > 0 { self.newline(); }
    }

    pub fn click(&self, row: isize, col: usize) -> Option<Control> {
        let row = usize::try_from(row).ok()?;
        self.hits.iter().find(|h| h.enabled && h.row == row && col >= h.start && col < h.end)
            .map(|h| h.control)
    }

    pub fn footer(&mut self, text: &str) {
        if self.rows == 0 { return; }
        self.row = self.rows - 1;
        self.col = 0;
        self.lines[self.row].clear();
        self.span(text, Style::Header);
    }

    pub fn ansi(&self) -> String { self.lines.join("\r\n") }

    #[cfg(test)]
    pub fn visible_rows(&self) -> Vec<String> {
        self.lines.iter().map(|line| {
            let mut esc = false;
            line.chars().filter(|c| {
                if *c == '\x1b' { esc = true; return false; }
                if esc { if *c == 'm' { esc = false; } return false; }
                true
            }).collect()
        }).collect()
    }
}

pub fn progress(score: u64, max: u64, width: usize) -> String {
    if max == 0 { return String::new(); }
    let count = ((u128::from(score.min(max)) * width as u128) / u128::from(max)) as usize;
    format!("{}{}", "━".repeat(count), "─".repeat(width - count))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_hitboxes_and_disabled_buttons() {
        let mut f = Frame::new(4, 40);
        f.button("Cours", Control::Course, Style::Active, true);
        f.button("Valider", Control::Check, Style::Primary, false);
        assert_eq!(f.click(0, 0), Some(Control::Course));
        assert_eq!(f.click(0, 6), Some(Control::Course));
        assert_eq!(f.click(0, 7), None);
        assert_eq!(f.click(0, 10), None);
        assert_eq!(f.click(-1, 0), None);
    }

    #[test]
    fn responsive_wrapping_uses_rendered_coordinates() {
        let mut f = Frame::new(5, 10);
        f.button("Mission", Control::Mission, Style::Active, true);
        f.button("Cours", Control::Course, Style::Button, true);
        assert_eq!(f.click(1, 2), Some(Control::Course));
        assert_eq!(f.click(0, 2), Some(Control::Mission));
        assert!(f.visible_rows().iter().all(|l| UnicodeWidthStr::width(l.as_str()) <= 10));
    }

    #[test]
    fn untrusted_text_cannot_emit_terminal_controls() {
        let mut f = Frame::new(2, 20);
        f.line("\x1b[2J\x07\nhello", Style::Normal);
        assert!(!f.ansi().contains("\x1b[2J"));
        assert!(!f.ansi().contains('\x07'));
    }

    #[test]
    fn progress_is_bounded_even_for_large_values() {
        assert_eq!(progress(50, 100, 8), "━━━━────");
        assert_eq!(progress(u64::MAX, 1, 8), "━━━━━━━━");
        assert_eq!(progress(0, 0, 8), "");
    }

    #[test]
    fn wide_text_clips_without_splitting_unicode() {
        assert_eq!(clip("界ab", 3), "界a");
        assert_eq!(clip("界", 1), "");
    }
}
