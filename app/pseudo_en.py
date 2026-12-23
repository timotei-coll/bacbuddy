"""Romanian BAC pseudocode in English: keywords (citește -> read, cât timp -> while...) and the
comments that say what is read ("(număr natural nenul)" -> "(nonzero natural number)").

Used for the English problems on the site and for the English PDFs (app/en_overlay.py).
"Quoted strings" are never changed: they are the program's own messages.
"""
import re

# longest phrases first
KEYWORDS = [("până când", "until"), ("cât timp", "while"), ("execută", "do"), ("repetă", "repeat"),
            ("pentru", "for"), ("dacă", "if"), ("atunci", "then"), ("altfel", "else"),
            ("citește", "read"), ("scrie", "write")]
LOGIC = [("sau", "or"), ("și", "and")]          # only on lines that already have a keyword
COMMENTS = [("numere naturale nenule", "nonzero natural numbers"), ("numere naturale distincte", "distinct natural numbers"),
            ("numere naturale", "natural numbers"), ("număr natural nenul", "nonzero natural number"),
            ("număr natural", "natural number"), ("număr întreg", "integer"), ("numere întregi", "integers"),
            ("număr real", "real number"), ("numere reale", "real numbers")]
_W = r"(?<![\wăâîșț]){}(?![\wăâîșț])"
_KW_RE = [(re.compile(_W.format(re.escape(ro).replace(r"\ ", r"\s+"))), en) for ro, en in KEYWORDS]
_LOGIC_RE = [(re.compile(_W.format(ro)), en) for ro, en in LOGIC]
_COMMENT_RE = [(re.compile(_W.format(re.escape(ro).replace(r"\ ", r"\s+"))), en) for ro, en in COMMENTS]


def _fix(s: str) -> str:
    return s.replace("ş", "ș").replace("ţ", "ț")


def kw_text(s: str, logic: bool = False) -> str:
    """Pseudocode keywords of s in English, outside "quoted strings"."""
    parts = re.split(r'("[^"]*")', _fix(s))
    for i in range(0, len(parts), 2):
        p, hit = parts[i], False
        for rx, en in _KW_RE:
            p, n = rx.subn(en, p)
            hit = hit or n > 0
        if logic and hit:
            for rx, en in _LOGIC_RE:
                p = rx.sub(en, p)
        parts[i] = p
    return "".join(parts)


def pseudocode(block: str) -> str:
    """A whole pseudocode block in English: keywords line by line, and the comments in brackets."""
    def comment(m):
        t = m.group(0)
        for rx, en in _COMMENT_RE:
            t = rx.sub(en, t)
        return t
    lines = []
    for line in _fix(block).split("\n"):
        line = re.sub(r"\([^()\"]*\)", comment, line)
        lines.append(kw_text(line, logic=True))
    return "\n".join(lines)


def is_pseudocode(block: str) -> bool:
    """A ``` block in BAC pseudocode (not C/C++)."""
    return bool(re.search(r"←|\bcitește\b|\bciteşte\b", block)) and not re.search(r"#include|\bcout\b|\bprintf\b|\bint\s+main|[{}]", block)


def problem_text(text: str) -> str:
    """English problem text with its pseudocode blocks in English."""
    return re.sub(r"```(.*?)```", lambda m: "```" + (pseudocode(m.group(1)) if is_pseudocode(m.group(1)) else m.group(1)) + "```",
                  text, flags=re.S)
