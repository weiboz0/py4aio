"""The program cases' module is part of the code runner: runner/py/case_program.py (plan sep-003).

Importing this name gives that module itself. It answers to the plain name `case_program` too, by
which the program text that `case_runs` generates finds it. When that file is loaded already under
the plain name (with runner/py on `sys.path`), this is the same module, not a second one.
"""

import importlib.util
import sys
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "runner" / "py" / "case_program.py"
_MODULE = sys.modules.get("case_program")
if _MODULE is None or Path(getattr(_MODULE, "__file__", None) or "").resolve() != _PATH:
    _SPEC = importlib.util.spec_from_file_location(__name__, _PATH)
    _MODULE = importlib.util.module_from_spec(_SPEC)
    sys.modules[__name__] = _MODULE  # its dataclasses look there; after a failure Python takes it out
    _SPEC.loader.exec_module(_MODULE)
sys.modules[__name__] = sys.modules["case_program"] = _MODULE  # only a whole module gets the plain name
