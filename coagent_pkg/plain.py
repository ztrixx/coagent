"""Plain terminal rendering used when the optional Rich UI is absent."""
import shutil
from contextlib import nullcontext
from types import SimpleNamespace

CONTROL_CODES = dict.fromkeys((*range(9), 11, 12, *range(14, 32), *range(127, 160)))

box = SimpleNamespace(ROUNDED=None, HEAVY=None, DOUBLE=None, SQUARE=None, SIMPLE_HEAD=None)
Style = dict
Theme = dict


class Text:
    def __init__(self, value="", **options):
        self.value = str(value)

    def __str__(self):
        return self.value

    def append(self, value, style=None):
        self.value += str(value)
        return self

    def truncate(self, width, **options):
        if len(self.value) > width:
            self.value = self.value[:max(0, width - 1)] + "…"

    @classmethod
    def assemble(cls, *parts):
        return cls("".join(str(p[0] if isinstance(p, tuple) else p) for p in parts))


Markdown = Text


class Table:
    def __init__(self, **options):
        self.rows = []

    @classmethod
    def grid(cls, **options):
        return cls()

    def add_column(self, *args, **options):
        pass

    def add_row(self, *values):
        self.rows.append("  ".join(map(str, values)))

    def add_section(self):
        self.rows.append("")

    def __str__(self):
        return "\n".join(self.rows)


class Console:
    def __init__(self, **options):
        self.is_terminal = False

    @property
    def width(self):
        return shutil.get_terminal_size().columns

    def print(self, *args, **kwargs):
        print(*(str(value).translate(CONTROL_CODES) for value in args), **kwargs)

    def input(self, prompt):
        return input(str(prompt))

    def push_theme(self, theme):
        pass

    def status(self, *args, **kwargs):
        return nullcontext()


class Live:
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass

    def stop(self):
        pass


class Align:
    @staticmethod
    def center(value):
        return value
