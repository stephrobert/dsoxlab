"""F10 prévient quand un programme tourne encore dans un terminal de lab (#479).

Le parcours vécu (tutoriel vidéo v2, S04B-03) : nano ouvert dans le terminal du
lab, F10, et ce que nano n'avait pas enregistré est perdu sans un mot. F10 envoie
désormais un message au tableau de bord, qui demande à l'hôte quels programmes
tournent au premier plan dans un terminal de lab.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.services import immersive, workspace


def _processus(proc: Path, pid: int, *, comm: str, ppid: int, pgrp: int, tpgid: int,
               lab: str | None = "l1-choose-distro") -> None:
    dossier = proc / str(pid)
    dossier.mkdir(parents=True)
    # Champ 2 entre parenthèses : il peut contenir des espaces, la sonde doit le savoir.
    (dossier / "stat").write_text(
        f"{pid} ({comm}) S {ppid} {pgrp} {pgrp} 34816 {tpgid} 4194304 0 0\n", encoding="utf-8")
    (dossier / "comm").write_text(comm + "\n", encoding="utf-8")
    env = b"HOME=/home/student\x00" + (f"DSOXLAB_LAB_SESSION={lab}\x00".encode() if lab else b"")
    (dossier / "environ").write_bytes(env)


def _shell_au_repos(proc: Path) -> None:
    # python (dsoxlab run) -> bash : le shell est au premier plan, rien ne tourne.
    _processus(proc, 100, comm="python3", ppid=1, pgrp=100, tpgid=200)
    _processus(proc, 200, comm="bash", ppid=100, pgrp=200, tpgid=200)


def test_a_resting_shell_holds_nothing(tmp_path: Path) -> None:
    _shell_au_repos(tmp_path)
    assert workspace.programmes_en_cours(tmp_path) == []


def test_an_editor_in_the_foreground_is_named_with_its_lab(tmp_path: Path) -> None:
    _shell_au_repos(tmp_path)
    _processus(tmp_path, 300, comm="nano", ppid=200, pgrp=300, tpgid=300)
    # Le shell n'est plus au premier plan : son groupe n'est plus celui du terminal.
    (tmp_path / "200" / "stat").write_text("200 (bash) S 100 200 200 34816 300 4194304 0 0\n", encoding="utf-8")
    assert workspace.programmes_en_cours(tmp_path) == [{"program": "nano", "lab": "l1-choose-distro"}]


def test_a_program_outside_any_lab_is_ignored(tmp_path: Path) -> None:
    _processus(tmp_path, 400, comm="bash", ppid=1, pgrp=400, tpgid=500, lab=None)
    _processus(tmp_path, 500, comm="vim", ppid=400, pgrp=500, tpgid=500, lab=None)
    assert workspace.programmes_en_cours(tmp_path) == []


def test_a_background_job_does_not_block_the_exit(tmp_path: Path) -> None:
    _shell_au_repos(tmp_path)
    _processus(tmp_path, 600, comm="sleep", ppid=200, pgrp=600, tpgid=200)
    assert workspace.programmes_en_cours(tmp_path) == []


def test_an_unreadable_proc_entry_is_quietly_skipped(tmp_path: Path) -> None:
    _shell_au_repos(tmp_path)
    (tmp_path / "999").mkdir()
    assert workspace.programmes_en_cours(tmp_path) == []


def test_the_bridge_answers_busy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace, "programmes_en_cours", lambda proc=None: [{"program": "nano", "lab": "x"}])
    assert workspace._bridge_answers(["busy"]) == {"schema": 1, "busy": [{"program": "nano", "lab": "x"}]}


def test_f10_asks_the_dashboard_instead_of_quitting() -> None:
    from tests.test_immersive_config import _spec

    espace = immersive.construire_config(_spec(), Path("/racine"), espace=True)
    assert 'bind "F10" { MessagePlugin { name "dsoxlab_quit"; }; }' in espace
    assert "Quit;" not in espace
