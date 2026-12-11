//! Small terminal component toolkit. Layout and mouse hit testing share geometry.
//! Ratatui draws widgets into an in-memory Buffer. Only the final transport
//! serializes trusted cell attributes to ANSI for the Zellij WASM renderer.

use std::fmt::Write;
use crate::theme::Theme;
use ratatui::{
    buffer::Buffer,
    layout::{Constraint, Direction, Layout, Rect},
    style::{Color, Modifier, Style as RatStyle},
    text::Line,
    widgets::{Block, BorderType, Clear, Gauge, Paragraph, Scrollbar, ScrollbarOrientation, ScrollbarState, Sparkline, StatefulWidget, Widget},
};
use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Control {
    Challenge, Course, Results, Check, Guide, Help, CloseHelp, Prev, Next, Paste, Search, Filter,
    Hint, HintYes, HintNo, Targets, Terminal(u32), NativeSelection, Dashboard(usize), Retry,
    Split,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Style {
    Normal, Header, Active, Button, Primary, Disabled, Muted, Good, Bad, Match, Key, Hint, Bar,
    // Document styles (Markdown reader).
    H1, H2, H3, Strong, Em, Strike, CodeInline, Code, CodeBar, CodeComment, CodeString, CodeNumber,
    Link, Quote, Note, Tip, Important, Warn, Danger, TableHead, Selected,
    // The copy / paste buttons on a code block's top border.
    CodeCopy, CodePaste,
    // The account state: connected, session to refresh, not connected.
    BadgeOk, BadgeWarn, BadgeBad,
}

impl Style {
    fn rat(self, theme: Theme) -> RatStyle {
        let fg = |n| theme.color(n, true);
        let bg = |n| theme.color(n, false);
        let base = RatStyle::default().fg(theme.foreground()).bg(theme.background());
        match self {
            Self::Normal => base,
            Self::Header => base.bg(bg(24)).add_modifier(Modifier::BOLD),
            Self::Active => base.fg(fg(231)).bg(bg(25)).add_modifier(Modifier::BOLD),
            Self::Button => base.fg(fg(255)).bg(bg(238)),
            Self::Primary => base.fg(fg(231)).bg(bg(22)).add_modifier(Modifier::BOLD),
            Self::Disabled => base.fg(fg(250)).bg(bg(236)),
            Self::Muted => base.add_modifier(Modifier::DIM),
            Self::Good => base.fg(fg(40)).add_modifier(Modifier::BOLD),
            Self::Bad => base.fg(fg(203)).add_modifier(Modifier::BOLD),
            Self::Key => base.fg(fg(16)).bg(bg(114)).add_modifier(Modifier::BOLD),
            Self::Hint => base.fg(fg(252)).bg(bg(238)),
            Self::Bar => base.fg(fg(250)).bg(bg(235)),
            Self::Match => base.fg(fg(16)).bg(bg(220)).add_modifier(Modifier::BOLD),
            Self::H1 => base.fg(fg(117)).add_modifier(Modifier::BOLD),
            Self::H2 => base.fg(fg(111)).add_modifier(Modifier::BOLD),
            Self::H3 => base.fg(fg(183)).add_modifier(Modifier::BOLD),
            Self::Strong => base.add_modifier(Modifier::BOLD),
            Self::Em => base.add_modifier(Modifier::ITALIC),
            Self::Strike => base.add_modifier(Modifier::CROSSED_OUT | Modifier::DIM),
            Self::CodeInline => base.fg(fg(223)).bg(bg(237)),
            Self::Code => base.fg(fg(252)).bg(bg(235)),
            Self::CodeBar => base.fg(fg(75)).bg(bg(235)),
            Self::CodeComment => base.fg(fg(102)).bg(bg(235)).add_modifier(Modifier::ITALIC),
            Self::CodeString => base.fg(fg(150)).bg(bg(235)),
            Self::CodeNumber => base.fg(fg(216)).bg(bg(235)),
            Self::Selected => base.fg(fg(231)).bg(bg(31)).add_modifier(Modifier::BOLD),
            Self::CodeCopy => base.fg(fg(16)).bg(bg(117)).add_modifier(Modifier::BOLD),
            Self::CodePaste => base.fg(fg(16)).bg(bg(114)).add_modifier(Modifier::BOLD),
            Self::BadgeOk => base.fg(fg(16)).bg(bg(114)).add_modifier(Modifier::BOLD),
            Self::BadgeWarn => base.fg(fg(16)).bg(bg(214)).add_modifier(Modifier::BOLD),
            Self::BadgeBad => base.fg(fg(16)).bg(bg(203)).add_modifier(Modifier::BOLD),
            Self::Link => base.fg(fg(75)).add_modifier(Modifier::UNDERLINED),
            Self::Quote => base.fg(fg(245)),
            Self::Note => base.fg(fg(75)).add_modifier(Modifier::BOLD),
            Self::Tip => base.fg(fg(114)).add_modifier(Modifier::BOLD),
            Self::Important => base.fg(fg(141)).add_modifier(Modifier::BOLD),
            Self::Warn => base.fg(fg(214)).add_modifier(Modifier::BOLD),
            Self::Danger => base.fg(fg(203)).add_modifier(Modifier::BOLD),
            Self::TableHead => base.bg(bg(239)).add_modifier(Modifier::BOLD),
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
    theme: Theme,
    hover: Option<(isize, usize)>,
    hits: Vec<Hit>,
    row: usize,
    col: usize,
    // Region bounds: a new line returns to `margin`, content stops at `limit`.
    margin: usize,
    limit: usize,
    // Scrollbar column, first row and height, for click-to-jump.
    bar: Option<(usize, usize, usize)>,
}

pub fn safe_line(text: &str) -> String {
    text.chars().filter(|c| !c.is_control()
        && !matches!(*c, '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}')).collect()
}

/// Drop emoji and pictographs from prose.
///
/// A terminal cell grid cannot size them: the legacy Windows console draws a
/// box, other terminals disagree with Zellij about their width (two cells or
/// one) and the line shifts. Code blocks and inline code keep every character:
/// a command is copied as written. The check marks ✓ ✔ ✗ ✘ stay, the course
/// uses them to say true or false.
pub fn strip_pictographs(text: &str) -> String {
    text.chars().filter(|c| !is_pictograph(*c)).collect()
}

fn is_pictograph(c: char) -> bool {
    matches!(c,
        '\u{1F000}'..='\u{1FAFF}' | '\u{2300}'..='\u{23FF}' | '\u{2600}'..='\u{2712}'
        | '\u{2715}'..='\u{2716}' | '\u{2719}'..='\u{27BF}' | '\u{2B00}'..='\u{2BFF}'
        | '\u{FE0E}' | '\u{FE0F}' | '\u{200D}' | '\u{20E3}')
}

/// Remove terminal control sequences AND their payload from untrusted text.
/// Dropping only ESC would leave the `]8;;url` of an OSC 8 hyperlink visible,
/// which is what showed up as a stray line under the header.
pub fn strip_terminal(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    let mut chars = text.chars().peekable();
    while let Some(c) = chars.next() {
        match c {
            '\u{1b}' => match chars.peek().copied() {
                // CSI: parameters, intermediates, one final byte 0x40..=0x7e.
                Some('[') => {
                    chars.next();
                    for n in chars.by_ref() {
                        if ('\u{40}'..='\u{7e}').contains(&n) { break; }
                    }
                }
                // OSC, DCS, APC, PM, SOS: up to BEL or ST (ESC \).
                Some(']' | 'P' | '_' | '^' | 'X') => {
                    chars.next();
                    while let Some(n) = chars.next() {
                        if n == '\u{7}' { break; }
                        if n == '\u{1b}' {
                            if chars.peek() == Some(&'\\') { chars.next(); }
                            break;
                        }
                    }
                }
                // nF escapes (charset selection `ESC ( B`...): intermediates
                // 0x20..=0x2f, then one final byte.
                Some(c) if (' '..='/').contains(&c) => {
                    while chars.peek().is_some_and(|n| (' '..='/').contains(n)) { chars.next(); }
                    chars.next();
                }
                // Two-byte escape (keypad modes, reset...).
                Some(_) => { chars.next(); }
                None => {}
            },
            '\n' | '\t' => out.push(c),
            c if c.is_control() => {}
            '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}' => {}
            c => out.push(c),
        }
    }
    out
}

/// The visible slice of a list: `room` rows are free and the cursor must stay in view. Returns
/// `(first row to draw, number of rows)`. The list scrolls only when the cursor leaves the slice.
pub fn window(room: usize, cursor: usize) -> (usize, usize) {
    let count = room.max(1);
    (cursor.saturating_sub(count - 1), count)
}

/// The one way to pick a French or an English text: `let tr = translator(fr);` then
/// `tr("Choisir", "Choose")`. Every screen used to define this closure itself.
pub fn translator(fr: bool) -> impl Fn(&'static str, &'static str) -> &'static str + Copy {
    move |french, english| if fr { french } else { english }
}

pub fn clip(text: &str, width: usize) -> String {
    let mut used = 0;
    safe_line(text).chars().take_while(|c| {
        used += c.width().unwrap_or(0);
        used <= width
    }).collect()
}

/// `clip`, with `…` as the last cell when something was cut.
pub fn clip_ellipsis(text: &str, width: usize) -> String {
    let line = safe_line(text);
    if UnicodeWidthStr::width(line.as_str()) <= width { return line; }
    if width == 0 { return String::new(); }
    format!("{}…", clip(&line, width - 1))
}

impl Default for Frame {
    fn default() -> Self { Self::new(0, 0) }
}

impl Frame {
    pub fn new(rows: usize, cols: usize) -> Self {
        Self::themed(rows, cols, Theme::Dark, None)
    }

    pub fn themed(rows: usize, cols: usize, theme: Theme, hover: Option<(isize, usize)>) -> Self {
        // Bound memory use for pathological terminal dimensions.
        let rows = rows.min(512);
        let cols = cols.min(512);
        let area = Rect::new(0, 0, cols as u16, rows as u16);
        let mut buffer = Buffer::empty(area);
        buffer.set_style(area, Style::Normal.rat(theme));
        Self {
            rows, cols, buffer, theme, hover,
            hits: Vec::new(), row: 0, col: 0, margin: 0, limit: cols, bar: None,
        }
    }

    /// Dialog limited to the reader pane. No underlying hit region survives.
    /// Returns false when too little room is available for a readable dialog.
    pub fn confirm_dialog(&mut self, title: &str, lines: &[(String, Style)],
                          yes: &str, no: &str) -> bool {
        if self.rows < 10 || self.cols < 32 { return false; }
        let width = self.cols.saturating_sub(4).min(62) as u16;
        let inner = width.saturating_sub(4) as usize;
        let mut text = Vec::new();
        for (line, style) in lines {
            for part in crate::markdown::wrap_plain(line, inner) {
                text.push((part, *style));
            }
        }
        let height = (text.len() + 5).max(7);
        if height + 2 > self.rows { return false; }
        if UnicodeWidthStr::width(yes) + UnicodeWidthStr::width(no) + 5 > inner { return false; }
        let area = Rect::new((self.cols as u16 - width) / 2,
            ((self.rows - height) / 2) as u16, width, height as u16);
        let shadow = Rect::new(area.x + 1, area.y + 1, area.width, area.height);
        Clear.render(shadow, &mut self.buffer);
        self.buffer.set_style(shadow, Style::Bar.rat(self.theme));
        Clear.render(area, &mut self.buffer);
        self.buffer.set_style(area, Style::Normal.rat(self.theme));
        Block::bordered().border_type(BorderType::Rounded)
            .border_style(Style::H2.rat(self.theme))
            .title(Line::styled(format!(" {} ", clip(title, inner)), Style::H2.rat(self.theme)))
            .render(area, &mut self.buffer);
        self.hits.clear();
        self.bar = None;
        for (i, (line, style)) in text.iter().enumerate() {
            Paragraph::new(clip(line, inner)).style(style.rat(self.theme))
                .render(Rect::new(area.x + 2, area.y + 1 + i as u16, inner as u16, 1), &mut self.buffer);
        }
        let actions = Layout::default().direction(Direction::Horizontal)
            .constraints([Constraint::Length((UnicodeWidthStr::width(yes) + 2) as u16),
                          Constraint::Length(1),
                          Constraint::Length((UnicodeWidthStr::width(no) + 2) as u16),
                          Constraint::Min(0)])
            .split(Rect::new(area.x + 2, area.bottom() - 2, inner as u16, 1));
        for (rect, label, style, control) in [
            (actions[0], yes, Style::Primary, Control::HintYes),
            (actions[2], no, Style::Button, Control::HintNo),
        ] {
            Paragraph::new(format!(" {label} ")).style(style.rat(self.theme)).render(rect, &mut self.buffer);
            self.hits.push(Hit { row: rect.y as usize, start: rect.x as usize,
                end: rect.right() as usize, control, enabled: true });
        }
        true
    }

    /// Rounded panel at an absolute position. Content goes through `region`.
    pub fn panel(&mut self, x: usize, y: usize, w: usize, h: usize,
                 title: &str, right: &str, focused: bool) {
        if w < 6 || h < 3 || x + w > self.cols || y + h > self.rows { return; }
        let area = Rect::new(x as u16, y as u16, w as u16, h as u16);
        let border = if focused { Style::H2 } else { Style::CodeBar };
        let mut block = Block::bordered()
            .border_type(BorderType::Rounded)
            .border_style(border.rat(self.theme).bg(self.theme.background()))
            .title(Line::styled(format!(" {} ", clip(title, w.saturating_sub(8))), Style::H2.rat(self.theme)));
        if !right.is_empty() {
            block = block.title(Line::styled(format!(" {} ", clip(&safe_line(right), w.saturating_sub(8))),
                Style::Muted.rat(self.theme)).right_aligned());
        }
        block.render(area, &mut self.buffer);
    }

    /// Horizontal rule inside a panel.
    pub fn hline(&mut self, x: usize, y: usize, w: usize) {
        if w == 0 || y >= self.rows || x + w > self.cols { return; }
        let area = Rect::new(x as u16, y as u16, w as u16, 1);
        Paragraph::new("─".repeat(w)).style(Style::CodeBar.rat(self.theme)).render(area, &mut self.buffer);
    }

    /// Write inside the rectangle `[col, right)` starting at `row`: new lines and
    /// wrapped buttons return to `col`, nothing is painted beyond `right`.
    pub fn region(&mut self, row: usize, col: usize, right: usize) {
        self.row = row;
        self.col = col;
        self.margin = col;
        self.limit = right.min(self.cols);
    }

    /// Leave a region: the whole frame width is writable again.
    pub fn full_width(&mut self) {
        self.margin = 0;
        self.limit = self.cols;
    }

    pub fn row(&self) -> usize { self.row }

    pub fn width(&self) -> usize { self.cols }

    pub fn height(&self) -> usize { self.rows }

    /// Rounded frame from the current row down to the footer row. Returns the
    /// number of inner rows. Content goes through `inner_line`.
    pub fn boxed(&mut self, title: &str, right: &str) -> usize {
        let top = self.row;
        if self.cols < 6 || top + 3 > self.rows.saturating_sub(1) { return 0; }
        let height = self.rows - 1 - top;
        let area = Rect::new(0, top as u16, self.cols as u16, height as u16);
        let title = clip(title, self.cols.saturating_sub(12));
        let mut block = Block::bordered()
            .border_type(BorderType::Rounded)
            .border_style(Style::CodeBar.rat(self.theme).bg(self.theme.background()))
            .title(Line::styled(format!(" {title} "), Style::H2.rat(self.theme)));
        // Room left for the right-hand text: never over the title, a gap of border between them.
        let room = self.cols.saturating_sub(UnicodeWidthStr::width(title.as_str()) + 10);
        let right = clip_ellipsis(right, room);
        if !right.is_empty() {
            block = block.title(Line::styled(format!(" {right} "), Style::Muted.rat(self.theme)).right_aligned());
        }
        block.render(area, &mut self.buffer);
        self.row = top + 1;
        self.col = 2;
        height - 2
    }

    /// One content line inside `boxed`, one cell of padding on each side.
    pub fn inner_line(&mut self, text: &str, style: Style) {
        if self.row >= self.rows { return; }
        let text = clip(text, self.cols.saturating_sub(4));
        let width = UnicodeWidthStr::width(text.as_str());
        if width > 0 {
            let area = Rect::new(2, self.row as u16, width as u16, 1);
            Paragraph::new(text).style(style.rat(self.theme)).render(area, &mut self.buffer);
        }
        self.row += 1;
        self.col = 0;
    }

    /// One content line made of several styled spans, clipped to the box.
    pub fn inner_spans(&mut self, spans: &[(String, Style)]) {
        if self.row >= self.rows { return; }
        let mut col = 2usize;
        let limit = self.cols.saturating_sub(2);
        for (text, style) in spans {
            if col >= limit { break; }
            let text = clip(text, limit - col);
            let width = UnicodeWidthStr::width(text.as_str());
            if width == 0 { continue; }
            let area = Rect::new(col as u16, self.row as u16, width as u16, 1);
            Paragraph::new(text).style(style.rat(self.theme)).render(area, &mut self.buffer);
            col += width;
        }
        self.row += 1;
        self.col = 0;
    }

    /// Native Ratatui scrollbar drawn over the right border of the box.
    /// `max_scroll + 1` as content length lets the thumb reach both ends.
    pub fn scrollbar(&mut self, start: usize, height: usize, max_scroll: usize, position: usize) {
        if self.cols < 3 || height == 0 || max_scroll == 0 || start + height > self.rows { return; }
        let area = Rect::new((self.cols - 1) as u16, start as u16, 1, height as u16);
        let mut state = ScrollbarState::new(max_scroll + 1)
            .position(position.min(max_scroll))
            .viewport_content_length(height);
        Scrollbar::new(ScrollbarOrientation::VerticalRight)
            .begin_symbol(None)
            .end_symbol(None)
            .track_symbol(None)
            .thumb_symbol("┃")
            .thumb_style(RatStyle::default().fg(self.theme.color(75, true)).add_modifier(Modifier::BOLD))
            .render(area, &mut self.buffer, &mut state);
        self.bar = Some((self.cols - 1, start, height));
    }

    /// Fraction (0..=1) of the document a click on the scrollbar designates.
    pub fn bar_fraction(&self, row: isize, col: usize) -> Option<f64> {
        let (bar_col, top, height) = self.bar?;
        let row = usize::try_from(row).ok()?;
        if col + 1 < bar_col || col > bar_col || row < top || row >= top + height { return None; }
        Some((row - top) as f64 / height.saturating_sub(1).max(1) as f64)
    }

    pub fn line(&mut self, text: &str, style: Style) {
        if style == Style::Header && self.row < self.rows {
            let area = Rect::new(0, self.row as u16, self.cols as u16, 1);
            Paragraph::new(clip(text, self.cols)).style(style.rat(self.theme)).render(area, &mut self.buffer);
        } else {
            self.span(text, style);
        }
        self.newline();
    }

    pub fn span(&mut self, text: &str, style: Style) {
        if self.row >= self.rows || self.col >= self.limit { return; }
        let text = clip(text, self.limit - self.col);
        let width = UnicodeWidthStr::width(text.as_str());
        if width == 0 { return; }
        let area = Rect::new(self.col as u16, self.row as u16, width as u16, 1);
        Paragraph::new(text).style(style.rat(self.theme)).render(area, &mut self.buffer);
        self.col += width;
    }

    pub fn newline(&mut self) {
        self.row += 1;
        self.col = self.margin;
    }

    /// The painted region (including padding) is exactly the clickable region.
    /// A disabled button has geometry but never produces an action.
    pub fn button(&mut self, label: &str, control: Control, style: Style, enabled: bool) {
        if self.cols == 0 { return; }
        if matches!(style, Style::Button | Style::Active | Style::Primary) {
            // Same segmented look as the wide layout's tabs.
            self.tab(label, control, style != Style::Button, enabled);
            return;
        }
        let label = format!(" {} ", safe_line(label));
        let width = UnicodeWidthStr::width(label.as_str()).min(self.limit.saturating_sub(self.margin));
        if self.col > self.margin && self.col + width > self.limit {
            self.newline();
        }
        if self.row >= self.rows { return; }
        let start = self.col;
        let painted = if enabled { style } else { Style::Disabled };
        self.span(&label, painted);
        if enabled && style == Style::Button && self.hover.is_some_and(|(r, c)| r == self.row as isize && c >= start && c < self.col) {
            self.buffer.set_style(Rect::new(start as u16, self.row as u16, (self.col - start) as u16, 1), painted.rat(self.theme).bg(self.theme.hover()).add_modifier(Modifier::BOLD));
        }
        self.hits.push(Hit { row: self.row, start, end: self.col, control, enabled });
        // A plain gap: a drawn edge after a link read as a text cursor.
        self.span(" ", Style::Normal);
    }

    /// The header every screen shares: the product chip, then where the user is.
    pub fn brand_bar(&mut self, context: &str) {
        if self.row >= self.rows { return; }
        // The band fills the region, not the frame: a logo may sit on its left.
        let area = Rect::new(self.margin as u16, self.row as u16, self.limit.saturating_sub(self.margin) as u16, 1);
        Paragraph::new("").style(Style::Header.rat(self.theme)).render(area, &mut self.buffer);
        self.col = self.margin;
        self.span(if self.theme == Theme::Classic { " DSOXLab " } else { " ⬢ DSOXLab " }, Style::Active);
        self.span(&format!("  {} ", safe_line(context)), Style::Header);
        self.newline();
    }

    /// The right end of the brand band: the running version, then one button (help, close).
    /// Dropped when the band is too narrow to keep its title readable.
    pub fn band_end(&mut self, row: usize, version: &str, key: &str, label: &str, control: Control) {
        let version = if version.is_empty() { String::new() } else { format!(" v{} ", safe_line(version)) };
        let version_w = UnicodeWidthStr::width(version.as_str());
        let width = Self::action_width(key, label) + 1;
        let cols = self.cols;
        if cols <= width + version_w + 24 { return; }
        let after = self.row;
        self.region(row, cols - width - version_w, cols);
        if !version.is_empty() { self.span(&version, Style::Header); }
        self.action(key, label, control, true, false);
        self.region(after, 0, cols);
        self.full_width();
    }

    /// One action, drawn the same way everywhere: the key cap of the status
    /// bar, then its label. Cap and label are one click region. An empty label
    /// leaves the cap alone (narrow panes).
    pub fn action(&mut self, key: &str, label: &str, control: Control, enabled: bool, primary: bool) {
        if self.cols == 0 { return; }
        let cap = format!(" {} ", safe_line(key));
        let text = if label.is_empty() { String::new() } else { format!(" {}", safe_line(label)) };
        let width = UnicodeWidthStr::width(cap.as_str()) + UnicodeWidthStr::width(text.as_str());
        if self.col > self.margin && self.col + width > self.limit { self.newline(); }
        if self.row >= self.rows { return; }
        let start = self.col;
        self.span(&cap, if enabled { Style::Key } else { Style::Disabled });
        let label_start = self.col;
        self.span(&text, if !enabled { Style::Muted } else if primary { Style::Strong } else { Style::Normal });
        if enabled && self.col > label_start
            && self.hover.is_some_and(|(r, c)| r == self.row as isize && c >= start && c < self.col) {
            self.buffer.set_style(Rect::new(label_start as u16, self.row as u16, (self.col - label_start) as u16, 1),
                Style::Normal.rat(self.theme).bg(self.theme.hover()));
        }
        self.hits.push(Hit { row: self.row, start, end: self.col, control, enabled });
        self.span(" ", Style::Normal);
    }

    /// Cells `action` needs, gap excluded: lets a caller choose labels that fit one row.
    pub fn action_width(key: &str, label: &str) -> usize {
        UnicodeWidthStr::width(key) + 2 + if label.is_empty() { 0 } else { UnicodeWidthStr::width(label) + 1 }
    }

    /// Segment of a tab bar: the active one carries the accent colour, the others
    /// are dimmed text with no relief. Painted region = clickable region.
    pub fn tab(&mut self, label: &str, control: Control, active: bool, enabled: bool) {
        let label = format!(" {} ", safe_line(label));
        let width = UnicodeWidthStr::width(label.as_str());
        if self.col > self.margin && self.col + width > self.limit { self.newline(); }
        if self.row >= self.rows { return; }
        let start = self.col;
        let style = if !enabled { Style::Disabled } else if active { Style::Active } else { Style::Normal };
        self.span(&label, style);
        if enabled && !active && self.hover.is_some_and(|(r, c)| r == self.row as isize && c >= start && c < self.col) {
            self.buffer.set_style(Rect::new(start as u16, self.row as u16, (self.col - start) as u16, 1),
                style.rat(self.theme).bg(self.theme.hover()));
        }
        self.hits.push(Hit { row: self.row, start, end: self.col, control, enabled });
        self.span(" ", Style::Normal);
    }

    /// A selectable row made of styled spans. The whole row is clickable and a
    /// selected row is painted as one bar, so only glyphs carry a state colour.
    pub fn item(&mut self, spans: &[(String, Style)], control: Control, selected: bool, enabled: bool) {
        if self.row >= self.rows || self.col >= self.limit { return; }
        let (start, width, row) = (self.col, self.limit - self.col, self.row);
        let area = Rect::new(start as u16, row as u16, width as u16, 1);
        let base = if selected { Style::Active } else { Style::Normal };
        Paragraph::new("").style(base.rat(self.theme)).render(area, &mut self.buffer);
        let mut col = start;
        for (text, style) in spans {
            if col >= start + width { break; }
            let text = clip(&safe_line(text), start + width - col);
            let w = UnicodeWidthStr::width(text.as_str());
            if w == 0 { continue; }
            let style = if selected { Style::Active } else if enabled { *style } else { Style::Muted };
            Paragraph::new(text).style(style.rat(self.theme))
                .render(Rect::new(col as u16, row as u16, w as u16, 1), &mut self.buffer);
            col += w;
        }
        if !selected && enabled && self.hover.is_some_and(|(r, c)| r == row as isize && c >= start && c < start + width) {
            self.buffer.set_style(area, Style::Normal.rat(self.theme).bg(self.theme.hover()));
        }
        self.hits.push(Hit { row, start, end: start + width, control, enabled });
        self.newline();
    }

    /// Menu entry: a key cap (the same one the status bar uses) and its label.
    pub fn key_item(&mut self, key: &str, label: &str, control: Control, enabled: bool, primary: bool) {
        let cap = if enabled { Style::Key } else { Style::Disabled };
        let text = if !enabled { Style::Muted } else if primary { Style::Strong } else { Style::Normal };
        self.item(&[(format!(" {key} "), cap), (format!(" {label}"), text)], control, false, enabled);
    }

    /// Gauge with a centred label such as `2/7 · 29 %`.
    pub fn gauge_labeled(&mut self, score: u64, max: u64, label: &str) {
        if max == 0 || self.row >= self.rows || self.limit <= self.margin { return; }
        let area = Rect::new(self.margin as u16, self.row as u16, (self.limit - self.margin) as u16, 1);
        Gauge::default()
            .ratio(score.min(max) as f64 / max as f64)
            .label(label.to_owned())
            .gauge_style(RatStyle::default().fg(self.theme.color(40, true)).bg(self.theme.color(236, false)))
            .use_unicode(true)
            .render(area, &mut self.buffer);
        self.newline();
    }

    pub fn end_buttons(&mut self) {
        if self.col > self.margin { self.newline(); }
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

    /// Zellij-style status bar on the last row: highlighted key, then its label.
    /// `items` are (key, label, priority); when the pane is narrow the lowest
    /// priorities (highest numbers) are dropped, the display order is kept.
    pub fn hint_bar(&mut self, items: &[(&str, &str, u8)]) {
        if self.rows == 0 || self.cols == 0 { return; }
        let row = self.rows - 1;
        self.hits.retain(|hit| hit.row != row);
        let area = Rect::new(0, row as u16, self.cols as u16, 1);
        Paragraph::new("").style(Style::Bar.rat(self.theme)).render(area, &mut self.buffer);
        let width = |k: &str, l: &str| UnicodeWidthStr::width(k) + UnicodeWidthStr::width(l) + 4;
        let mut keep = vec![false; items.len()];
        let mut used = 0;
        let mut order: Vec<usize> = (0..items.len()).collect();
        order.sort_by_key(|&i| items[i].2);
        for i in order {
            let w = width(items[i].0, items[i].1) + 1;
            if used + w <= self.cols { keep[i] = true; used += w; }
        }
        self.row = row;
        self.col = 0;
        for (i, (key, label, _)) in items.iter().enumerate() {
            if !keep[i] { continue; }
            self.span(&format!(" {key} "), Style::Key);
            self.span(&format!(" {label} "), Style::Hint);
            self.span(" ", Style::Bar);
        }
    }

    /// Display measured score percentages without implying a new assessment.
    pub fn score_history(&mut self, values: &[u64]) {
        if values.is_empty() || self.cols < 12 || self.row + 2 >= self.rows.saturating_sub(5) { return; }
        let count = values.len().min(self.cols.saturating_sub(4));
        let area = Rect::new(2, self.row as u16, count as u16, 2);
        Sparkline::default().data(&values[values.len() - count..]).max(100)
            .style(Style::Good.rat(self.theme))
            .render(area, &mut self.buffer);
        self.row += 2;
        self.col = 0;
    }

    /// The stock Ratatui Gauge widget is responsible for both geometry and fill.
    pub fn gauge(&mut self, score: u64, max: u64) {
        if max == 0 || self.row >= self.rows || self.cols == 0 { return; }
        let area = Rect::new(0, self.row as u16, self.cols as u16, 1);
        let ratio = score.min(max) as f64 / max as f64;
        Gauge::default()
            .ratio(ratio)
            .label("")
            .gauge_style(RatStyle::default().fg(self.theme.color(40, true)).bg(self.theme.color(236, false)))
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
                    if cell.modifier.contains(Modifier::ITALIC) { output.push_str("\x1b[3m"); }
                    if cell.modifier.contains(Modifier::UNDERLINED) { output.push_str("\x1b[4m"); }
                    if cell.modifier.contains(Modifier::REVERSED) { output.push_str("\x1b[7m"); }
                    if cell.modifier.contains(Modifier::CROSSED_OUT) { output.push_str("\x1b[9m"); }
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
    fn a_list_window_scrolls_only_when_the_cursor_leaves_it() {
        assert_eq!(window(5, 0), (0, 5));
        assert_eq!(window(5, 4), (0, 5), "the last visible row does not scroll");
        assert_eq!(window(5, 5), (1, 5), "one past the end scrolls by one");
        assert_eq!(window(5, 12), (8, 5));
        assert_eq!(window(0, 3), (3, 1), "no room still shows the cursor row");
    }

    #[test]
    fn a_long_right_text_never_covers_the_box_title() {
        let mut f = Frame::new(10, 50);
        f.boxed("Cours", "Texte envoyé : Terminal local - F6 colonne / F7 F8 panneau / F10 quitter #1");
        let top: String = (0..50u16).map(|x| f.buffer[(x, 0u16)].symbol().to_owned()).collect();
        assert!(top.contains(" Cours "), "{top}");
        assert!(top.contains('…'), "the cut is shown: {top}");
        assert!(top.starts_with("╭ Cours ") && top.ends_with('╮'), "{top}");
    }

    #[test]
    fn clip_ellipsis_only_marks_a_real_cut() {
        assert_eq!(clip_ellipsis("court", 10), "court");
        assert_eq!(clip_ellipsis("abcdef", 4), "abc…");
        assert_eq!(clip_ellipsis("abc", 0), "");
    }

    #[test]
    fn the_translator_picks_one_language() {
        assert_eq!(translator(true)("Choisir", "Choose"), "Choisir");
        assert_eq!(translator(false)("Choisir", "Choose"), "Choose");
    }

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
        f.button("Challenge", Control::Challenge, Style::Active, true);
        f.button("Cours", Control::Course, Style::Button, true);
        assert_eq!(f.click(1, 2), Some(Control::Course));
        assert_eq!(f.click(0, 2), Some(Control::Challenge));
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
        let mut f = Frame::themed(3, 10, Theme::Classic, None);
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
        let mut f = Frame::themed(3, 24, Theme::Classic, None);
        f.line("DSOXLab", Style::Header);
        f.button("Cours", Control::Course, Style::Active, true);
        assert_eq!(f.buffer[(0, 0)].bg, Color::Indexed(24));
        assert_eq!(f.buffer[(23, 0)].bg, Color::Indexed(24));
        assert_eq!(f.buffer[(0, 1)].bg, Color::Indexed(25));
        assert_eq!(f.click(1, 2), Some(Control::Course));
    }

    #[test]
    fn an_action_is_a_key_cap_then_a_label_and_never_a_tab() {
        let mut f = Frame::themed(3, 40, Theme::Dark, None);
        f.action("4", "Valider", Control::Check, true, true);
        f.action("g", "", Control::Guide, false, false);
        let key = Style::Key.rat(Theme::Dark);
        assert_eq!(f.buffer[(1, 0)].bg, key.bg.unwrap());
        assert_ne!(f.buffer[(5, 0)].bg, Style::Active.rat(Theme::Dark).bg.unwrap());
        assert_eq!(f.visible_rows()[0].trim_end(), " 4  Valider  g");
        // Cap and label are one click region; a disabled action never answers.
        assert_eq!(f.click(0, 0), Some(Control::Check));
        assert_eq!(f.click(0, 10), Some(Control::Check));
        assert_eq!(f.click(0, 11), None);
        assert_eq!(f.click(0, 13), None);
        assert_eq!(Frame::action_width("4", "Valider"), 11);
        assert_eq!(Frame::action_width("?", ""), 3);
    }

    #[test]
    fn the_brand_bar_is_the_same_chip_on_a_full_width_band() {
        let mut f = Frame::themed(2, 40, Theme::Dark, None);
        f.brand_bar("Espace de formation");
        let row = &f.visible_rows()[0];
        assert!(row.starts_with(" ⬢ DSOXLab   Espace de formation"));
        assert_eq!(f.buffer[(1, 0)].bg, Style::Active.rat(Theme::Dark).bg.unwrap());
        assert_eq!(f.buffer[(39, 0)].bg, Style::Header.rat(Theme::Dark).bg.unwrap());
        assert_eq!(f.row(), 1);
    }

    #[test]
    fn a_link_button_leaves_no_drawn_edge_behind() {
        let mut f = Frame::themed(2, 40, Theme::Dark, None);
        f.button("Guide : exemple.fr", Control::Guide, Style::Note, true);
        assert!(!f.visible_rows()[0].contains('▏'));
    }

    #[test]
    fn confirm_dialog_replaces_background_actions() {
        let mut frame = Frame::new(24, 70);
        frame.button("Check", Control::Check, Style::Primary, true);
        assert!(frame.confirm_dialog("Hint", &[("Cost: 5 points".into(), Style::Warn)], "Yes", "No"));
        assert!(frame.click(0, 2).is_none());
        assert_eq!(frame.hits.len(), 2);
    }

    #[test]
    fn hover_styles_only_the_enabled_button_and_preserves_geometry() {
        let mut f = Frame::themed(4, 40, Theme::Dark, Some((0, 2)));
        f.button("Cours", Control::Course, Style::Button, true);
        f.button("Valider", Control::Check, Style::Button, false);
        assert_eq!(f.buffer[(2, 0)].bg, Theme::Dark.hover());
        assert_ne!(f.buffer[(10, 0)].bg, Theme::Dark.hover());
        assert_eq!(f.click(0, 2), Some(Control::Course));
        assert_eq!(f.click(0, 10), None);
    }

    #[test]
    fn scrollbar_uses_reserved_column_only() {
        let mut f = Frame::new(8, 24);
        f.line("course", Style::Normal);
        f.scrollbar(0, 7, 93, 40);
        assert_eq!(f.buffer[(0, 0)].symbol(), "c");
        assert!((0..7).any(|row| f.buffer[(23, row)].symbol() == "┃"));
        assert!(f.bar_fraction(0, 23).unwrap() < 0.01);
        assert!(f.bar_fraction(6, 23).unwrap() > 0.99);
        assert_eq!(f.bar_fraction(0, 5), None);
    }

    #[test]
    fn terminal_sequences_are_removed_with_their_payload() {
        // OSC 8 hyperlink: the url must not survive as visible text.
        assert_eq!(strip_terminal("a\x1b]8;;https://x.test\x1b\\lien\x1b]8;;\x1b\\b"), "alienb");
        assert_eq!(strip_terminal("\x1b]0;titre\x07ok"), "ok");
        assert_eq!(strip_terminal("\x1b[1;31mrouge\x1b[0m"), "rouge");
        assert_eq!(strip_terminal("\x1b(Bx"), "x");
        assert_eq!(strip_terminal("tab\tnl\nend\r"), "tab\tnl\nend");
        // An unterminated sequence never hangs nor leaks.
        assert_eq!(strip_terminal("ok\x1b]8;;http://x"), "ok");
    }

    #[test]
    fn spans_keep_their_own_style_and_serialize_italic() {
        let mut f = Frame::new(4, 20);
        f.boxed("t", "");
        f.inner_spans(&[("a".into(), Style::Strong), ("b".into(), Style::Em), ("c".into(), Style::Link)]);
        assert_eq!(f.buffer[(2, 1)].modifier & Modifier::BOLD, Modifier::BOLD);
        assert!(f.ansi().contains("\x1b[3m"));
        assert!(f.ansi().contains("\x1b[4m"));
    }

    #[test]
    fn wide_text_clips_without_splitting_unicode() {
        assert_eq!(clip("界ab", 3), "界a");
        assert_eq!(clip("界", 1), "");
    }

    #[test]
    fn pictographs_leave_prose_but_check_marks_stay() {
        assert_eq!(strip_pictographs("\u{1F527} Avant de commencer"), " Avant de commencer");
        assert_eq!(strip_pictographs("a\u{23CE}b \u{2705}\u{FE0F}c"), "ab c");
        assert_eq!(strip_pictographs("\u{2714} oui \u{2718} non \u{2713}"), "\u{2714} oui \u{2718} non \u{2713}");
        assert_eq!(strip_pictographs("accentué é à ü 界 ─ ▸"), "accentué é à ü 界 ─ ▸");
    }
}
