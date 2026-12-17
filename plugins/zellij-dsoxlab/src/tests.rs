use crate::*;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_pane_title_loses_its_key_help() {
        assert_eq!(short_title("Terminal local - F6 colonne / F7 F8 panneau / F10 quitter"), "Terminal local");
        assert_eq!(short_title("bash"), "bash");
    }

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
    fn the_declared_label_is_shown_and_the_id_is_only_a_fallback() {
        // Issue #500: the view built "Blob altere designe" from the id and
        // dropped the label the author wrote, accents included.
        let report = r#"{"check":{"status":"failed","passed":1,"total":2,"score":50,"max_score":100,"output_withheld":false,"criteria":[
            {"id":"blob-altere-designe","label":"Le blob altéré du layout suspect est désigné","state":"unsatisfied"},
            {"id":"layout-oci","label":"","state":"satisfied"}]}}"#;
        let text = rows(&result_lines(&result_view(report.as_bytes(), true).unwrap(), 80, true)).join("\n");
        assert!(text.contains("✗ Le blob altéré du layout suspect est désigné"), "{text}");
        assert!(!text.contains("Blob altere designe"), "{text}");
        assert!(text.contains("✓ Layout oci"), "an empty label falls back to the id: {text}");
    }

    #[test]
    fn a_label_cannot_smuggle_terminal_codes() {
        let report = b"{\"check\":{\"status\":\"passed\",\"passed\":1,\"total\":1,\"score\":100,\"max_score\":100,\"output_withheld\":false,\"criteria\":[\n            {\"id\":\"x\",\"label\":\"Done\\u001b]8;;http://evil\\u0007 here\",\"state\":\"satisfied\"}]}}";
        let text = rows(&result_lines(&result_view(report, false).unwrap(), 80, false)).join("\n");
        assert!(text.contains("Done") && !text.contains("http://evil"), "{text}");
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
        assert!(large[1].contains("⬢ DSOXLab") && large[1].contains("linux-demo"));
        assert!(large[2].starts_with(brand::ICON[2]));
        ui.config.title = "Services systemd".into();
        let titled = ui.build_frame(1, 80).visible_rows();
        assert!(titled[0].contains("⬢ DSOXLab") && titled[0].contains("Services systemd · local"));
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
    fn f9_is_advertised_only_where_it_is_bound() {
        let mut ui = Ui { allowed: true, config: Config { role: "footer".into(), lang: "fr".into(), ..Config::default() }, ..Ui::default() };
        // A lab opened alone keeps F9: its session has exactly one lab to open a terminal for.
        let (_, rows) = rendered(&mut ui, 1, 140);
        assert!(rows[0].contains(" F9  Terminal +"), "{:?}", rows[0]);
        // In the learning workspace the key is unbound, so neither the footer nor the help may promise it.
        ui.config.tabs = true;
        let (_, rows) = rendered(&mut ui, 1, 140);
        assert!(!rows[0].contains("F9"), "{:?}", rows[0]);
        ui.config.role.clear();
        ui.help_open = true;
        let (_, rows) = rendered(&mut ui, 60, 100);
        assert!(!rows.iter().any(|r| r.contains("F9")), "{rows:?}");
        ui.config.tabs = false;
        let (_, rows) = rendered(&mut ui, 60, 100);
        assert!(rows.iter().any(|r| r.contains("F9  nouveau terminal")), "{rows:?}");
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
        assert!(rows[0].starts_with(" ⬢ DSOXLab "));
        assert!(rows[0].contains("Services systemd · ubuntu"));
        // The paste bar is an action like the others, not a full-width blue band.
        ui.config.role = "pastebar".into();
        let (frame, rows) = rendered(&mut ui, 1, 80);
        assert!(rows[0].starts_with(" v  "));
        assert_eq!(frame.click(0, 20), Some(Control::Paste));
    }

    #[test]
    fn the_paste_bar_offers_a_split_only_with_a_session_command() {
        let mut ui = Ui::default();
        ui.config.role = "pastebar".into();
        ui.config.lang = "fr".into();
        // No session command in the layout: the button is shown greyed and does nothing.
        let (frame, rows) = rendered(&mut ui, 1, 80);
        let at = rows[0].find("Scinder le terminal").expect("bouton absent");
        assert_eq!(frame.click(0, at), None);
        ui.config.split_cmd = vec!["bash".into()];
        let (frame, rows) = rendered(&mut ui, 1, 80);
        let at = rows[0].find("Scinder le terminal").unwrap();
        assert_eq!(frame.click(0, at), Some(Control::Split));
        // A narrow pane keeps the button on the single row, with a short label.
        let (frame, rows) = rendered(&mut ui, 1, 36);
        let at = rows[0].find("Scinder").expect("libellé court absent");
        assert_eq!(frame.click(0, at), Some(Control::Split));
    }

    #[test]
    fn the_header_has_a_help_button_at_the_right_end_of_the_band() {
        let mut ui = Ui::default();
        ui.config.role = "header".into();
        ui.config.lang = "fr".into();
        ui.config.lab = "demo".into();
        // Without its own address the header cannot open the help: no button.
        let (_, rows) = rendered(&mut ui, 5, 100);
        assert!(!rows.iter().any(|r| r.contains("Aide")));
        ui.config.self_url = "file:/x/dsoxlab-ui.wasm".into();
        let (frame, rows) = rendered(&mut ui, 5, 100);
        let (row, line) = rows.iter().enumerate().find(|(_, r)| r.contains("Aide")).expect("bouton Aide absent");
        assert!(line.contains("DSOXLab"), "sur la ligne de la bande : {line}");
        let col = unicode_width::UnicodeWidthStr::width(&line[..line.find("Aide").unwrap()]);
        assert_eq!(frame.click(row as isize, col), Some(Control::Help));
        assert!(col > 80, "à droite : colonne {col}");
        // The running version sits just left of the button.
        ui.config.version = "1.2.3".into();
        let (_, rows) = rendered(&mut ui, 5, 100);
        let line = rows.iter().find(|r| r.contains("Aide")).unwrap();
        assert!(line.contains("v1.2.3  ?  Aide"), "{line}");
    }

    #[test]
    fn the_help_pane_shows_the_logo_the_sections_and_a_close_button() {
        let mut ui = Ui::default();
        ui.config.role = "help".into();
        ui.config.lang = "fr".into();
        let (frame, rows) = rendered(&mut ui, 40, 100);
        let text = rows.join("\n");
        assert!(text.contains("Aide de l'espace de formation"));
        assert!(text.contains("Bienvenue dans DSOXLab"));
        assert!(ui.help_max > 0, "l'aide dépasse un écran de 40 lignes : elle défile");
        // Further down, the split section.
        ui.help_scroll = ui.help_max / 2;
        let (_, plus_bas) = rendered(&mut ui, 40, 100);
        assert!(plus_bas.join("\n").contains("Scinder le terminal"));
        ui.help_scroll = 0;
        let (frame, rows) = rendered(&mut ui, 40, 100);
        let (row, line) = rows.iter().enumerate().find(|(_, r)| r.contains("Fermer")).unwrap();
        let col = unicode_width::UnicodeWidthStr::width(&line[..line.find("Fermer").unwrap()]);
        assert_eq!(frame.click(row as isize, col), Some(Control::CloseHelp));
        ui.config.lang = "en".into();
        let (_, rows) = rendered(&mut ui, 40, 100);
        assert!(rows.join("\n").contains("Welcome to DSOXLab"));
    }

    #[test]
    fn the_split_opens_the_lab_session_below_the_focused_terminal() {
        use zellij_tile::prelude::{actions::Action as Zellij, Direction};
        let mut config = Config::default();
        assert!(split_action(&config, "Terminal 2").is_none(), "sans commande, rien à ouvrir");
        config.split_cmd = vec!["ssh".into(), "-F".into(), "/tmp/cfg".into(), "web1.lab".into()];
        config.split_cwd = "/home/student/lab".into();
        let Some(Zellij::NewTiledPane { direction, command: Some(run), pane_name, near_current_pane, .. })
            = split_action(&config, "Terminal 2") else { panic!("pas un NewTiledPane") };
        assert_eq!(direction, Some(Direction::Down));
        assert!(!near_current_pane, "relatif au pane focalisé, pas au plugin");
        assert_eq!(pane_name.as_deref(), Some("Terminal 2"));
        assert_eq!(run.command, PathBuf::from("ssh"));
        assert_eq!(run.args, ["-F", "/tmp/cfg", "web1.lab"]);
        assert_eq!(run.cwd, Some(PathBuf::from("/home/student/lab")));
    }

    #[test]
    fn the_split_targets_the_focused_terminal_else_the_first() {
        // (id, is_plugin, is_focused, is_selectable, is_suppressed)
        let panes = [(7, true, false, false, false), (3, false, false, true, false), (5, false, true, true, false)];
        assert_eq!(split_target(&panes), Some(5));
        let panes = [(7, true, true, true, false), (3, false, false, true, false), (5, false, false, true, false)];
        assert_eq!(split_target(&panes), Some(3));
        assert_eq!(split_target(&[(7, true, true, true, false)]), None);
    }

    #[test]
    fn a_malformed_session_command_offers_no_split() {
        let map = BTreeMap::from([("split_cmd".to_string(), "pas du json".to_string())]);
        assert!(Config::from_map(&map).split_cmd.is_empty());
        let map = BTreeMap::from([("split_cmd".to_string(), r#"["env","A=1","bash"]"#.to_string())]);
        assert_eq!(Config::from_map(&map).split_cmd, ["env", "A=1", "bash"]);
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
    fn declining_a_hint_keeps_the_view_it_was_asked_from() {
        // #473: Esc on the hint question was seen to bring the Course view back, during a
        // capture. The reader must stay on the view the learner was reading.
        for view in [View::Results, View::Challenge] {
            for key in [Key::Esc, Key::Char('n'), Key::Enter] {
                let mut ui = reading("null");
                ui.selected = view;
                ui.hint = Some(HintPopup::Asking(details()));
                assert!(ui.hint_key(key));
                assert_eq!(ui.selected, view, "{key:?} from {view:?}");
                assert!(ui.hint.is_none());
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
