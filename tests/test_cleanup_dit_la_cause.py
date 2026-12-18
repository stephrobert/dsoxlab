"""Un cleanup.yaml en échec doit dire QUELLE tâche, sur QUEL hôte (#504).

Le setup.yaml donne ce détail depuis la 0.1.x de kubernetes#94, par
`ansible_infra.detailler`. Le cleanup ne le donnait pas : son message
s'arrêtait à « (rc=4, status=failed). ». Un `reset` ou un `clean` qui
échouait sur un hôte injoignable ne nommait donc pas l'hôte, ce que
linux-dsoxlab-training#48 a payé : la campagne a sauté le lab sans qu'on
sache quelle machine avait cessé de répondre.

Le chemin éprouvé est celui de `VmRuntime.clean`, que `reset` emprunte
aussi : c'est lui qui transmet ou non le détail, pas `detailler`, déjà
couvert par test_ansible_dire_la_cause.py.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from dsoxlab.i18n import set_lang
from dsoxlab.infra.ansible import PlaybookResult, TacheEnEchec

HOTE = "alma-rhcsa-1.lab"
TACHE = "Retirer le montage de /etc/fstab"


def _lab_vm(tmp_path: Path) -> Any:
    from dsoxlab.models.lab import LabDefinition, ValidationConfig
    from dsoxlab.models.runtime import RuntimeConfig, RuntimeType, Target

    racine = tmp_path / "labs" / "demo"
    racine.mkdir(parents=True)
    (racine / "setup.yaml").write_text("- hosts: lab_target\n")
    (racine / "cleanup.yaml").write_text("- hosts: lab_target\n")
    return LabDefinition(
        id="demo-vm",
        title="Demo VM",
        level="l1",
        skills=["s"],
        runtime=RuntimeConfig(
            type=RuntimeType.VM,
            targets=[Target(name="t", host=HOTE)],
        ),
        distros=["alma9"],
        doc_url="https://example.test/doc",
        validation=ValidationConfig(),
        path=racine,
    )


@pytest.fixture
def trace(tmp_path: Path) -> Path:
    return tmp_path / "cleanup-20261218T120000.log"


@pytest.fixture
def runtime_en_echec(monkeypatch: pytest.MonkeyPatch, trace: Path) -> Any:
    """Un VmRuntime dont chaque playbook échoue sur un hôte injoignable."""
    from dsoxlab.infra import ansible as ansible_infra
    from dsoxlab.infra import inventory as inventory_infra
    from dsoxlab.runtimes.vm import VmRuntime

    def _echoue(**_: Any) -> PlaybookResult:
        return PlaybookResult(
            rc=4,
            status="failed",
            echecs=[TacheEnEchec(tache=TACHE, hote=HOTE, message="Failed to connect", injoignable=True)],
            trace=trace,
        )

    monkeypatch.setattr(ansible_infra, "run_playbook", _echoue)
    monkeypatch.setattr(inventory_infra, "wait_for_hosts_ready", lambda *a, **k: [])
    runtime = VmRuntime()
    monkeypatch.setattr(runtime, "_repo_meta", lambda lab: None)
    monkeypatch.setattr(runtime, "_inventory", lambda repo_meta, target: {})
    return runtime


@pytest.mark.parametrize(("langue", "cause", "etrangere"), [("fr", "injoignable", "unreachable"), ("en", "unreachable", "injoignable")])
def test_un_cleanup_en_echec_nomme_la_tache_l_hote_et_la_trace(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    trace: Path,
    runtime_en_echec: Any,
    langue: str,
    cause: str,
    etrangere: str,
) -> None:
    # La variable seule ne change pas une table déjà chargée : sans `set_lang`,
    # la variante `en` jouait en fait la langue du test précédent.
    monkeypatch.setenv("DSOXLAB_LANG", langue)
    set_lang(langue)
    try:
        with pytest.raises(RuntimeError) as leve:
            runtime_en_echec.clean(_lab_vm(tmp_path))
    finally:
        set_lang("en")

    message = str(leve.value)
    assert "cleanup.yaml" in message
    assert TACHE in message, message
    assert HOTE in message, message
    # La cause se lit dans la langue de la session, jamais dans l'autre (#505).
    assert cause in message, message
    assert etrangere not in message, message
    assert str(trace) in message, message


def test_le_cleanup_et_le_setup_donnent_le_meme_detail(
    tmp_path: Path, runtime_en_echec: Any
) -> None:
    """Les deux messages diffèrent par leur playbook, jamais par ce qu'ils disent."""
    lab = _lab_vm(tmp_path)
    with pytest.raises(RuntimeError) as cleanup:
        runtime_en_echec.clean(lab)
    with pytest.raises(RuntimeError) as setup:
        runtime_en_echec.start(lab)

    def _detail(message: str) -> str:
        return message.split(").", 1)[1]

    assert _detail(str(cleanup.value)) == _detail(str(setup.value))
