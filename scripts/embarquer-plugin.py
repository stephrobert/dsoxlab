#!/usr/bin/env python3
"""Compile le plugin Zellij et le dépose dans le paquet, avant `uv build`.

Le fichier `.wasm` n'est jamais commité : il est produit ici, depuis le code
source et `Cargo.lock` (`--locked`), puis embarqué dans la roue. La CI et la
release appellent ce script ; en local, il sert à tester une roue complète.

    python3 scripts/embarquer-plugin.py              # compile et embarque
    python3 scripts/embarquer-plugin.py --verifier dist   # contrôle les paquets construits

`--verifier` ouvre chaque roue et chaque sdist du dossier : tous doivent porter
le plugin, avec l'empreinte du fichier embarqué, et aucun ne doit traîner le
dossier `target/` de compilation (un sdist de 400 Mo est refusé par PyPI).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PLUGIN = RACINE / "plugins" / "zellij-dsoxlab"
SORTIE = PLUGIN / "target" / "wasm32-wasip1" / "release" / "dsoxlab-ui.wasm"
DESTINATION = RACINE / "src" / "dsoxlab" / "plugins" / "dsoxlab-ui.wasm"


def verifier(dossier: Path) -> int:
    """Chaque paquet du dossier porte le plugin embarqué, et rien de la compilation."""
    if not DESTINATION.is_file():
        print(f"{DESTINATION.relative_to(RACINE)} absent : compilez d'abord le plugin.", file=sys.stderr)
        return 2
    attendu = hashlib.sha256(DESTINATION.read_bytes()).hexdigest()
    paquets = sorted([*dossier.glob("*.whl"), *dossier.glob("*.tar.gz")])
    if not paquets:
        print(f"aucun paquet dans {dossier}", file=sys.stderr)
        return 2
    echecs = 0
    for paquet in paquets:
        if paquet.suffix == ".whl":
            with zipfile.ZipFile(paquet) as z:
                noms = z.namelist()
                contenu = {n: z.read(n) for n in noms if n.endswith("plugins/dsoxlab-ui.wasm")}
        else:
            with tarfile.open(paquet) as tar:
                noms = tar.getnames()
                contenu = {}
                for m in tar.getmembers():
                    if m.name.endswith("plugins/dsoxlab-ui.wasm") and "/target/" not in m.name:
                        fichier = tar.extractfile(m)
                        contenu[m.name] = fichier.read() if fichier else b""
        if any("/target/" in n for n in noms):
            print(f"ECHEC {paquet.name} : contient le dossier target/ de compilation", file=sys.stderr)
            echecs += 1
        if len(contenu) != 1:
            print(f"ECHEC {paquet.name} : {len(contenu)} plugin(s) trouvé(s), 1 attendu", file=sys.stderr)
            echecs += 1
            continue
        (nom, octets), = contenu.items()
        if hashlib.sha256(octets).hexdigest() != attendu:
            print(f"ECHEC {paquet.name} : le plugin n'est pas celui qui vient d'être compilé", file=sys.stderr)
            echecs += 1
        else:
            print(f"ok {paquet.name} ({paquet.stat().st_size // 1024} Kio) : {nom}")
    return 1 if echecs else 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--verifier":
        return verifier(Path(sys.argv[2]))
    cargo = shutil.which("cargo")
    if cargo is None:
        print("cargo introuvable : installez Rust et `rustup target add wasm32-wasip1`.", file=sys.stderr)
        return 2
    resultat = subprocess.run(
        [cargo, "build", "--locked", "--release", "--target", "wasm32-wasip1"],
        cwd=PLUGIN, check=False,
    )
    if resultat.returncode:
        return resultat.returncode
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SORTIE, DESTINATION)
    empreinte = hashlib.sha256(DESTINATION.read_bytes()).hexdigest()
    print(f"{DESTINATION.relative_to(RACINE)}  sha256={empreinte}  {DESTINATION.stat().st_size} octets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
