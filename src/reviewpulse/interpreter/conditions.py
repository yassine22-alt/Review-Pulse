"""A condition the sentence states and the rule does not hold (docs/progress/M53). No model.

Worked cases cannot show a condition that is missing: nothing in the rule is left to make a case from. The sentence can: an
exception or a condition of application is written in it. When the sentence has such words and the rule has nothing for them,
the reviewer is shown those words before approving. It is a note: it never changes the rule and never blocks by itself.

The words are those written in the plan of the test, before it ran."""

from __future__ import annotations

import re

from .schema import LiteralExpr, Program, SetExpr, walk

# the cue, then the words up to the next mark of punctuation
EXCEPTION = (r"except(?:é|ée|és|ées)?(?:\s+for|\s+where|\s+when|\s+that)?", r"unless", r"excluding", r"other\s+than",
             r"need\s+not", r"not\s+required", r"sauf", r"à\s+l['’]exception\s+d\w*", r"à\s+l['’]exclusion\s+d\w*", r"hormis",
             r"à\s+moins\s+qu\w*", r"ne\s+s['’]applique(?:nt)?\s+pas", r"dispensée?s?")
APPLICATION = (r"where", r"when", r"if", r"in\s+the\s+case\s+of", r"lorsqu\w*['’]?", r"quand", r"si", r"s['’]il\w*",
               r"dans\s+le\s+cas", r"en\s+cas\s+d\w*")


def _found(patterns: tuple[str, ...], sentence: str) -> list[str]:
    """Each cue with the words that follow it, up to the next full stop, semicolon, colon or comma."""
    out = []
    for m in re.finditer(r"(?<![\w-])(?:" + "|".join(patterns) + r")(?![\w-])", sentence, re.I):
        rest = sentence[m.start():]
        end = re.search(r"[.;:,](?:\s|$)", rest[len(m.group(0)):])
        phrase = rest[:len(m.group(0)) + end.start()] if end else rest
        phrase = " ".join(phrase.split())
        if phrase and not any(phrase in kept for kept in out):
            out.append(phrase if len(phrase) <= 160 else phrase[:160].rsplit(" ", 1)[0] + " …")
    return out


def _literal(expr, value: bool) -> bool:
    return isinstance(expr, LiteralExpr) and expr.value is value


def holds_exception(program: Program) -> bool:
    return not _literal(program.exemption, False)


def holds_application(program: Program) -> bool:
    if not _literal(program.applicability, True):
        return True
    return any(isinstance(node, SetExpr) and node.where is not None
               for expr in (program.requirement, program.exemption) for node in walk(expr))


def _letters(text: str) -> str:
    return "".join(c for c in text.casefold() if c.isalnum())


def missing_conditions(sentence: str, program: Program) -> list[dict]:
    """[{kind, words}] for each condition stated in ``sentence`` that the rule holds nothing for. Words the rule already
    lists among the parts it does not check are left out."""
    unchecked = _letters(" ".join(program.not_checked))
    out = []
    for kind, patterns, held in (("exception", EXCEPTION, holds_exception(program)),
                                 ("application", APPLICATION, holds_application(program))):
        if held:
            continue
        out += [{"kind": kind, "words": words} for words in _found(patterns, sentence)
                if not (unchecked and _letters(words.rstrip(" …")) in unchecked)]
    return out


def note(found: dict) -> str:
    """The words a reviewer reads."""
    what = "an exception" if found["kind"] == "exception" else "when it applies"
    return f"The requirement states {what} that the check does not hold: \"{found['words']}\""
