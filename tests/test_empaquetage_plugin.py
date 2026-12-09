"""Le plugin Zellij compilé doit finir dans la roue, et seulement lui."""

import importlib.util
import tarfile
import tomllib
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _script():
    spec = importlib.util.spec_from_file_location("embarquer", RACINE / "scripts" / "embarquer-plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_hatch_liste_le_plugin_pour_toutes_les_cibles() -> None:
    """`uv build` construit la roue DEPUIS le sdist : l'un sans plugin donne l'autre sans plugin."""
    config = tomllib.loads((RACINE / "pyproject.toml").read_text(encoding="utf-8"))
    assert "src/dsoxlab/plugins/*.wasm" in config["tool"]["hatch"]["build"]["artifacts"]


def test_le_dossier_de_compilation_n_entre_pas_dans_le_sdist() -> None:
    lignes = (RACINE / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "/plugins/zellij-dsoxlab/target/" in lignes
    assert "src/dsoxlab/plugins/*.wasm" in lignes


def _paquets(tmp_path: Path, *, plugin: bytes | None, target: bool = False) -> Path:
    dist = tmp_path / "dist"
    dist.mkdir()
    with zipfile.ZipFile(dist / "dsoxlab-0-py3-none-any.whl", "w") as z:
        z.writestr("dsoxlab/__init__.py", "")
        if plugin is not None:
            z.writestr("dsoxlab/plugins/dsoxlab-ui.wasm", plugin)
    with tarfile.open(dist / "dsoxlab-0.tar.gz", "w:gz") as tar:
        for nom, contenu in (
            ("dsoxlab-0/pyproject.toml", b"x"),
            *([("dsoxlab-0/src/dsoxlab/plugins/dsoxlab-ui.wasm", plugin)] if plugin is not None else []),
            *([("dsoxlab-0/plugins/zellij-dsoxlab/target/release/x", b"x")] if target else []),
        ):
            fichier = tmp_path / "f"
            fichier.write_bytes(contenu)
            tar.add(fichier, arcname=nom)
    return dist


def _avec_plugin(tmp_path: Path, octets: bytes):
    module = _script()
    module.DESTINATION = tmp_path / "embarque.wasm"
    module.DESTINATION.write_bytes(octets)
    module.RACINE = tmp_path
    return module


def test_la_verification_accepte_des_paquets_complets(tmp_path: Path) -> None:
    module = _avec_plugin(tmp_path, b"wasm")
    assert module.verifier(_paquets(tmp_path, plugin=b"wasm")) == 0


def test_la_verification_refuse_une_roue_sans_plugin(tmp_path: Path) -> None:
    module = _avec_plugin(tmp_path, b"wasm")
    assert module.verifier(_paquets(tmp_path, plugin=None)) == 1


def test_la_verification_refuse_un_plugin_qui_n_est_pas_celui_compile(tmp_path: Path) -> None:
    module = _avec_plugin(tmp_path, b"wasm")
    assert module.verifier(_paquets(tmp_path, plugin=b"ancien")) == 1


def test_la_verification_refuse_un_sdist_qui_embarque_target(tmp_path: Path) -> None:
    module = _avec_plugin(tmp_path, b"wasm")
    assert module.verifier(_paquets(tmp_path, plugin=b"wasm", target=True)) == 1


def test_la_verification_dit_quand_il_n_y_a_rien_a_verifier(tmp_path: Path) -> None:
    module = _avec_plugin(tmp_path, b"wasm")
    vide = tmp_path / "vide"
    vide.mkdir()
    assert module.verifier(vide) == 2
