from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from dsoxlab.models.runtime import RuntimeConfig, RuntimeType, Target
from dsoxlab.services import workspace


def _entry(*, installed: bool = True) -> dict[str, object]:
    return {"id": "demo", "title": "demo", "installed": installed, "managed": True,
            "active": True, "description": "", "repository": ""}


def _lab() -> SimpleNamespace:
    return SimpleNamespace(id="lab", title="Example", section="linux", level="l1",
                           lab_type="lab", bloc=1, bloc_order=1, skills=["shell"],
                           difficulty="beginner", estimated_time="30m", is_offered=True,
                           feedback_policy="verdict", exam_passing_score=0, doc_url="https://exemple.fr/guide/",
                           runtime=RuntimeConfig(type=RuntimeType.SHELL))


def test_empty_dashboard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([], {}))
    data = workspace.snapshot()
    assert data["schema"] == 1
    assert data["catalogs"] == []
    assert data["labs"] == []


def test_catalog_install_uses_known_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry(installed=False)], {}))
    assert workspace.command_for("install", "demo") == ["catalog", "add", "demo"]
    with pytest.raises(ValueError):
        workspace.command_for("install", "--force")


def test_start_resume_and_cleanup_are_separate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    assert workspace.command_for("start", "demo", "lab") == [
        "start", "lab", "--immersive", "--lab-home", str(tmp_path),
    ]
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", "lab"))
    with pytest.raises(ValueError, match=r"resume|reprenez"):
        workspace.command_for("start", "demo", "lab")
    # Another lab can be started while this one stays open in its own tab.
    other = _lab()
    other.id = "other"
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab(), other])
    assert workspace.command_for("start", "demo", "other")[:2] == ["start", "other"]
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    with pytest.raises(ValueError, match=r"Clean|Nettoy"):
        workspace.command_for("remove", "demo")
    assert workspace.command_for("resume", "demo", "lab")[0:3] == ["resume", "lab", "--immersive"]
    with pytest.raises(ValueError, match=r"restricted|restreint"):
        workspace.command_for("guide", "demo", "lab")


def test_submit_does_not_make_environment_disposable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "read_context", lambda root: SimpleNamespace(active_lab=None))
    monkeypatch.setattr(workspace, "est_nettoye", lambda root, lab: False)
    monkeypatch.setattr(workspace.reprise, "lire", lambda root: SimpleNamespace(lab="lab"))
    assert workspace._active(tmp_path) == ("lab", None)


def test_verdict_projection_never_returns_score(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    monkeypatch.setattr(workspace, "get_recent_results_by_lab", lambda *args, **kwargs: {
        "lab": [{"score": 50, "max_score": 100, "passed_tests": 1, "total_tests": 2}],
    })
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    monkeypatch.setattr(workspace, "_account", lambda root: {"state": "unavailable", "portal": ""})
    item = workspace.snapshot()["labs"][0]
    assert item["state"] == "failed"
    assert item["best"] is None
    assert item["guide_allowed"] is False
    assert "criteria" not in item


def test_mailbox_is_exclusive_and_never_accepts_arbitrary_command(tmp_path: Path) -> None:
    path = tmp_path / "request.json"
    with pytest.raises(ValueError):
        workspace._request(path, "sh", "demo", "")
    assert not path.exists()
    workspace._request(path, "push", "demo", "")
    assert json.loads(path.read_text()) == {"action": "push", "selected": "demo", "lab": "", "target": ""}
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        workspace._request(path, "remove", "demo", "")


def test_layout_has_dashboard_role(tmp_path: Path) -> None:
    text = workspace._layout(tmp_path / "ui.wasm", tmp_path / "request.json", "demo", "notice")
    assert 'role "dashboard"' in text
    assert 'selected "demo"' in text
    assert text.count("plugin location=") == 1
    assert "command=" not in text


def test_dashboard_layout_carries_the_theme_of_the_lab_tabs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sans `theme`, le tableau de bord restait sombre quand les labs suivaient le thème choisi."""
    from dsoxlab.services import immersive

    monkeypatch.setenv(immersive.VARIABLE_THEME, "light")
    text = workspace._layout(tmp_path / "ui.wasm", tmp_path / "request.json", "demo", "notice")
    assert 'theme "light"' in text
    monkeypatch.setenv(immersive.VARIABLE_THEME, "classic")
    text = workspace._layout(tmp_path / "ui.wasm", tmp_path / "request.json", "demo", "notice")
    assert 'theme "classic"' in text


def test_push_receipt_reports_only_confirmed_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    from dsoxlab.i18n import _load

    monkeypatch.setattr(workspace, "_", lambda key, **params: _load("fr")[key].format(**params))
    receipt = {"schema": 1, "dry_run": False, "added": 3, "duplicates": 2,
               "total": 9, "excluded": {"old": 1}, "written": True}
    assert workspace.push_notice(0, json.dumps(receipt)) == (
        "Envoi confirmé : 3 ajoutées, 2 doublons, 1 écartées, 9 sur le site"
    )
    receipt["written"] = False
    assert workspace.push_notice(0, json.dumps(receipt)).startswith("Déjà à jour")
    assert workspace.push_notice(1, json.dumps(receipt)) == "Envoi échoué (1)"
    receipt["dry_run"] = True
    assert workspace.push_notice(0, json.dumps(receipt)) == "Accusé de réception indisponible"
    assert workspace.push_notice(0, "{}") == "Accusé de réception indisponible"


def test_layout_restores_lab_selection(tmp_path: Path) -> None:
    text = workspace._layout(
        tmp_path / "ui.wasm", tmp_path / "request.json", "demo", "",
        view="labs", focus_lab="lab",
    )
    assert 'view "labs"' in text
    assert 'focus_lab "lab"' in text


def test_target_is_validated_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lab = _lab()
    lab.runtime = RuntimeConfig(type=RuntimeType.VM, targets=[
        Target(name="ubuntu", host="ubuntu.lab"), Target(name="rhel", host="rhel.lab"),
    ])
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "_offered", lambda root: [lab])
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    with pytest.raises(ValueError):
        workspace.command_for("start", "demo", "lab")
    with pytest.raises(ValueError):
        workspace.command_for("start", "demo", "lab", "--other")
    with pytest.raises(ValueError):
        workspace.command_for("start", "demo", "lab", "deleted")
    assert workspace.command_for("start", "demo", "lab", "rhel") == [
        "start", "lab", "--immersive", "--target", "rhel", "--lab-home", str(tmp_path),
    ]
    assert workspace._targets(lab)[0]["hosts"] == ["ubuntu.lab"]


def test_catalog_totals_distinguish_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [_entry(), {**_entry(), "id": "broken"}, {**_entry(installed=False), "id": "remote"}]

    def items(root: Path) -> list[dict[str, str]]:
        if root.name == "broken":
            raise OSError
        return [{"state": "new"}, {"state": "passed"}, {"state": "failed"}, {"state": "unknown"}]

    monkeypatch.setattr(workspace, "_catalog_items", items)
    current = workspace._overview(entries, {"demo": tmp_path, "broken": tmp_path / "broken"}, "demo")
    assert current is not None
    assert entries[0]["progress"] == {
        "total": 4, "attempted": 3, "passed": 1, "failed": 1, "unknown": 1,
    }
    assert entries[1]["progress"] is None
    assert entries[2]["progress"] is None


def test_each_catalogue_carries_its_own_active_lab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The dashboard acts on the highlighted catalogue: it needs that catalogue's
    active lab, not only the selected one's (`u` on linux, 2026-12-12)."""
    entries = [_entry(), {**_entry(), "id": "second"}, {**_entry(installed=False), "id": "remote"}]
    second = tmp_path / "second"
    monkeypatch.setattr(workspace, "_catalog_items", lambda root: [])
    monkeypatch.setattr(workspace, "_active", lambda root: ("l1-lab", None) if root == second else (None, None))
    workspace._overview(entries, {"demo": tmp_path, "second": second}, "demo")
    assert [e["active_lab"] for e in entries] == [None, "l1-lab", None]


def test_target_mailbox_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "request.json"
    workspace._request(path, "start", "demo", "lab", "rhel")
    assert workspace._read_request(path) == ("start", "demo", "lab", "rhel")


def test_global_index_has_catalogue_scope(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [_entry(), {**_entry(), "id": "second"}]
    item = {
        "id": "same", "title": "Services", "section": "linux", "level": "l1",
        "kind": "lab", "skills": ["systemd"], "difficulty": "", "state": "passed",
        "best": {"score": 100, "max": 100}, "targets": [{"id": "private"}],
    }
    monkeypatch.setattr(workspace, "_catalog_items", lambda root: [item])
    index: list[dict[str, object]] = []
    workspace._overview(entries, {"demo": tmp_path, "second": tmp_path / "second"}, "demo", index)
    assert [(hit["catalog"], hit["id"]) for hit in index] == [("demo", "same"), ("second", "same")]
    assert all("best" not in hit and "targets" not in hit for hit in index)


@pytest.mark.parametrize("reference", [
    "http://example.org/repo.git", "file:///tmp/repo", "ext::command",
    "https://user:token@example.org/repo.git", "https://example.org/repo?token=secret",
    "https://example.org/repo#fragment", "https://example.org/", "--force",
    "https://example.org/repo\nother", "https://example.org:99999/repo",
])
def test_external_url_rejects_unsafe_forms(reference: str) -> None:
    with pytest.raises(ValueError):
        workspace.external_reference(reference)


def test_external_install_requires_confirmation(monkeypatch: pytest.MonkeyPatch) -> None:
    reference = "https://example.org/training/catalog.git"
    assert workspace.external_reference(reference) == reference
    assert workspace.command_for("install_external", "@external") == ["catalog", "add"]
    with pytest.raises(ValueError):
        workspace.command_for("install_external", "demo")
    answers = iter([reference, "no"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert workspace._ask_external() is None
    answers = iter([reference, "yes"])
    assert workspace._ask_external() == reference


def test_catalog_refresh_discovers_new_labs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace.catalog_status, "status", lambda root: {"state": "unknown"})
    monkeypatch.setattr(workspace, "_account", lambda root: {"state": "unavailable", "portal": ""})
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    monkeypatch.setattr(workspace, "get_recent_results_by_lab", lambda *args, **kwargs: {})
    labs = [_lab()]
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: list(labs))
    before = workspace.snapshot("demo")
    new = _lab()
    new.id = "new-lab"
    labs.append(new)
    after = workspace.snapshot("demo")
    assert before["catalogs"][0]["progress"]["total"] == 1
    assert after["catalogs"][0]["progress"]["total"] == 2
    assert {item["id"] for item in after["labs"]} == {"lab", "new-lab"}
    assert {item["id"] for item in after["search_index"]} == {"lab", "new-lab"}


def test_local_refresh_never_fetches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    calls: list[Path] = []
    monkeypatch.setattr(workspace.catalog_status, "fetch", lambda root: calls.append(root) or True)
    monkeypatch.setattr(workspace.catalog_status, "status", lambda root: {"state": "current"})
    monkeypatch.setattr(workspace, "_catalog_items", lambda root: [])
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    monkeypatch.setattr(workspace, "_account", lambda root: {"state": "unavailable", "portal": ""})
    workspace.snapshot("demo")
    assert calls == []
    assert workspace._check_updates("demo")["remote_checked"] is True
    assert calls == [tmp_path]


def test_catalog_update_reports_real_inventory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "command_for", lambda *args: ["catalog", "update", "demo"])
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    inventories = iter([{"old", "kept"}, {"kept", "new"}])
    monkeypatch.setattr(workspace, "_lab_ids", lambda root: next(inventories))
    monkeypatch.setattr(workspace.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0))
    monkeypatch.setattr(workspace, "_", lambda key, **params: f"{key}:{params}")
    ok, notice = workspace._update_catalogue(["catalog", "update", "demo"], {})
    assert ok
    assert notice == "workspace_update_counts:{'added': 1, 'removed': 1, 'total': 2}"


def test_batch_update_preserves_active_labs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    installed = [SimpleNamespace(id=name, racine=tmp_path / name) for name in ("active", "ok", "fail")]
    monkeypatch.setattr(workspace.catalog, "installes", lambda: installed)
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", None) if root.name == "active" else (None, None))
    called: list[str] = []

    def update(argv: list[str], env: dict[str, str]) -> tuple[bool, str]:
        called.append(argv[-1])
        return argv[-1] == "ok", "result"

    monkeypatch.setattr(workspace, "_update_catalogue", update)
    monkeypatch.setattr(workspace, "_", lambda key, **params: f"{key}:{params}")
    assert workspace.command_for("update_all", "@all") == ["catalog", "update"]
    with pytest.raises(ValueError):
        workspace.command_for("update_all", "active")
    assert workspace._update_all({}) == "workspace_update_all_counts:{'updated': 1, 'skipped': 1, 'failed': 1}"
    assert called == ["ok", "fail"]


def test_refresh_interval_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSOXLAB_REFRESH_INTERVAL", "0")
    assert workspace.refresh_interval() == 0
    monkeypatch.setenv("DSOXLAB_REFRESH_INTERVAL", "120")
    assert workspace.refresh_interval() == 120
    monkeypatch.setenv("DSOXLAB_REFRESH_INTERVAL", "9999")
    assert workspace.refresh_interval() == 60


def test_periodic_remote_check_requires_opt_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "snapshot", lambda selected: {"local": True})
    monkeypatch.setattr(workspace, "_check_updates", lambda selected: {"remote": True})
    monkeypatch.setattr(workspace.catalog_status, "due", lambda root, hours: True)
    monkeypatch.delenv("DSOXLAB_CATALOG_CHECK_UPDATES", raising=False)
    assert workspace._periodic_snapshot("demo") == {"local": True}
    monkeypatch.setenv("DSOXLAB_CATALOG_CHECK_UPDATES", "1")
    assert workspace._periodic_snapshot("demo") == {"remote": True}
    monkeypatch.setattr(workspace.catalog_status, "due", lambda root, hours: False)
    assert workspace._periodic_snapshot("demo") == {"local": True}


def test_admin_uses_canonical_preference_service(monkeypatch: pytest.MonkeyPatch) -> None:
    admin = workspace.workspace_admin
    prefs = SimpleNamespace(
        SETTINGS={"ansible.verbosity": object()},
        show=lambda: {"ansible.verbosity": {"value": 2, "source": "user", "environment": "DSOXLAB_ANSIBLE_VERBOSITY"}},
        get=lambda key: 120,
    )
    monkeypatch.setattr(admin, "preference_module", lambda: prefs)
    monkeypatch.setattr(admin, "trace_module", lambda: None)
    data = admin.projection()
    assert data["settings"][0]["key"] == "ansible.verbosity"
    assert data["traces"] is None
    assert workspace.refresh_interval() == 120
    assert workspace.command_for("config_edit", "@admin", "ansible.verbosity") == ["config", "set", "ansible.verbosity"]
    with pytest.raises(ValueError):
        workspace.command_for("config_edit", "@admin", "token")
    with pytest.raises(ValueError):
        workspace.command_for("config_edit", "demo", "ansible.verbosity")


def test_admin_refuses_raw_ansible_trace_during_exam(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", "lab"))
    monkeypatch.setattr(workspace, "_offered", lambda root: [_lab()])
    monkeypatch.setattr(workspace.workspace_admin, "command", lambda *args: ["logs", "show", "trace"])
    with pytest.raises(ValueError):
        workspace.command_for("show_log", "@admin", "trace")


def test_failed_lab_opens_new_trace_index(monkeypatch: pytest.MonkeyPatch) -> None:
    trace_ids = iter([{"old"}, {"old", "new"}])
    monkeypatch.setattr(workspace, "_trace_ids", lambda: next(trace_ids))
    monkeypatch.setattr(workspace.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1))
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    _notice, diagnostics = workspace._execute_lab("start", ["start", "demo"], {})
    assert diagnostics


def test_catalogue_result_batch_matches_single_lab_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dsoxlab.sessions import store

    # Same timestamp on purpose: the most recently inserted attempt must win.
    monkeypatch.setattr(store, "_now", lambda: "2026-01-01T00:00:00+00:00")
    for lab_id, score in (("a", 10), ("b", 20), ("a", 30), ("a", 40), ("old", 50)):
        store.record_result(
            tmp_path, lab_id=lab_id, section="linux", score=score,
            max_score=100, passed_tests=0, total_tests=1, hints_used=0,
        )
    original = store._get_db
    opened: list[Path] = []

    def counted(root: Path) -> object:
        opened.append(root)
        return original(root)

    monkeypatch.setattr(store, "_get_db", counted)
    # More than one batch; absent and duplicate IDs must not produce results.
    ids = ["a", "b", "a", *[f"missing-{i}" for i in range(510)]]
    grouped = store.get_recent_results_by_lab(tmp_path, ids, limit=2)
    assert opened == [tmp_path]
    assert set(grouped) == {"a", "b"}
    assert [row["score"] for row in grouped["a"]] == [40, 30]
    for lab_id, rows in grouped.items():
        assert rows == store.get_results(tmp_path, lab_id=lab_id, limit=2)
    opened.clear()
    assert store.get_recent_results_by_lab(tmp_path, [], limit=2) == {}
    assert opened == []


def test_pane_command_hands_the_layout_back_instead_of_nesting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    answer = workspace.pane_command("start", "demo", "lab")
    argv = answer["argv"]
    # The CLI keeps --immersive but writes the layout to a file: the dashboard opens it as a tab.
    assert "--immersive" in argv
    layout = Path(answer["layout_file"])
    assert layout.name == "layout.kdl" and layout.parent.name.startswith("dsoxlab-tab-")
    assert layout.parent.is_dir() and answer["layout_file"] in argv[2]
    # Prompts that need typed text keep the host terminal.
    with pytest.raises(ValueError):
        workspace.pane_command("config_edit", "demo", "x")


def test_pane_bridge_reports_a_refusal_instead_of_failing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(workspace.sys, "argv", ["workspace", "pane", "guide", "demo", "lab", ""])
    workspace.main()
    answer = json.loads(capsys.readouterr().out)
    assert answer["accepted"] is False and answer["reason"]


def _a_lab_is_active(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", "lab"))
    monkeypatch.setattr(workspace.reprise, "lire", lambda root: SimpleNamespace(lab="lab", target=""))
    monkeypatch.setattr(workspace.reprise, "verifier", lambda *args: None)


def test_pane_clean_does_not_ask_a_second_time(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _a_lab_is_active(tmp_path, monkeypatch)
    answer = workspace.pane_command("clean", "demo", "lab")
    assert answer["argv"][3:] == ["clean", "demo", "lab", ""]  # pane_run re-validates from IDs
    seen: list[list[str]] = []
    monkeypatch.setattr(workspace, "_execute", lambda action, argv, env: seen.append(argv) or "")
    with pytest.raises(SystemExit) as stop:
        workspace.pane_run("clean", "demo", "lab")
    assert seen and seen[0][-1] == "--yes" and stop.value.code == 0


def test_every_action_can_run_in_a_pane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert workspace.PANE_ACTIONS == workspace.ACTIONS
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    for action, selected, item in (("install_external", "@external", ""), ("update_all", "@all", ""),
                                   ("config_edit", "@admin", "logging.level")):
        answer = workspace.pane_command(action, selected, item)
        assert answer["accepted"] is True and answer["layout_file"] == ""
        assert "pane_run" in answer["argv"][2]


def test_a_quiet_success_closes_the_pane_but_results_wait_for_enter(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr("builtins.input", lambda prompt="": asked.append(prompt) or "")
    monkeypatch.setattr(workspace._Panneau, "actif", True)
    workspace._pause("use", failed=False)
    assert asked == []
    workspace._pause("push", failed=False)
    workspace._pause("use", failed=True)
    assert len(asked) == 2 and workspace._Panneau.code == 1


def test_pane_run_reports_a_refusal_and_exits_non_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    with pytest.raises(SystemExit) as stop:
        workspace.pane_run("guide", "inconnu", "lab")
    assert stop.value.code == 1


def test_the_guide_link_is_shown_except_where_the_guide_is_restricted() -> None:
    lab = _lab()
    lab.doc_url = "https://exemple.fr/guide/"
    lab.feedback_policy = "full"
    assert workspace._lab_item(lab, [])["guide_url"] == "https://exemple.fr/guide/"
    lab.feedback_policy = "verdict"
    assert workspace._lab_item(lab, [])["guide_url"] == ""


@pytest.mark.parametrize(("lang", "outcome", "expected"), [
    ("fr", "written", "2026-12-09 18:20 · envoyé · +3"),
    ("fr", "current", "2026-12-09 18:20 · déjà à jour"),
    ("fr", "failed", "2026-12-09 18:20 · refusé"),
    ("en", "written", "2026-12-09 18:20 · sent · +3"),
    ("en", "current", "2026-12-09 18:20 · already up to date"),
    ("en", "failed", "2026-12-09 18:20 · refused"),
])
def test_last_send_line_speaks_the_learner_language(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lang: str, outcome: str, expected: str,
) -> None:
    """La ligne « Dernier envoi » : une date lisible et un mot traduit, jamais l'issue brute."""
    from dsoxlab.i18n import _load
    from dsoxlab.services import evidence, historique_envois

    monkeypatch.setattr(workspace, "_", lambda key, **params: _load(lang)[key].format(**params))
    monkeypatch.setattr(workspace, "read_repo_metadata", lambda root: SimpleNamespace(id="demo"))
    monkeypatch.setattr(evidence, "identifiant_de_catalogue", lambda root, repo_id: "demo")
    monkeypatch.setattr(historique_envois, "lire", lambda repo_id, limite=20: [
        {"at": "2026-12-09T18:20:31+00:00", "outcome": outcome, "added": 3},
    ])
    line = workspace._last_sync(tmp_path)
    assert line == expected
    for raw in ("written", "current", "failed", "T18"):
        assert raw not in line.replace("already up to date", "")


def test_no_recorded_send_gives_an_empty_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dsoxlab.services import evidence, historique_envois

    monkeypatch.setattr(workspace, "read_repo_metadata", lambda root: SimpleNamespace(id="demo"))
    monkeypatch.setattr(evidence, "identifiant_de_catalogue", lambda root, repo_id: "demo")
    monkeypatch.setattr(historique_envois, "lire", lambda repo_id, limite=20: [])
    assert workspace._last_sync(tmp_path) == ""


def test_le_tableau_de_bord_connait_son_plugin_pour_ouvrir_l_aide(tmp_path: Path) -> None:
    """Le bouton « ? Aide » de l'espace de formation rouvre le même plugin en pane flottant."""
    plugin = tmp_path / "ui.wasm"
    text = workspace._layout(plugin, tmp_path / "request.json", "demo", "notice")
    assert f'self_url "file:{plugin}"' in text
    from dsoxlab import __version__

    assert f'version "{__version__}"' in text


# ── #476 : remettre un lab à zéro depuis l'espace, sans second terminal ─────────────
# Le tutoriel vidéo v2 (S04B, capture N26) faisait taper `dsoxlab reset` dans une autre
# fenêtre de terminal, faute de touche, puis fermer l'onglet du lab par x.

def test_reset_is_a_workspace_action_for_the_active_lab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert "reset" in workspace.ACTIONS
    _a_lab_is_active(tmp_path, monkeypatch)
    assert workspace.command_for("reset", "demo", "lab") == ["reset", "lab", "--lab-home", str(tmp_path), "--yes"]
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    with pytest.raises(ValueError):
        workspace.command_for("reset", "demo", "lab")


def test_pane_reset_hands_a_layout_back_to_reopen_the_lab_tab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _a_lab_is_active(tmp_path, monkeypatch)
    answer = workspace.pane_command("reset", "demo", "lab")
    assert answer["accepted"] is True
    layout = Path(answer["layout_file"])
    assert layout.parent.is_dir() and answer["layout_file"] in answer["argv"][2]
    assert "pane_reset" in answer["argv"][2]


def test_pane_reset_resets_then_resumes_in_the_same_pane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _a_lab_is_active(tmp_path, monkeypatch)
    joues: list[list[str]] = []

    def run(argv: list[str], **_kw: object) -> SimpleNamespace:
        joues.append(argv[3:])
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(workspace.subprocess, "run", run)
    with pytest.raises(SystemExit) as stop:
        workspace.pane_reset("demo", "lab")
    assert stop.value.code == 0
    assert joues[0][:2] == ["reset", "lab"] and joues[0][-1] == "--yes"
    assert joues[1][:3] == ["resume", "lab", "--immersive"]


def test_a_failed_reset_does_not_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _a_lab_is_active(tmp_path, monkeypatch)
    joues: list[list[str]] = []
    monkeypatch.setattr(workspace.subprocess, "run",
                        lambda argv, **_kw: joues.append(argv[3:]) or SimpleNamespace(returncode=2))
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    with pytest.raises(SystemExit) as stop:
        workspace.pane_reset("demo", "lab")
    assert stop.value.code == 2
    assert len(joues) == 1 and joues[0][0] == "reset"


# ── #477 : soumettre le lab depuis l'espace ───────────────────────────────────────
# Le tutoriel vidéo v2 (S04-09) disait « Submit, lui, n'a pas de touche ».

def test_submit_is_a_workspace_action_for_the_active_lab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert "submit" in workspace.ACTIONS
    _a_lab_is_active(tmp_path, monkeypatch)
    assert workspace.command_for("submit", "demo", "lab") == ["submit", "lab", "--lab-home", str(tmp_path)]
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    with pytest.raises(ValueError):
        workspace.command_for("submit", "demo", "lab")


def test_the_submit_verdict_waits_for_enter() -> None:
    assert "submit" in workspace._LIRE_AVANT_FERMER


# --- #481 : un réglage à choix fermé se choisit dans une liste, il ne se tape pas ---


def _vraies_preferences(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    for env in ("DSOXLAB_LOG", "DSOXLAB_ANSIBLE_VERBOSITY", "DSOXLAB_IMMERSIVE_MOUSE",
                "DSOXLAB_REFRESH_INTERVAL", "DSOXLAB_CATALOG_CHECK_UPDATES"):
        monkeypatch.delenv(env, raising=False)


def test_the_projection_lists_the_values_of_a_closed_setting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _vraies_preferences(tmp_path, monkeypatch)
    rows = {row["key"]: row for row in workspace.workspace_admin.projection()["settings"]}
    assert rows["logging.level"]["choices"] == ["debug", "info", "warning", "error"]
    assert rows["interface.mouse"]["choices"] == ["true", "false"]
    assert rows["ansible.verbosity"]["choices"] == ["0", "1", "2", "3"]
    # A wide range stays typed: a list of 3601 values is not a choice.
    assert rows["interface.refresh_interval_seconds"]["choices"] == []


def test_a_chosen_value_is_applied_without_any_prompt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _vraies_preferences(tmp_path, monkeypatch)
    argv = workspace.command_for("config_edit", "@admin", "logging.level", "debug")
    assert argv == ["config", "set", "--", "logging.level", "debug"]
    monkeypatch.setattr("builtins.input", lambda prompt="": pytest.fail("no prompt for a chosen value"))
    monkeypatch.setattr(workspace._Panneau, "actif", True)  # a pane: a quiet success closes it
    workspace._execute_admin("config_edit", argv, {**__import__("os").environ})
    assert workspace.workspace_admin.preference_module().get("logging.level") == "debug"


def test_a_value_outside_the_list_is_refused_before_any_pane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _vraies_preferences(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        workspace.command_for("config_edit", "@admin", "logging.level", "bavard")
    with pytest.raises(ValueError):
        workspace.pane_command("config_edit", "@admin", "logging.level", "bavard")
    # A target stays refused on every other admin action.
    with pytest.raises(ValueError):
        workspace.command_for("config_reset", "@admin", "logging.level", "debug")


def test_a_chosen_value_runs_in_a_pane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _vraies_preferences(tmp_path, monkeypatch)
    answer = workspace.pane_command("config_edit", "@admin", "interface.mouse", "false")
    assert answer["accepted"] is True and answer["argv"][-1] == "false"


# --- #480 : choisir le provider d'un catalogue qui en déclare plusieurs ---


def _depot_deux_providers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "meta.yml").write_text(
        "repo:\n  id: deux\n  category: d\ninfra:\n  provider: [kvm, incus]\n  hosts:\n    - name: h.lab\n",
        encoding="utf-8")
    monkeypatch.delenv("DSOXLAB_PROVIDER", raising=False)
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "_active", lambda root: (None, None))
    return tmp_path


def test_the_snapshot_says_which_providers_a_catalog_offers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _depot_deux_providers(tmp_path, monkeypatch)
    assert workspace._providers(root) == ("", ["kvm", "incus"])
    (root / ".dsoxlab-context.json").write_text(json.dumps({"active_provider": "incus"}), encoding="utf-8")
    assert workspace._providers(root) == ("incus", ["kvm", "incus"])


def test_a_catalog_without_infra_offers_no_provider(tmp_path: Path) -> None:
    (tmp_path / "meta.yml").write_text("repo:\n  id: rien\n  category: d\n", encoding="utf-8")
    assert workspace._providers(tmp_path) == ("", [])


def test_the_provider_is_chosen_among_the_declared_ones(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _depot_deux_providers(tmp_path, monkeypatch)
    assert workspace.command_for("provider", "demo", "", "incus") == [
        "use", "--provider", "incus", "--lab-home", str(root)]
    with pytest.raises(ValueError):
        workspace.command_for("provider", "demo", "", "outscale")
    with pytest.raises(ValueError):
        workspace.command_for("provider", "demo", "", "")
    answer = workspace.pane_command("provider", "demo", "", "kvm")
    assert answer["accepted"] is True and answer["argv"][-1] == "kvm"
