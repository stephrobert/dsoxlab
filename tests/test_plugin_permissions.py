"""Le plugin Zellij demande la même liste de droits dans tous ses rôles.

Zellij garde une entrée de droits par fichier de plugin et la REMPLACE à chaque
demande. Le tableau de bord, le cours et la barre de collage sont le même fichier :
s'ils demandent des listes différentes, la dernière demande écrase les autres, et
la question revient à chaque lancement de `dsoxlab tui` (mesuré sur Zellij 0.45.1,
0.13.0 et avant).
"""

from __future__ import annotations

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "plugins" / "zellij-dsoxlab" / "src"


def _appels() -> list[str]:
    return [
        argument.strip()
        for fichier in sorted(SOURCE.glob("*.rs"))
        for argument in re.findall(r"request_permission\(([^;]*?)\);", fichier.read_text(encoding="utf-8"), re.DOTALL)
    ]


def test_chaque_demande_de_droits_passe_la_liste_commune() -> None:
    appels = _appels()
    assert len(appels) >= 3, "le tableau de bord, le cours et la barre de collage demandent chacun"
    assert set(appels) == {"&PERMISSIONS"}, appels


def test_la_liste_commune_porte_les_huit_droits() -> None:
    texte = (SOURCE / "main.rs").read_text(encoding="utf-8")
    bloc = re.search(r"const PERMISSIONS: \[PermissionType; (\d+)\] = \[(.*?)\];", texte, re.DOTALL)
    assert bloc is not None
    droits = set(re.findall(r"PermissionType::(\w+)", bloc.group(2)))
    assert int(bloc.group(1)) == len(droits) == 8
    # RunActionsAsUser : le bouton « Scinder » de la barre ouvre un pane par Action::NewTiledPane.
    assert {"RunCommands", "WriteToStdin", "WriteToClipboard", "OpenTerminalsOrPlugins",
            "ReadApplicationState", "ChangeApplicationState", "MessageAndLaunchOtherPlugins",
            "RunActionsAsUser"} == droits
