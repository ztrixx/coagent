#!/usr/bin/env python3
"""Source checkout entry point."""
import sys
from pathlib import Path

if __name__ == "__main__":
    from coagent_pkg.launcher import select_interpreter

    select_interpreter(Path(__file__).resolve(), sys.argv[1:])

from coagent_pkg import app  # noqa: E402

if __name__ == "__main__":
    app.main()
else:
    sys.modules[__name__] = app
