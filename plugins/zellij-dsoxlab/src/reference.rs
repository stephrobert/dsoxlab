//! Reference screens: the TEXT of every screen at the widths a learner meets, compared with a
//! file kept in the repository.
//!
//! Why it exists. The unit tests check what a screen does; none of them checks how it LOOKS, so
//! a refactor can change a layout and stay green. This test fails on any change of the text, and
//! the failure names the first screen that moved. A change that is wanted is accepted by
//! regenerating the file, and the diff of `tests/reference/ecrans.txt` is then the review:
//!
//!     UPDATE_REFERENCE=1 cargo test --locked reference
//!
//! Colors are not compared (only the characters on screen): a theme change must not need a new
//! reference, and a layout change must.
use super::*;
use crate::dashboard::Dashboard;

const FILE: &str = "tests/reference/ecrans.txt";

const DASHBOARD_SCREENS: [&str; 9] = ["dashboard", "catalogs", "search", "settings", "logs", "confirm", "confirm-clean", "resources", "resources-confirm"];
const DASHBOARD_SIZES: [(usize, usize); 4] = [(36, 120), (30, 100), (22, 70), (16, 46)];

const READER_SCREENS: [&str; 7] = ["course", "challenge", "results", "failed", "header", "footer", "pastebar"];
const READER_SIZES: [(usize, usize); 4] = [(30, 100), (30, 79), (24, 75), (16, 46)];

fn block(title: &str, rows: Vec<String>, out: &mut String) {
    out.push_str(&format!("### {title}\n"));
    for row in rows {
        out.push_str(row.trim_end());
        out.push('\n');
    }
    out.push('\n');
}

fn all_screens() -> String {
    let mut out = String::new();
    for screen in DASHBOARD_SCREENS {
        for (rows, cols) in DASHBOARD_SIZES {
            let rows_text = Dashboard::demo(screen).build(rows, cols).visible_rows();
            block(&format!("dashboard {screen} {cols}x{rows}"), rows_text, &mut out);
        }
    }
    // A lab opened alone (classic) and a lab opened as a tab of the learning workspace (tabs).
    for (layout, chrome, tabs) in [("classic", false, false), ("tabs", true, true)] {
        for screen in READER_SCREENS {
            for (rows, cols) in READER_SIZES {
                let mut ui = demo_reader(screen, Theme::Dark, chrome, tabs, "fr", None);
                block(&format!("reader {layout} {screen} {cols}x{rows}"), ui.build_frame(rows, cols).visible_rows(), &mut out);
            }
        }
    }
    out
}

#[test]
fn every_screen_still_draws_the_same_text() {
    // Blank rows at the very end carry nothing, and the end-of-file hook removes them.
    let now = format!("{}\n", all_screens().trim_end());
    if std::env::var("UPDATE_REFERENCE").is_ok() {
        std::fs::write(FILE, &now).expect("write the reference file");
        return;
    }
    let before = std::fs::read_to_string(FILE)
        .expect("tests/reference/ecrans.txt is missing: run UPDATE_REFERENCE=1 cargo test --locked reference");
    if now == before {
        return;
    }
    // Name the first screen that moved, then its first different line: a diff of 4000 lines
    // tells nobody anything.
    let mut screen = "";
    for (new, old) in now.lines().zip(before.lines()) {
        if new.starts_with("### ") { screen = new; }
        if new != old {
            panic!("{screen}\n  now:    {new:?}\n  before: {old:?}\nAccept it on purpose with UPDATE_REFERENCE=1 cargo test --locked reference");
        }
    }
    panic!("the number of lines changed ({} now, {} before)", now.lines().count(), before.lines().count());
}
