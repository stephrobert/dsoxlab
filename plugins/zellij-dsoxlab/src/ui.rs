//! Small terminal component toolkit. Layout and mouse hit testing share geometry.
//! Ratatui draws widgets into an in-memory Buffer. Only the final transport
//! serializes trusted cell attributes to ANSI for the Zellij WASM renderer.

use std::fmt::Write;
use ratatui::{
    buffer::Buffer,
    layout::Rect,
    style::{Color, Modifier, Style as RatStyle},
    widgets::{Gauge, Paragraph, Scrollbar, ScrollbarOrientation, ScrollbarState, StatefulWidget, Widget},
};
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
    fn rat(self) -> RatStyle {
        let color = Color::Indexed;
        let base = RatStyle::default().fg(Color::Reset).bg(Color::Reset);
        match self {
            Self::Normal => base,
            Self::Header => base.fg(color(231)).bg(color(24)).add_modifier(Modifier::BOLD),
            Self::Active => base.fg(color(231)).bg(color(25)).add_modifier(Modifier::BOLD),
            Self::Button => base.fg(color(255)).bg(color(238)),
            Self::Primary => base.fg(color(231)).bg(color(22)).add_modifier(Modifier::BOLD),
            Self::Disabled => base.fg(color(250)).bg(color(236)),
            Self::Muted => base.add_modifier(Modifier::DIM),
            Self::Good => base.fg(color(40)).add_modifier(Modifier::BOLD),
            Self::Bad => base.fg(color(203)).add_modifier(Modifier::BOLD),
            Self::Match => base.fg(color(16)).bg(color(220)).add_modifier(Modifier::BOLD),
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

pub struct Frame {
    rows: usize,
    cols: usize,
    buffer: Buffer,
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

impl Default for Frame {
    fn default() -> Self { Self::new(0, 0) }
}

impl Frame {
    pub fn new(rows: usize, cols: usize) -> Self {
        // Bound memory use for pathological terminal dimensions.
        let rows = rows.min(512);
        let cols = cols.min(512);
        Self {
            rows, cols, buffer: Buffer::empty(Rect::new(0, 0, cols as u16, rows as u16)),
            hits: Vec::new(), row: 0, col: 0,
        }
    }

    pub fn row(&self) -> usize { self.row }

    pub fn width(&self) -> usize { self.cols }

    /// A native Ratatui scrollbar, drawn in the reserved rightmost cell.
    pub fn scrollbar(&mut self, start: usize, height: usize, total: usize, position: usize) {
        if self.cols == 0 || height < 3 || start >= self.rows || total <= height {
            return;
        }
        let height = height.min(self.rows - start);
        let area = Rect::new((self.cols - 1) as u16, start as u16, 1, height as u16);
        let mut state = ScrollbarState::new(total.saturating_sub(height).saturating_add(1))
            .position(position.min(total.saturating_sub(height)))
            .viewport_content_length(height);
        Scrollbar::new(ScrollbarOrientation::VerticalRight)
            .begin_symbol(Some("▲"))
            .end_symbol(Some("▼"))
            .track_symbol(Some("│"))
            .thumb_symbol("█")
            .style(Style::Muted.rat())
            .render(area, &mut self.buffer, &mut state);
    }

    pub fn line(&mut self, text: &str, style: Style) {
        if style == Style::Header && self.row < self.rows {
            let area = Rect::new(0, self.row as u16, self.cols as u16, 1);
            Paragraph::new(clip(text, self.cols)).style(style.rat()).render(area, &mut self.buffer);
        } else {
            self.span(text, style);
        }
        self.newline();
    }

    pub fn span(&mut self, text: &str, style: Style) {
        if self.row >= self.rows || self.col >= self.cols { return; }
        let text = clip(text, self.cols - self.col);
        let width = UnicodeWidthStr::width(text.as_str());
        if width == 0 { return; }
        let area = Rect::new(self.col as u16, self.row as u16, width as u16, 1);
        Paragraph::new(text).style(style.rat()).render(area, &mut self.buffer);
        self.col += width;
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
        self.hits.retain(|hit| hit.row != self.row);
        self.line(text, Style::Header);
    }

    /// The stock Ratatui Gauge widget is responsible for both geometry and fill.
    pub fn gauge(&mut self, score: u64, max: u64) {
        if max == 0 || self.row >= self.rows || self.cols == 0 { return; }
        let area = Rect::new(0, self.row as u16, self.cols as u16, 1);
        let ratio = score.min(max) as f64 / max as f64;
        Gauge::default()
            .ratio(ratio)
            .label("")
            .gauge_style(RatStyle::default().fg(Color::Indexed(40)).bg(Color::Indexed(236)))
            .use_unicode(true)
            .render(area, &mut self.buffer);
        self.newline();
    }

    /// Zellij invokes render() on demand and consumes complete stdout frames.
    /// No raw mode, terminal cursor queries or Crossterm backend is involved.
    pub fn ansi(&self) -> String {
        let mut output = String::new();
        for row in 0..self.rows {
            if row > 0 { output.push_str("\r\n"); }
            let mut last_style = None;
            let mut col = 0;
            while col < self.cols {
                let cell = &self.buffer[(col as u16, row as u16)];
                let style = (cell.fg, cell.bg, cell.modifier);
                if last_style != Some(style) {
                    output.push_str("\x1b[0m");
                    color_sgr(&mut output, cell.fg, true);
                    color_sgr(&mut output, cell.bg, false);
                    if cell.modifier.contains(Modifier::BOLD) { output.push_str("\x1b[1m"); }
                    if cell.modifier.contains(Modifier::DIM) { output.push_str("\x1b[2m"); }
                    if cell.modifier.contains(Modifier::REVERSED) { output.push_str("\x1b[7m"); }
                    last_style = Some(style);
                }
                let symbol = safe_line(cell.symbol());
                let width = UnicodeWidthStr::width(symbol.as_str()).max(1);
                if symbol.is_empty() { output.push(' '); } else { output.push_str(&symbol); }
                // A wide grapheme occupies its own continuation cell(s).
                col += width;
            }
            output.push_str("\x1b[0m");
        }
        output
    }

    #[cfg(test)]
    pub fn visible_rows(&self) -> Vec<String> {
        (0..self.rows).map(|row| {
            let mut line = String::new();
            let mut col = 0;
            while col < self.cols {
                let symbol = self.buffer[(col as u16, row as u16)].symbol();
                line.push_str(symbol);
                col += UnicodeWidthStr::width(symbol).max(1);
            }
            line
        }).collect()
    }
}

// Encode only typed colors generated by Ratatui, never control text from data.
fn color_sgr(out: &mut String, color: Color, fg: bool) {
    let code = if fg { 38 } else { 48 };
    match color {
        Color::Indexed(n) => { let _ = write!(out, "\x1b[{code};5;{n}m"); }
        Color::Rgb(r, g, b) => { let _ = write!(out, "\x1b[{code};2;{r};{g};{b}m"); }
        // The palette uses Indexed/Reset only. Reset handles the terminal default.
        _ => {}
    }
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
        let mut f = Frame::new(3, 10);
        f.gauge(50, 100);
        assert_eq!(f.row(), 1);
        assert!(f.ansi().contains("\x1b[38;5;40m") || f.ansi().contains("\x1b[48;5;40m"));
        f.gauge(u64::MAX, 1);
        assert_eq!(f.row(), 2);
        f.gauge(0, 0);
        assert_eq!(f.row(), 2);
    }

    #[test]
    fn button_and_header_are_real_ratatui_cells() {
        let mut f = Frame::new(3, 24);
        f.line("DSOXLab", Style::Header);
        f.button("Cours", Control::Course, Style::Active, true);
        assert_eq!(f.buffer[(0, 0)].bg, Color::Indexed(24));
        assert_eq!(f.buffer[(23, 0)].bg, Color::Indexed(24));
        assert_eq!(f.buffer[(0, 1)].bg, Color::Indexed(25));
        assert_eq!(f.click(1, 2), Some(Control::Course));
    }

    #[test]
    fn scrollbar_uses_reserved_column_only() {
        let mut f = Frame::new(8, 24);
        f.line("course", Style::Normal);
        f.scrollbar(0, 7, 100, 40);
        assert_eq!(f.buffer[(0, 0)].symbol(), "c");
        assert_eq!(f.buffer[(23, 0)].symbol(), "▲");
        assert_eq!(f.buffer[(23, 6)].symbol(), "▼");
    }

    #[test]
    fn wide_text_clips_without_splitting_unicode() {
        assert_eq!(clip("界ab", 3), "界a");
        assert_eq!(clip("界", 1), "");
    }
}
