"""Every English text the interface looks up for French: the literals in t() and tn(), the labels held in constants that
are looked up where shown, and the labels the server sends that the screens translate.

    python scripts/ui_strings.py            # lists those with no French entry
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend" / "src"
LITERAL = r'"(?:[^"\\\n]|\\.)*"'


def literals(code: str) -> set[str]:
    out = set()
    for m in re.finditer(rf"\bt\(\s*({LITERAL})", code):
        out.add(json.loads(m.group(1)))
    # tn(n, "one", "many")
    for m in re.finditer(rf"\btn\([^\"]*?,\s*({LITERAL})\s*,\s*({LITERAL})", code):
        out |= {json.loads(m.group(1)), json.loads(m.group(2))}
    return out


def constants(code: str, name: str, fields: tuple[str, ...] = ()) -> set[str]:
    """The strings of one constant: the values of an object (or of the given fields of its entries)."""
    m = re.search(rf"\b{name}\b[^=\n]*=\s*([\{{\[].*?[\}}\]])(?: as const)?;", code, re.S)
    assert m, name
    body = m.group(1)
    keys = rf"(?:{'|'.join(fields)})" if fields else r"[\w \"]+"
    return {json.loads(v) for v in re.findall(rf'(?:^|[\s{{,]){keys}:\s*({LITERAL})', body)}


def wanted() -> set[str]:
    files = {p.relative_to(SRC).as_posix(): p.read_text(encoding="utf-8") for p in SRC.rglob("*.ts*") if p.name != "fr.ts"}
    out: set[str] = set()
    for code in files.values():
        out |= literals(code)
    out |= constants(files["review/filters.ts"], "SEVERITY") | constants(files["review/filters.ts"], "FAMILY")
    out |= constants(files["review/Decision.tsx"], "CHOICES", ("button", "done", "ask", "hint"))
    out |= constants(files["review/Notes.tsx"], "RESULT") | constants(files["review/Parts.tsx"], "KIND")
    out |= constants(files["review/Resubmission.tsx"], "STATUS", ("label",))
    out |= constants(files["review/SignOff.tsx"], "EXPORTS", ("label", "hint"))
    out |= constants(files["review/plain.ts"], "OUTCOMES")
    out |= constants(files["review/Requirements.tsx"], "GROUPS", ("title",))
    # what the server sends and the screens look up
    states = yaml.safe_load((ROOT / "src/reviewpulse/report/reviewer_states.yaml").read_text(encoding="utf-8"))
    out |= {v["label"] for v in states["statuses"].values()} | set(states["results"]) | set(states["signoff_results"])
    from reviewpulse.report import disciplines

    out |= {disciplines.label(k) for k in disciplines.order()}
    # the things of the picture search, and the kinds of element the plan reader names
    sys.path.insert(0, str(ROOT / "scripts"))
    from find_verify_pack import THINGS

    out |= {re.sub(r"^(a|an) ", "", w) for w in THINGS}
    for kind in ("room", "door", "window", "opening", "wall", "stair", "fixture", "furniture", "column", "dimension"):
        out |= {kind, kind + "s"}
    return {s for s in out if s.strip()}


def french() -> dict[str, str]:
    code = (SRC / "fr.ts").read_text(encoding="utf-8")
    return {json.loads(k): json.loads(v) for k, v in re.findall(rf"^\s*({LITERAL}):\s*({LITERAL}),?$", code, re.M)}


def main() -> None:
    sys.path.insert(0, str(ROOT / "src"))
    missing = sorted(wanted() - set(french()))
    print(json.dumps(missing, ensure_ascii=False, indent=0))
    print(f"{len(wanted())} texts, {len(missing)} without French", file=sys.stderr)


if __name__ == "__main__":
    main()
