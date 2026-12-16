"""Le rendu Markdown des cours et des énoncés, avec l'en-tête des blocs de code.

Rich ne garde d'un bloc que son langage, et seulement pour colorer. Or
``title="/etc/exports"`` dit à l'apprenant quel fichier modifier : le perdre
rend l'exercice ambigu (#494). Ce module affiche le langage et le titre
au-dessus du code, comme le fait l'espace ``tui``
(``plugins/zellij-dsoxlab/src/markdown.rs``, qui lit l'en-tête de la même façon).
"""

from __future__ import annotations

import re
from typing import ClassVar

from markdown_it.token import Token
from rich.console import Console, ConsoleOptions, RenderResult
from rich.markdown import CodeBlock, Markdown, MarkdownElement
from rich.padding import Padding
from rich.style import Style
from rich.syntax import Syntax
from rich.text import Text

from dsoxlab.security.terminal import neutraliser

#: ``title="…"``, ``title='…'`` ou ``title=mot``. Un guillemet jamais refermé ne
#: donne pas de titre : on n'invente pas la fin.
_TITRE = re.compile(r"""(?:^|\s)title=(?:"([^"]*)"|'([^']*)'|([^\s"']\S*))""")


def entete_de_bloc(info: str) -> tuple[str, str]:
    """Le langage et le titre d'un bloc, ``""`` pour ce qui n'est pas écrit."""
    mots = info.split(maxsplit=1)
    langage = mots[0] if mots and "=" not in mots[0] else ""
    trouve = _TITRE.search(info)
    titre = next((g for g in trouve.groups() if g is not None), "") if trouve else ""
    return langage, titre.strip()


class _BlocDeCode(CodeBlock):
    """Un bloc de code précédé de son langage et de son titre."""

    def __init__(self, langage: str, titre: str, theme: str) -> None:
        super().__init__(langage or "text", theme)
        self.langage = langage
        self.titre = titre

    @classmethod
    def create(cls, markdown: Markdown, token: Token) -> _BlocDeCode:
        langage, titre = entete_de_bloc(token.info or "")
        return cls(neutraliser(langage), neutraliser(titre), markdown.code_theme)

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        if not (self.langage or self.titre):
            yield from super().__rich_console__(console, options)
            return
        fond = Syntax.get_theme(self.theme).get_background_style()
        # `Text` et non une chaîne : un titre qui contient des crochets s'affiche
        # tel quel au lieu d'être lu comme du balisage.
        entete = Text(overflow="fold")
        entete.append(self.langage, Style(dim=True))
        if self.titre:
            entete.append(" · " if self.langage else "", Style(dim=True))
            entete.append(self.titre, Style(bold=True))
        # L'en-tête prend la place de la ligne vide que Rich met en haut du
        # bloc : le cours ne s'allonge pas.
        yield Padding(entete, (0, 1), style=fond)
        yield Syntax(
            str(self.text).rstrip(), self.lexer_name, theme=self.theme,
            word_wrap=True, padding=(0, 1, 1, 1),
        )


class MarkdownDeLab(Markdown):
    """``rich.markdown.Markdown``, dont les blocs de code gardent leur en-tête."""

    elements: ClassVar[dict[str, type[MarkdownElement]]] = {
        **Markdown.elements,
        "fence": _BlocDeCode,
    }
