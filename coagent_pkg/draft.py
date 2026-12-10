"""A terminal draft always needs an explicit submit action."""
import re
from dataclasses import dataclass

TERMINAL_PASTE_MARKERS = re.compile(r"\x1b\[20[01]~")


@dataclass(frozen=True)
class Draft:
    text: str
    pasted: bool = False

    @property
    def is_command(self) -> bool:
        return not self.pasted and "\n" not in self.text and self.text.startswith("/")


def plain_draft(readline) -> Draft:
    """Read a draft until the terminal emits EOF (usually Ctrl+D)."""
    lines = []
    while True:
        try:
            lines.append(readline())
        except EOFError:
            if not lines:
                raise
            raw = "\n".join(lines)
            return Draft(TERMINAL_PASTE_MARKERS.sub("", raw), "\x1b[200~" in raw)
