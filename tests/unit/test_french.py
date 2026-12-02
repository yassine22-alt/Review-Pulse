"""Every text of the interface has its French (frontend/src/fr.ts): a missing one would show in English in the French
interface. And each French text keeps the values its English one puts in."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def strings():
    spec = importlib.util.spec_from_file_location("ui_strings", ROOT / "scripts" / "ui_strings.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_interface_text_has_french():
    ui = strings()
    wanted = ui.wanted()
    assert len(wanted) > 400                                      # the extraction itself still finds the texts
    assert sorted(wanted - set(ui.french())) == []


def test_french_keeps_the_values_put_into_the_text():
    ui = strings()
    wrong = {k: v for k, v in ui.french().items() if set(re.findall(r"\{(\w+)\}", k)) != set(re.findall(r"\{(\w+)\}", v))}
    assert wrong == {}
