//! Markdown reader: CommonMark events become styled, wrapped terminal lines.
//!
//! The source is untrusted catalogue text. Terminal control sequences are
//! removed with their payload before parsing, and the only styles that reach
//! the screen are the typed ones of `ui::Style`. Nothing here executes,
//! opens or fetches anything: links and images are shown as text.

use crate::ui::{strip_pictographs, strip_terminal, Style};
use pulldown_cmark::{BlockQuoteKind, CodeBlockKind, Event, HeadingLevel, Options, Parser, Tag, TagEnd};
use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

pub type Span = (String, Style);
pub type DocLine = Vec<Span>;

#[derive(Clone)]
enum Tok {
    Word(String, Style),
    Space,
    Break,
}

enum Level {
    Quote(Style),
    Item { marker: String, used: bool },
}

#[derive(Default)]
struct Table {
    head: Vec<String>,
    rows: Vec<Vec<String>>,
    row: Vec<String>,
    cell: String,
    in_head: bool,
}

/// Where a rendered line comes from, for copying: a line of a code block
/// (`line` = its index in the block's source) or the block's border.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CodeRef {
    pub block: usize,
    pub line: Option<usize>,
}

/// A laid-out document and the code it contains, line by line.
pub struct Doc {
    pub lines: Vec<DocLine>,
    /// Document line index -> code reference.
    pub refs: std::collections::BTreeMap<usize, CodeRef>,
    /// Source lines of each code block, as written (tabs kept).
    pub blocks: Vec<Vec<String>>,
    pub languages: Vec<String>,
}

struct Code {
    lang: String,
    title: String,
    text: String,
}

struct Reader {
    refs: std::collections::BTreeMap<usize, CodeRef>,
    blocks: Vec<Vec<String>>,
    languages: Vec<String>,
    width: usize,
    fr: bool,
    out: Vec<DocLine>,
    levels: Vec<Level>,
    toks: Vec<Tok>,
    styles: Vec<Style>,
    lists: Vec<Option<u64>>,
    heading: Option<HeadingLevel>,
    code: Option<Code>,
    table: Option<Table>,
}

/// A block that shows output or a file, not a command: no copy / paste buttons on it.
fn is_output(lang: &str) -> bool {
    matches!(lang.trim().to_ascii_lowercase().as_str(), "text" | "txt" | "plain" | "plaintext" | "output")
}

/// Language and `title=` of a code fence, empty when not written. The CLI reads
/// them the same way (`src/dsoxlab/reporting/markdown.py`).
fn fence_info(info: &str) -> (String, String) {
    let lang = info.split_whitespace().next().filter(|w| !w.contains('=')).unwrap_or("").to_lowercase();
    let start = info.match_indices("title=")
        .find(|(i, _)| info[..*i].chars().next_back().is_none_or(char::is_whitespace));
    let Some((at, key)) = start else { return (lang, String::new()) };
    let value = &info[at + key.len()..];
    let title = match value.chars().next() {
        // An unclosed quote gives no title: its end is not ours to invent.
        Some(q @ ('"' | '\'')) => value[1..].split_once(q).map_or("", |(t, _)| t),
        _ => value.split_whitespace().next().filter(|_| !value.starts_with(char::is_whitespace)).unwrap_or(""),
    };
    (lang, title.trim().to_owned())
}

fn text_width(text: &str) -> usize {
    UnicodeWidthStr::width(text)
}

/// Render `src` for a text area `width` cells wide.
pub fn render(src: &str, width: usize, fr: bool) -> Vec<DocLine> {
    render_doc(src, width, fr).lines
}

/// Like `render`, with the code blocks a reader may copy from.
pub fn render_doc(src: &str, width: usize, fr: bool) -> Doc {
    let src = strip_terminal(src);
    let options = Options::ENABLE_TABLES | Options::ENABLE_STRIKETHROUGH
        | Options::ENABLE_TASKLISTS | Options::ENABLE_GFM;
    let mut reader = Reader {
        refs: Default::default(), blocks: Vec::new(), languages: Vec::new(),
        width: width.max(12), fr, out: Vec::new(), levels: Vec::new(), toks: Vec::new(),
        styles: Vec::new(), lists: Vec::new(), heading: None, code: None, table: None,
    };
    for event in Parser::new_ext(&src, options) {
        reader.event(event);
    }
    reader.flush();
    while reader.out.last().is_some_and(|l| l.is_empty()) { reader.out.pop(); }
    Doc { lines: reader.out, refs: reader.refs, blocks: reader.blocks, languages: reader.languages }
}

impl Reader {
    fn style(&self) -> Style {
        self.styles.last().copied().unwrap_or(Style::Normal)
    }

    fn in_item(&self) -> bool {
        self.levels.iter().any(|l| matches!(l, Level::Item { .. }))
    }

    /// Prefix spans of the current nesting. With `consume`, an item marker is
    /// used once; later lines of the item get blanks of the same width.
    fn prefix(&mut self, consume: bool) -> (Vec<Span>, usize) {
        let mut spans = Vec::new();
        let mut width = 0;
        for level in &mut self.levels {
            match level {
                Level::Quote(style) => { spans.push(("▎ ".to_owned(), *style)); width += 2; }
                Level::Item { marker, used } => {
                    let w = text_width(marker);
                    if *used || !consume {
                        spans.push((" ".repeat(w), Style::Normal));
                    } else {
                        spans.push((marker.clone(), Style::Muted));
                        *used = true;
                    }
                    width += w;
                }
            }
        }
        (spans, width)
    }

    fn blank(&mut self) {
        if self.out.last().is_some_and(|l| l.is_empty()) || self.out.is_empty() { return; }
        let quotes: Vec<Span> = self.levels.iter().filter_map(|l| match l {
            Level::Quote(s) => Some(("▎ ".to_owned(), *s)),
            Level::Item { .. } => None,
        }).collect();
        // A quoted blank line keeps the bar continuous.
        self.out.push(if self.in_item() { Vec::new() } else { quotes });
    }

    fn push_line(&mut self, content: Vec<Span>) {
        let (mut line, _) = self.prefix(true);
        line.extend(content);
        self.out.push(line);
    }

    fn word(&mut self, text: &str, style: Style) {
        if !text.is_empty() { self.toks.push(Tok::Word(text.to_owned(), style)); }
    }

    fn text(&mut self, text: &str) {
        if let Some(code) = &mut self.code { code.text.push_str(text); return; }
        if let Some(table) = &mut self.table { table.cell.push_str(text); return; }
        let style = self.style();
        let text = strip_pictographs(text);
        let mut word = String::new();
        for c in text.chars() {
            if c.is_whitespace() {
                self.word(&word, style);
                word.clear();
                if !matches!(self.toks.last(), Some(Tok::Space | Tok::Break) | None) {
                    self.toks.push(Tok::Space);
                }
            } else {
                word.push(c);
            }
        }
        self.word(&word, style);
    }

    fn event(&mut self, event: Event<'_>) {
        match event {
            Event::Start(tag) => self.start(tag),
            Event::End(tag) => self.end(tag),
            Event::Text(t) => self.text(&t),
            Event::Code(t) => {
                if let Some(table) = &mut self.table { table.cell.push_str(&t); return; }
                let style = if self.heading.is_some() { self.style() } else { Style::CodeInline };
                self.toks.push(Tok::Word(t.to_string(), style));
            }
            Event::SoftBreak => {
                if self.code.is_none() && !matches!(self.toks.last(), Some(Tok::Space | Tok::Break) | None) {
                    self.toks.push(Tok::Space);
                }
            }
            Event::HardBreak => self.toks.push(Tok::Break),
            Event::Rule => {
                self.flush();
                let (_, p) = self.prefix(false);
                let w = self.width.saturating_sub(p);
                self.push_line(vec![("─".repeat(w), Style::Muted)]);
                self.blank();
            }
            Event::TaskListMarker(done) => {
                self.word(if done { "☑" } else { "☐" }, if done { Style::Good } else { Style::Muted });
                self.toks.push(Tok::Space);
            }
            // Raw HTML, footnotes and math are not rendered: no markup of the
            // catalogue reaches the terminal.
            _ => {}
        }
    }

    fn start(&mut self, tag: Tag<'_>) {
        match tag {
            Tag::Paragraph => self.flush(),
            Tag::Heading { level, .. } => {
                self.flush();
                self.blank();
                let style = match level {
                    HeadingLevel::H1 => Style::H1,
                    HeadingLevel::H2 => Style::H2,
                    _ => Style::H3,
                };
                self.heading = Some(level);
                self.styles.push(style);
                if !matches!(level, HeadingLevel::H1 | HeadingLevel::H2) {
                    self.word("▸", style);
                    self.toks.push(Tok::Space);
                }
            }
            Tag::BlockQuote(kind) => {
                self.flush();
                let (label, style) = self.quote_kind(kind);
                self.levels.push(Level::Quote(style));
                if let Some(label) = label {
                    self.push_line(vec![(label.to_owned(), style)]);
                }
            }
            Tag::CodeBlock(kind) => {
                self.flush();
                let (lang, title) = match kind {
                    CodeBlockKind::Fenced(info) => fence_info(&info),
                    CodeBlockKind::Indented => Default::default(),
                };
                self.code = Some(Code { lang, title, text: String::new() });
            }
            Tag::List(start) => {
                self.flush();
                self.lists.push(start);
            }
            Tag::Item => {
                self.flush();
                let depth = self.lists.len();
                let marker = match self.lists.last_mut() {
                    Some(Some(n)) => { let m = format!("{n}. "); *n += 1; m }
                    _ => ["• ", "◦ ", "▪ "][depth.saturating_sub(1).min(2)].to_owned(),
                };
                self.levels.push(Level::Item { marker, used: false });
            }
            Tag::Table(_) => { self.flush(); self.table = Some(Table::default()); }
            Tag::TableHead => if let Some(t) = &mut self.table { t.in_head = true; },
            Tag::TableRow => if let Some(t) = &mut self.table { t.row.clear(); },
            Tag::TableCell => if let Some(t) = &mut self.table { t.cell.clear(); },
            Tag::Emphasis => if self.heading.is_none() { self.styles.push(Style::Em); },
            Tag::Strong => if self.heading.is_none() { self.styles.push(Style::Strong); },
            Tag::Strikethrough => self.styles.push(Style::Strike),
            Tag::Link { .. } => self.styles.push(Style::Link),
            Tag::Image { .. } => {
                self.word("[image:", Style::Muted);
                self.toks.push(Tok::Space);
                self.styles.push(Style::Muted);
            }
            _ => {}
        }
    }

    fn end(&mut self, tag: TagEnd) {
        match tag {
            TagEnd::Paragraph => {
                self.flush();
                if !self.in_item() { self.blank(); }
            }
            TagEnd::Heading(level) => {
                let rule = match level {
                    HeadingLevel::H1 => Some('═'),
                    HeadingLevel::H2 => Some('─'),
                    _ => None,
                };
                let before = self.out.len();
                self.flush();
                if let Some(ch) = rule {
                    let (_, p) = self.prefix(false);
                    let widest = self.out[before..].iter()
                        .map(|l| l.iter().map(|(t, _)| text_width(t)).sum::<usize>().saturating_sub(p))
                        .max().unwrap_or(0);
                    let w = widest.min(self.width.saturating_sub(p)).max(3);
                    self.push_line(vec![(ch.to_string().repeat(w), Style::Muted)]);
                }
                self.styles.pop();
                self.heading = None;
                self.blank();
            }
            TagEnd::BlockQuote(_) => {
                self.flush();
                self.levels.pop();
                if !self.in_item() && !self.levels.iter().any(|l| matches!(l, Level::Quote(_))) { self.blank(); }
            }
            TagEnd::CodeBlock => {
                if let Some(Code { lang, title, text }) = self.code.take() { self.code_block(&lang, &title, &text); }
                if !self.in_item() { self.blank(); }
            }
            TagEnd::List(_) => {
                self.flush();
                self.lists.pop();
                if self.lists.is_empty() { self.blank(); }
            }
            TagEnd::Item => { self.flush(); self.levels.pop(); }
            TagEnd::TableCell => if let Some(t) = &mut self.table {
                let cell = std::mem::take(&mut t.cell);
                t.row.push(cell);
            },
            TagEnd::TableHead => if let Some(t) = &mut self.table {
                t.head = std::mem::take(&mut t.row);
                t.in_head = false;
            },
            TagEnd::TableRow => if let Some(t) = &mut self.table {
                let row = std::mem::take(&mut t.row);
                if !t.in_head { t.rows.push(row); }
            },
            TagEnd::Table => {
                if let Some(t) = self.table.take() { self.table_block(&t); }
                self.blank();
            }
            TagEnd::Emphasis | TagEnd::Strong => { if self.heading.is_none() { self.styles.pop(); } }
            TagEnd::Strikethrough | TagEnd::Link => { self.styles.pop(); }
            TagEnd::Image => {
                self.styles.pop();
                self.toks.push(Tok::Space);
                self.word("]", Style::Muted);
            }
            _ => {}
        }
    }

    fn quote_kind(&self, kind: Option<BlockQuoteKind>) -> (Option<&'static str>, Style) {
        let fr = self.fr;
        match kind {
            None => (None, Style::Quote),
            Some(BlockQuoteKind::Note) => (Some("Note"), Style::Note),
            Some(BlockQuoteKind::Tip) => (Some(if fr { "Astuce" } else { "Tip" }), Style::Tip),
            Some(BlockQuoteKind::Important) => (Some("Important"), Style::Important),
            Some(BlockQuoteKind::Warning) => (Some(if fr { "Attention" } else { "Warning" }), Style::Warn),
            Some(BlockQuoteKind::Caution) => (Some(if fr { "Danger" } else { "Caution" }), Style::Danger),
        }
    }

    /// Greedy word wrap of the pending inline tokens under the current prefix.
    fn flush(&mut self) {
        if self.toks.is_empty() { return; }
        let toks = std::mem::take(&mut self.toks);
        let (_, prefix_width) = self.prefix(false);
        let avail = self.width.saturating_sub(prefix_width).max(4);

        // Clusters: words glued together, separated by Space or Break.
        let mut lines: Vec<Vec<Span>> = vec![Vec::new()];
        let mut used = 0usize;
        let mut cluster: Vec<Span> = Vec::new();
        let mut pending_space = false;
        let mut place = |cluster: &mut Vec<Span>, pending_space: &mut bool,
                         lines: &mut Vec<Vec<Span>>, used: &mut usize| {
            if cluster.is_empty() { return; }
            let w: usize = cluster.iter().map(|(t, _)| text_width(t)).sum();
            let gap = usize::from(*pending_space && *used > 0);
            if *used > 0 && *used + gap + w > avail {
                lines.push(Vec::new());
                *used = 0;
            } else if gap == 1 {
                let style = match (lines.last().and_then(|l| l.last()), cluster.first()) {
                    (Some((_, a)), Some((_, b))) if a == b && !matches!(a, Style::Link | Style::Normal) => *a,
                    _ => Style::Normal,
                };
                if let Some(l) = lines.last_mut() { l.push((" ".into(), style)); }
                *used += 1;
            }
            // A cluster wider than the line is split by characters.
            for (text, style) in cluster.drain(..) {
                let mut piece = String::new();
                for c in text.chars() {
                    let cw = c.width().unwrap_or(0);
                    if *used + cw > avail {
                        if !piece.is_empty() {
                            if let Some(l) = lines.last_mut() { l.push((std::mem::take(&mut piece), style)); }
                        }
                        lines.push(Vec::new());
                        *used = 0;
                    }
                    piece.push(c);
                    *used += cw;
                }
                if !piece.is_empty() {
                    if let Some(l) = lines.last_mut() { l.push((piece, style)); }
                }
            }
            *pending_space = false;
        };
        for tok in toks {
            match tok {
                Tok::Word(text, style) => cluster.push((text, style)),
                Tok::Space => {
                    place(&mut cluster, &mut pending_space, &mut lines, &mut used);
                    pending_space = true;
                }
                Tok::Break => {
                    place(&mut cluster, &mut pending_space, &mut lines, &mut used);
                    lines.push(Vec::new());
                    used = 0;
                    pending_space = false;
                }
            }
        }
        place(&mut cluster, &mut pending_space, &mut lines, &mut used);
        for line in lines {
            if line.is_empty() && self.out.last().is_some_and(|l| l.is_empty()) { continue; }
            self.push_line(line);
        }
    }

    fn code_block(&mut self, lang: &str, title: &str, code: &str) {
        let (_, p) = self.prefix(false);
        let outer = self.width.saturating_sub(p).max(8);
        let inner = outer.saturating_sub(4).max(4);
        // Two buttons on the top border; dropped when the block is too narrow.
        let chips = [if self.fr { " copier " } else { " copy " }, if self.fr { " coller " } else { " paste " }];
        let chips_width = text_width(chips[0]) + 1 + text_width(chips[1]);
        let fits = |label: &str| outer >= 3 + text_width(label) + if is_output(lang) { 0 } else { chips_width + 2 };
        let mut label = if lang.is_empty() { String::new() } else { format!(" {lang} ") };
        if !title.is_empty() {
            let full = if lang.is_empty() { format!(" {title} ") } else { format!(" {lang} · {title} ") };
            if fits(&full) {
                label = full;
            } else {
                // Too long for the border: above the block, whole, rather than cut
                // (it is often the path to edit) or at the expense of the buttons.
                for line in chunk_spans(vec![(title.to_owned(), Style::Note)], outer) { self.push_line(line); }
            }
        }
        let with_chips = !is_output(lang) && fits(&label);
        let fill = outer.saturating_sub(3 + text_width(&label) + if with_chips { chips_width + 1 } else { 0 }).max(0);
        let block = self.blocks.len();
        self.languages.push(lang.to_owned());
        self.blocks.push(code.trim_end_matches('\n').split('\n').map(str::to_owned).collect());
        self.refs.insert(self.out.len(), CodeRef { block, line: None });
        let mut top = vec![("╭─".into(), Style::CodeBar), (label.clone(), Style::Note), ("─".repeat(fill), Style::CodeBar)];
        if with_chips {
            top.extend([(chips[0].to_owned(), Style::CodeCopy), ("─".into(), Style::CodeBar), (chips[1].to_owned(), Style::CodePaste), ("─".into(), Style::CodeBar)]);
        }
        top.push(("╮".into(), Style::CodeBar));
        self.push_line(top);
        for (index, raw) in code.trim_end_matches('\n').split('\n').enumerate() {
            let raw = raw.replace('\t', "    ");
            for chunk in chunk_spans(highlight(&raw, lang), inner) {
                let used: usize = chunk.iter().map(|(t, _)| text_width(t)).sum();
                let mut line = vec![("│ ".to_owned(), Style::CodeBar)];
                line.extend(chunk);
                line.push((" ".repeat(inner.saturating_sub(used)), Style::Code));
                line.push((" │".to_owned(), Style::CodeBar));
                self.refs.insert(self.out.len(), CodeRef { block, line: Some(index) });
                self.push_line(line);
            }
        }
        self.refs.insert(self.out.len(), CodeRef { block, line: None });
        self.push_line(vec![("╰".into(), Style::CodeBar), ("─".repeat(outer.saturating_sub(2)), Style::CodeBar), ("╯".into(), Style::CodeBar)]);
    }

    fn table_block(&mut self, table: &Table) {
        let cols = table.head.len().max(table.rows.iter().map(Vec::len).max().unwrap_or(0));
        if cols == 0 { return; }
        let (_, p) = self.prefix(false);
        let avail = self.width.saturating_sub(p);
        let cell = |row: &Vec<String>, i: usize| row.get(i).cloned().unwrap_or_default();
        let mut widths: Vec<usize> = (0..cols).map(|i| {
            std::iter::once(&table.head).chain(table.rows.iter())
                .map(|r| text_width(cell(r, i).trim())).max().unwrap_or(1).max(1)
        }).collect();
        let overhead = 3 * cols + 1;
        while widths.iter().sum::<usize>() + overhead > avail {
            let Some((i, w)) = widths.iter().copied().enumerate().max_by_key(|(_, w)| *w) else { break };
            if w <= 3 { break; }
            widths[i] -= 1;
        }
        let border = |l: &str, m: &str, r: &str| -> Vec<Span> {
            let body = widths.iter().map(|w| "─".repeat(w + 2)).collect::<Vec<_>>().join(m);
            vec![(format!("{l}{body}{r}"), Style::Muted)]
        };
        let mut emit = |this: &mut Self, row: &Vec<String>, style: Style| {
            let wrapped: Vec<Vec<String>> = (0..cols)
                .map(|i| wrap_plain(cell(row, i).trim(), widths[i]))
                .collect();
            let height = wrapped.iter().map(Vec::len).max().unwrap_or(1);
            for h in 0..height {
                let mut line: Vec<Span> = vec![("│".into(), Style::Muted)];
                for (i, lines) in wrapped.iter().enumerate() {
                    let text = lines.get(h).cloned().unwrap_or_default();
                    let pad = widths[i].saturating_sub(text_width(&text));
                    line.push((format!(" {text}{} ", " ".repeat(pad)), style));
                    line.push(("│".into(), Style::Muted));
                }
                this.push_line(line);
            }
        };
        self.push_line(border("┌", "┬", "┐"));
        if !table.head.is_empty() {
            emit(self, &table.head, Style::TableHead);
            self.push_line(border("├", "┼", "┤"));
        }
        for row in &table.rows { emit(self, row, Style::Normal); }
        self.push_line(border("└", "┴", "┘"));
    }
}

/// Word wrap of plain text, breaking over-long words by characters.
pub fn wrap_plain(text: &str, width: usize) -> Vec<String> {
    let width = width.max(1);
    let mut lines = vec![String::new()];
    let mut used = 0usize;
    for word in text.split_whitespace() {
        let w = text_width(word);
        if used > 0 && used + 1 + w <= width {
            if let Some(l) = lines.last_mut() { l.push(' '); }
            used += 1;
        } else if used > 0 {
            lines.push(String::new());
            used = 0;
        }
        for c in word.chars() {
            let cw = c.width().unwrap_or(0);
            if used + cw > width { lines.push(String::new()); used = 0; }
            if let Some(l) = lines.last_mut() { l.push(c); }
            used += cw;
        }
    }
    lines
}

/// Cut styled spans into chunks of at most `width` cells.
fn chunk_spans(spans: Vec<Span>, width: usize) -> Vec<Vec<Span>> {
    let mut chunks: Vec<Vec<Span>> = vec![Vec::new()];
    let mut used = 0usize;
    for (text, style) in spans {
        let mut piece = String::new();
        for c in text.chars() {
            let cw = c.width().unwrap_or(0);
            if used + cw > width {
                if !piece.is_empty() {
                    if let Some(last) = chunks.last_mut() { last.push((std::mem::take(&mut piece), style)); }
                }
                chunks.push(Vec::new());
                used = 0;
            }
            piece.push(c);
            used += cw;
        }
        if !piece.is_empty() {
            if let Some(last) = chunks.last_mut() { last.push((piece, style)); }
        }
    }
    chunks
}

/// Light, language-agnostic highlighting: comments, strings, numbers. It is
/// a reading aid, not a lexer; unknown languages stay uncoloured.
fn highlight(line: &str, lang: &str) -> Vec<Span> {
    let hash = matches!(lang, "bash" | "sh" | "shell" | "zsh" | "console" | "yaml" | "yml" | "hcl"
        | "terraform" | "tf" | "toml" | "python" | "py" | "ruby" | "rb" | "dockerfile" | "ini"
        | "conf" | "makefile" | "properties" | "tfvars");
    let slash = matches!(lang, "hcl" | "terraform" | "tf" | "js" | "javascript" | "ts" | "typescript"
        | "go" | "c" | "cpp" | "rust" | "rs" | "java" | "tfvars" | "jsonc");
    let dash = matches!(lang, "sql" | "lua");
    if !(hash || slash || dash || matches!(lang, "json")) {
        return vec![(line.to_owned(), Style::Code)];
    }
    let chars: Vec<char> = line.chars().collect();
    let mut spans: Vec<Span> = Vec::new();
    let mut plain = String::new();
    let mut i = 0usize;
    let flush = |plain: &mut String, spans: &mut Vec<Span>| {
        if !plain.is_empty() { spans.push((std::mem::take(plain), Style::Code)); }
    };
    while i < chars.len() {
        let c = chars[i];
        let at_word_start = i == 0 || chars[i - 1].is_whitespace();
        let comment = (hash && c == '#' && at_word_start)
            || (slash && c == '/' && chars.get(i + 1) == Some(&'/'))
            || (dash && c == '-' && chars.get(i + 1) == Some(&'-'));
        if comment {
            flush(&mut plain, &mut spans);
            spans.push((chars[i..].iter().collect(), Style::CodeComment));
            return spans;
        }
        if c == '"' || c == '\'' {
            if let Some(end) = chars[i + 1..].iter().position(|x| *x == c) {
                flush(&mut plain, &mut spans);
                spans.push((chars[i..=i + 1 + end].iter().collect(), Style::CodeString));
                i += end + 2;
                continue;
            }
        }
        if c.is_ascii_digit() && (i == 0 || !(chars[i - 1].is_alphanumeric() || chars[i - 1] == '_' || chars[i - 1] == '-')) {
            let mut j = i;
            while j < chars.len() && (chars[j].is_ascii_digit() || chars[j] == '.') { j += 1; }
            if chars.get(j).is_none_or(|n| !n.is_alphanumeric() && *n != '_') {
                flush(&mut plain, &mut spans);
                spans.push((chars[i..j].iter().collect(), Style::CodeNumber));
                i = j;
                continue;
            }
        }
        plain.push(c);
        i += 1;
    }
    flush(&mut plain, &mut spans);
    spans
}

#[cfg(test)]
mod tests {
    use super::*;

    fn text(lines: &[DocLine]) -> Vec<String> {
        lines.iter().map(|l| l.iter().map(|(t, _)| t.as_str()).collect::<String>()).collect()
    }

    #[test]
    fn headings_paragraphs_and_inline_styles() {
        let doc = render("# Titre\n\nUn **gras**, de l'*italique* et `code`.\n", 40, true);
        let rows = text(&doc);
        assert_eq!(rows[0], "Titre");
        assert!(rows[1].starts_with('═'));
        assert!(rows[3].starts_with("Un gras, de l'italique et "));
        let styles: Vec<Style> = doc[3].iter().map(|(_, s)| *s).collect();
        assert!(styles.contains(&Style::Strong) && styles.contains(&Style::Em) && styles.contains(&Style::CodeInline));
        assert_eq!(doc[0][0].1, Style::H1);
        // The comma stays glued to the bold word: no stray space.
        assert!(rows[3].contains("gras,"));
    }

    #[test]
    fn nested_and_ordered_lists_keep_their_markers() {
        let rows = text(&render("- un\n  - deux\n- trois\n\n1. a\n2. b\n", 40, true));
        assert!(rows.contains(&"• un".to_owned()));
        assert!(rows.contains(&"  ◦ deux".to_owned()));
        assert!(rows.contains(&"• trois".to_owned()));
        assert!(rows.contains(&"1. a".to_owned()));
        assert!(rows.contains(&"2. b".to_owned()));
    }

    #[test]
    fn long_list_item_hangs_under_its_text() {
        let rows = text(&render("- un texte assez long pour passer sur plusieurs lignes\n", 20, true));
        assert!(rows.len() >= 3);
        assert!(rows[0].starts_with("• "));
        assert!(rows[1].starts_with("  ") && !rows[1].starts_with("• "));
        assert!(rows.iter().all(|r| text_width(r) <= 20));
    }

    #[test]
    fn a_command_block_has_its_own_coloured_copy_and_paste_buttons() {
        let doc = render("```bash\nls -la\n```\n", 60, true);
        let top: Vec<Style> = doc[0].iter().map(|(_, s)| *s).collect();
        assert!(top.contains(&Style::CodeCopy) && top.contains(&Style::CodePaste));
        assert!(!top.contains(&Style::Hint), "the buttons no longer share the grey hint style");
    }

    #[test]
    fn an_output_block_has_no_copy_or_paste_buttons() {
        for lang in ["text", "TXT", "plaintext", "output"] {
            let doc = render(&format!("```{lang}\nPS1='$ '\n```\n"), 60, true);
            let row: String = doc[0].iter().map(|(t, _)| t.as_str()).collect();
            assert!(!row.contains("copier") && !row.contains("coller"), "{lang}: {row}");
        }
    }

    #[test]
    fn code_fence_is_a_panel_with_language_and_highlighting() {
        let doc = render("```bash\nls -la # liste\necho \"salut\" 42\n```\n", 40, true);
        let rows = text(&doc);
        assert!(rows[0].starts_with("╭─ bash "));
        assert!(rows.last().unwrap().starts_with('╰'));
        assert!(rows.iter().all(|r| text_width(r) == 40));
        let styles: Vec<Style> = doc.iter().flatten().map(|(_, s)| *s).collect();
        assert!(styles.contains(&Style::CodeComment));
        assert!(styles.contains(&Style::CodeString));
        assert!(styles.contains(&Style::CodeNumber));
    }

    // Same cases as tests/test_entete_bloc_de_code.py on the CLI side (#494).
    #[test]
    fn the_fence_info_gives_a_language_and_a_title() {
        for (info, lang, title) in [
            ("", "", ""), ("bash", "bash", ""),
            ("text title=\"/etc/exports\"", "text", "/etc/exports"),
            ("text title=\"Extrait de la sortie\"", "text", "Extrait de la sortie"),
            ("ini title='/etc/samba/smb.conf'", "ini", "/etc/samba/smb.conf"),
            ("yaml title=compose.yaml", "yaml", "compose.yaml"),
            ("yaml {2-3} title=\"a.yaml\" showLineNumbers", "yaml", "a.yaml"),
            ("title=\"/etc/fstab\"", "", "/etc/fstab"),
            ("bash subtitle=\"non\"", "bash", ""),
            ("bash title=\"\"", "bash", ""),
            ("bash title=\"/etc/x", "bash", ""),
        ] {
            assert_eq!(fence_info(info), (lang.to_owned(), title.to_owned()), "{info}");
        }
    }

    #[test]
    fn a_titled_block_shows_its_title_on_the_border() {
        let rows = text(&render("```text title=\"/etc/exports\"\n/srv *(ro)\n```\n", 40, true));
        assert!(rows[0].starts_with("╭─ text · /etc/exports ─"), "{}", rows[0]);
        assert!(rows.iter().all(|r| text_width(r) == 40));
    }

    #[test]
    fn a_title_too_long_for_the_border_goes_above_and_keeps_the_buttons() {
        let title = "/etc/systemd/system/un-service-au-nom-assez-long.service";
        let doc = render_doc(&format!("```bash title=\"{title}\"\nls\n```\n"), 40, true);
        let rows = text(&doc.lines);
        let top = rows.iter().position(|r| r.starts_with('╭')).unwrap();
        assert_eq!(rows[..top].iter().map(|r| r.trim()).collect::<String>(), title);
        assert!(rows[top].starts_with("╭─ bash ") && rows[top].contains("copier"));
        assert!(rows.iter().all(|r| text_width(r) <= 40));
        // Copying still maps to the code, not to the title.
        assert_eq!(doc.refs.get(&top), Some(&CodeRef { block: 0, line: None }));
        assert_eq!(doc.refs.get(&(top + 1)), Some(&CodeRef { block: 0, line: Some(0) }));
        assert_eq!(doc.blocks[0], vec!["ls".to_owned()]);
    }

    #[test]
    fn long_code_lines_wrap_without_losing_text() {
        let rows = text(&render("```\nabcdefghijklmnopqrstuvwxyz0123456789\n```\n", 20, true));
        let joined: String = rows.iter().filter(|r| r.starts_with('│'))
            .map(|r| r.trim_start_matches("│ ").trim_end_matches(" │").trim_end().to_owned()).collect();
        assert_eq!(joined, "abcdefghijklmnopqrstuvwxyz0123456789");
        assert!(rows.iter().all(|r| text_width(r) <= 20));
    }

    #[test]
    fn tables_fit_the_width_and_wrap_cells() {
        let md = "| Commande | Rôle |\n|---|---|\n| systemctl status | Affiche l'état détaillé d'un service |\n";
        for width in [24, 40, 80] {
            let rows = text(&render(md, width, true));
            assert!(rows[0].starts_with('┌'), "{rows:?}");
            assert!(rows.iter().all(|r| text_width(r) <= width), "{width}: {rows:?}");
            assert!(rows.iter().any(|r| r.contains("Commande")));
        }
    }

    #[test]
    fn admonitions_get_a_label_and_a_colour() {
        let doc = render("> [!WARNING]\n> Ne pas faire ça.\n", 40, true);
        let rows = text(&doc);
        assert!(rows.iter().any(|r| r.contains("Attention")));
        assert!(doc.iter().flatten().any(|(_, s)| *s == Style::Warn));
        let en = text(&render("> [!TIP]\n> Use it.\n", 40, false));
        assert!(en.iter().any(|r| r.contains("Tip")));
    }

    #[test]
    fn quotes_links_images_and_rules() {
        let rows = text(&render("> cité\n\n[le guide](https://x.test) ![schéma](a.png)\n\n---\n", 40, true));
        assert!(rows[0].starts_with("▎ cité"));
        assert!(rows.iter().any(|r| r.contains("le guide") && !r.contains("https")));
        assert!(rows.iter().any(|r| r.contains("[image: schéma ]")));
        assert!(rows.iter().any(|r| r.starts_with('─')));
    }

    #[test]
    fn catalogue_text_cannot_inject_terminal_sequences_or_html() {
        let doc = render("Salut \x1b]8;;http://evil\x07piège\x1b]8;;\x07 <script>alert(1)</script>\n\n<b>gras</b>\n", 60, true);
        let flat = text(&doc).join("\n");
        assert!(!flat.contains('\x1b') && !flat.contains("evil") && !flat.contains("<b>"));
        assert!(flat.contains("Salut piège"));
    }

    #[test]
    fn task_lists_and_hard_breaks() {
        let rows = text(&render("- [x] fait\n- [ ] à faire\n\nligne un  \nligne deux\n", 40, true));
        assert!(rows.iter().any(|r| r.contains("☑ fait")));
        assert!(rows.iter().any(|r| r.contains("☐ à faire")));
        assert!(rows.contains(&"ligne un".to_owned()) && rows.contains(&"ligne deux".to_owned()));
    }

    #[test]
    fn every_width_stays_inside_the_box() {
        let md = "# Titre long de section\n\n- liste avec `code` et **gras** dans un item vraiment très long\n\n```yaml\nclé: valeur # note\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n";
        for width in [12, 16, 24, 40, 60, 100] {
            let rows = text(&render(md, width, true));
            assert!(rows.iter().all(|r| text_width(r) <= width.max(12)), "{width}: {rows:?}");
        }
    }

    #[test]
    fn emoji_in_titles_and_text_are_dropped_but_code_keeps_them() {
        let doc = render("## \u{1F527} Avant de commencer\n\nUn point \u{1F4DA} utile et `\u{1F527}x`.\n\n```bash\necho \u{1F527}\n```\n", 60, true);
        let text = text(&doc).join("\n");
        let titre = text.lines().find(|l| l.contains("Avant")).unwrap();
        assert_eq!(titre.trim_start(), "Avant de commencer");
        assert!(text.contains("Un point utile"));
        assert!(text.contains("\u{1F527}x"), "inline code is copied as written");
        assert!(text.contains("echo \u{1F527}"), "code blocks are copied as written");
    }
}
