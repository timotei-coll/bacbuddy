"""A small interpreter for the BAC pseudocode (citește, scrie, ←, dacă…atunci…altfel, cât timp…execută,
repetă…până când, execută…cât timp, pentru…execută, [x], %), in Romanian or in English (read, write,
if…then…else, while…do, repeat…until, for…do).

It is used to check exercises exactly, with no AI:
* II.1.b ("write values for which the algorithm prints 31"): we run the official algorithm on the
  student's values;
* II.1.d ("write an equivalent algorithm with another loop"): we run the student's pseudocode and the
  official one on the same tests, and look at which loops it uses.

The student's text is never run as Python: every line is parsed by us, and an expression is accepted
only if it is made of numbers, quoted texts, variables, + - * / %, comparisons, and/or/not and [ ]
(checked on its syntax tree), so nothing else can be reached from it.
"""
import ast
import math
import re
import unicodedata
from fractions import Fraction

STEP_LIMIT = 200_000         # loop steps per run: more means it never stops
BIG = 10 ** 18


class PseudoError(Exception):
    """The text cannot be read (a syntax problem) or the run failed; the message is for the student."""


class StepLimit(Exception):
    pass


# ---------------------------------------------------------------- reading the text

def _plain(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("ş", "ș").replace("ţ", "ț"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


_BOX = str.maketrans({c: " " for c in "┌│└■├┘┐┤"})
_STR = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'|“[^”\n]*”|„[^”“\n]*[”“]')


def _lines(text: str):
    """(indent, line, strings) for each line that has code; quoted texts become \x00k\x00."""
    out = []
    for raw in str(text).replace("\t", "    ").splitlines():
        raw = raw.translate(_BOX).rstrip()
        strings = []

        def keep(m):
            strings.append(m.group(0)[1:-1])
            return f"\x00{len(strings) - 1}\x00"
        body = _STR.sub(keep, raw)
        # ≠ would lose its stroke with the accents (NFD splits it into = and a combining mark)
        line = _plain(body.replace("≠", " != ").replace("≤", " <= ").replace("≥", " >= "))
        line = line.replace("←", " <- ").replace(":=", " <- ").replace("<-", " <- ")
        line = re.sub(r"\s+", " ", line).strip()
        if not line or line.startswith("(") and line.endswith(")") or re.match(r"(sfarsit|end)\b", line):
            continue
        indent = len(body) - len(body.lstrip(" "))
        out.append((indent, line, strings))
    return out


def _split_top(text: str, sep: str) -> list:
    """Split at sep outside ( ) and [ ]."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        depth += ch in "([" and 1 or (-1 if ch in ")]" else 0)
        if ch == sep and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip() for p in parts]


_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Name, ast.Constant, ast.Call,
            ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
            ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)


class _Div(ast.NodeTransformer):
    def visit_BinOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.Div):
            return ast.Call(func=ast.Name("_d", ast.Load()), args=[node.left, node.right], keywords=[])
        return node


def _expr(text: str, strings: list) -> str:
    """A pseudocode expression -> safe Python source."""
    src = text
    src = src.replace("≠", " != ").replace("<>", " != ").replace("≤", " <= ").replace("≥", " >= ")
    src = src.replace("×", "*").replace("·", "*").replace("÷", "/")
    src = re.sub(r"(?<![<>!=])=(?!=)", "==", src)
    src = re.sub(r"\b(sau|or)\b", " or ", src)
    src = re.sub(r"\b(si|and)\b", " and ", src)
    src = re.sub(r"\b(not|non)\b", " not ", src)
    src = re.sub(r"\bmod\b", "%", src)
    src = re.sub(r"\b([a-z][a-z0-9_]*)\b", lambda m: m.group(1) if m.group(1) in ("or", "and", "not") else "v_" + m.group(1), src)
    src = src.replace("[", " _f(").replace("]", ") ")
    src = re.sub(r"\x00(\d+)\x00", lambda m: repr(strings[int(m.group(1))]), src)
    try:
        tree = ast.parse(src.strip(), mode="eval")
    except SyntaxError:
        raise PseudoError(f"nu pot citi expresia: {_show(text, strings)}")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            raise PseudoError(f"nu pot citi expresia: {_show(text, strings)}")
        if isinstance(node, ast.Name) and not (node.id.startswith("v_") or node.id == "_f"):
            raise PseudoError(f"nu pot citi expresia: {_show(text, strings)}")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id == "_f"
                                                 and len(node.args) == 1 and not node.keywords):
            raise PseudoError(f"nu pot citi expresia: {_show(text, strings)}")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, str)) or isinstance(node, ast.Constant) and isinstance(node.value, bool):
            raise PseudoError(f"nu pot citi expresia: {_show(text, strings)}")
    tree = ast.fix_missing_locations(_Div().visit(tree))
    return ast.unparse(tree)


def _show(text, strings):
    return re.sub(r"\x00(\d+)\x00", lambda m: '"' + strings[int(m.group(1))] + '"', text).strip()


# ---------------------------------------------------------------- parsing into blocks

class _Parser:
    def __init__(self, text: str):
        self.lines = _lines(text)
        self.n = len(self.lines)
        self.kinds = {"while": 0, "until": 0, "dowhile": 0, "for": 0, "if": 0}
        self.loops = []          # every loop, in the order written: (kind, how many loops it is inside)
        self.depth = 0
        self.tmp = 0

    def _body(self, kind, rest, strings, i, ind):
        """A loop's body, noting the loop (for / while / post = repeat…until or do…while)."""
        self.loops.append((kind, self.depth))
        self.depth += 1
        body, i = self.inline(rest, strings, i, ind)
        self.depth -= 1
        return body, i

    def parse(self):
        if not self.lines:
            raise PseudoError("nu ai scris niciun algoritm")
        body, i = self.seq(0, self.lines[0][0])
        if i < self.n:
            raise PseudoError(f"indentare greșită la: {self._at(i)}")
        return body

    def _at(self, i):
        return _show(self.lines[i][1], self.lines[i][2])

    def seq(self, i, ind):
        out = []
        while i < self.n and self.lines[i][0] >= ind:
            if self.lines[i][0] > ind:
                raise PseudoError(f"indentare greșită la: {self._at(i)}")
            stmts, i = self.stmt(self.lines[i][1], self.lines[i][2], i + 1, ind)
            out += stmts
        return out, i

    def kids(self, i, ind):
        if i < self.n and self.lines[i][0] > ind:
            return self.seq(i, self.lines[i][0])
        return [], i

    def inline(self, rest, strings, i, ind):
        """The statements written on the same line after atunci/execută/altfel, then the block below."""
        rest = rest.strip()
        body = []
        if rest:
            stmts, j = self.stmt(rest, strings, i, ind, inline=True)
            body += stmts
            if j != i:          # the inline part was itself a compound statement that took the block
                return body, j
        more, i = self.kids(i, ind)
        return body + more, i

    def stmt(self, line, strings, i, ind, inline=False):
        m = re.match(r"(daca|if)\s+(.+?)\s*\b(atunci|then)\b(.*)$", line)
        if m:
            self.kinds["if"] += 1
            cond = _expr(m.group(2), strings)
            rest = m.group(4)
            parts = re.split(r"\b(?:altfel|else)\b", rest, maxsplit=1)
            if len(parts) == 2:
                then, _ = self.inline(parts[0], strings, i, ind) if parts[0].strip() else ([], i)
                other, i = self.inline(parts[1], strings, i, ind)
                return [("if", cond, then, other)], i
            then, i = self.inline(rest, strings, i, ind)
            other = []
            if not inline and i < self.n and self.lines[i][0] == ind and re.match(r"(altfel|else)\b", self.lines[i][1]):
                rest2 = re.sub(r"^(altfel|else)\b", "", self.lines[i][1])
                other, i = self.inline(rest2, self.lines[i][2], i + 1, ind)
            return [("if", cond, then, other)], i
        m = re.match(r"(pentru|for)\s+([a-z][a-z0-9_]*)\s*<-\s*(.+?)\s*\b(executa|do)\b(.*)$", line)
        if m:
            self.kinds["for"] += 1
            bounds = _split_top(m.group(3), ",")
            if len(bounds) not in (2, 3):
                raise PseudoError(f"la pentru scrie: pentru i ← început, sfârșit[, pas] execută ({_show(line, strings)})")
            exprs = [_expr(b, strings) for b in bounds] + (["1"] if len(bounds) == 2 else [])
            body, i = self._body("for", m.group(5), strings, i, ind)
            return [("for", "v_" + m.group(2), exprs, body)], i
        m = re.match(r"(cat\s+timp|while)\s+(.+?)\s*\b(executa|do)\b(.*)$", line) or re.match(r"(cat\s+timp|while)\s+(.+)()()$", line)
        if m:
            self.kinds["while"] += 1
            cond = _expr(m.group(2), strings)
            body, i = self._body("while", m.group(4) or "", strings, i, ind)
            return [("while", cond, body)], i
        m = re.match(r"(repeta|repeat|executa|do)\b(.*)$", line)
        if m:
            body, i = self._body("post", m.group(2), strings, i, ind)
            if i >= self.n or self.lines[i][0] != ind:
                raise PseudoError(f"lipsește „până când …” (sau „cât timp …”) la sfârșitul lui „{m.group(1)}”")
            end, es = self.lines[i][1], self.lines[i][2]
            e = re.match(r"(pana\s+cand|until)\s+(.+)$", end)
            if e:
                self.kinds["until"] += 1
                return [("until", body, _expr(e.group(2), es))], i + 1
            e = re.match(r"(cat\s+timp|while)\s+(.+?)\s*;?$", end)
            if e and not re.search(r"\b(executa|do)\s*$", end):
                self.kinds["dowhile"] += 1
                return [("dowhile", body, _expr(e.group(2), es))], i + 1
            raise PseudoError(f"lipsește „până când …” (sau „cât timp …”) la sfârșitul lui „{m.group(1)}”")
        out = []
        for part in _split_top(line, ";"):
            if part:
                out.append(self.simple(part, strings))
        return out, i

    def simple(self, part, strings):
        m = re.match(r"(citeste|read)\s+(.+)$", part)
        if m:
            names = [re.sub(r"\(.*$", "", v).strip() for v in _split_top(re.sub(r"\(.*\)", "", m.group(2)), ",")]
            if not names or not all(re.fullmatch(r"[a-z][a-z0-9_]*", v) for v in names):
                raise PseudoError(f"la citește pune doar nume de variabile: {_show(part, strings)}")
            return ("read", ["v_" + v for v in names])
        m = re.match(r"(scrie|write|print|afiseaza)\s+(.+)$", part)
        if m:
            return ("write", [_expr(x, strings) for x in _split_top(m.group(2), ",") if x])
        m = re.match(r"([a-z][a-z0-9_]*)\s*(?:<-|=(?!=))\s*(.+)$", part)
        if m:
            return ("set", "v_" + m.group(1), _expr(m.group(2), strings))
        raise PseudoError(f"nu înțeleg rândul: {_show(part, strings)}")


# ---------------------------------------------------------------- turning it into code we run

def _emit(stmts, depth, out, parser):
    pad = "    " * depth
    if not stmts:
        out.append(pad + "pass")
    for s in stmts:
        kind = s[0]
        if kind == "set":
            out.append(f"{pad}{s[1]} = _c({s[2]})")
        elif kind == "read":
            for v in s[1]:
                out.append(f"{pad}{v} = _r()")
        elif kind == "write":
            for e in s[1]:
                out.append(f"{pad}_w({e})")
        elif kind == "if":
            out.append(f"{pad}if {s[1]}:")
            _emit(s[2], depth + 1, out, parser)
            if s[3]:
                out.append(f"{pad}else:")
                _emit(s[3], depth + 1, out, parser)
        elif kind == "while":
            out.append(f"{pad}while {s[1]}:")
            out.append(f"{pad}    _t()")
            _emit(s[2], depth + 1, out, parser)
        elif kind in ("until", "dowhile"):
            out.append(f"{pad}while True:")
            out.append(f"{pad}    _t()")
            _emit(s[1], depth + 1, out, parser)
            out.append(f"{pad}    if {'' if kind == 'until' else 'not '}({s[2]}):")
            out.append(f"{pad}        break")
        elif kind == "for":
            parser.tmp += 1
            e, p = f"_e{parser.tmp}", f"_p{parser.tmp}"
            a, b, step = s[2]
            out.append(f"{pad}{s[1]} = _c({a}); {e} = _c({b}); {p} = _c({step})")
            out.append(f"{pad}while ({p} > 0 and {s[1]} <= {e}) or ({p} < 0 and {s[1]} >= {e}):")
            out.append(f"{pad}    _t()")
            _emit(s[3], depth + 1, out, parser)
            out.append(f"{pad}    {s[1]} = _c({s[1]} + {p})")


class Program:
    def __init__(self, text: str):
        parser = _Parser(text)
        body = parser.parse()
        lines = ["def _main():"]
        _emit(body, 1, lines, parser)
        self.kinds = dict(parser.kinds)
        self.loops = list(parser.loops)
        try:
            self.code = compile("\n".join(lines), "<pseudocod>", "exec")
        except SyntaxError as exc:            # should not happen: we wrote the code ourselves
            raise PseudoError(f"nu pot citi algoritmul ({exc.msg})")

    def run(self, data: str) -> str:
        tokens = str(data).split()
        pos = [0]
        out = []
        steps = [0]

        def num(v):
            if isinstance(v, Fraction) and v.denominator == 1:
                v = int(v)
            if isinstance(v, (int, Fraction)) and not isinstance(v, bool) and abs(v) > BIG:
                raise PseudoError("valorile cresc prea mult (peste 10^18)")
            return v

        def read():
            if pos[0] >= len(tokens):
                raise PseudoError("algoritmul vrea să citească mai multe date decât sunt la test")
            t = tokens[pos[0]]
            pos[0] += 1
            if re.fullmatch(r"-?\d+", t):
                return int(t)
            if re.fullmatch(r"-?\d+[.,]\d+", t):
                return Fraction(t.replace(",", "."))
            return t

        def div(a, b):
            if b == 0:
                raise PseudoError("împărțire la 0")
            return num(Fraction(a) / Fraction(b))

        def floor(x):
            return math.floor(x)

        def write(v):
            v = num(v) if not isinstance(v, str) else v
            if isinstance(v, Fraction):
                v = f"{float(v):.6f}".rstrip("0").rstrip(".")
            out.append(str(v))

        def tick():
            steps[0] += 1
            if steps[0] > STEP_LIMIT:
                raise StepLimit()

        env = {"__builtins__": {}, "_c": num, "_r": read, "_d": div, "_f": floor, "_w": write, "_t": tick}
        exec(self.code, env)
        try:
            env["_main"]()
        except NameError as exc:
            name = re.search(r"'v_(\w+)'", str(exc))
            raise PseudoError(f"variabila {name.group(1) if name else ''} e folosită înainte să primească o valoare")
        except TypeError:
            raise PseudoError("o operație între un text și un număr")
        except (ZeroDivisionError, ValueError):
            raise PseudoError("o operație imposibilă (de exemplu împărțire la 0)")
        return "".join(out)


def run(text: str, data: str) -> str:
    return Program(text).run(data)
