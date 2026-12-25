"""The parts of checking a C/C++ answer that happen in the app: what is compiled, and the estimated
barem points.

* A "function" problem (III.1, "write the definition of the subprogram") gets only the subprogram
  from the student: we put our own main() after it that reads each test and calls it. If the student
  also wrote a main, it is renamed, so it doesn't matter.
* The points follow the lines of the official barem (declarations, reading, printing, decisions,
  loops, file operations...). What can be seen in the code (is there a loop? is the file opened?)
  is checked in the code; what the barem calls "values determined as required" counts the tests
  passed. It is an estimate: at the exam a teacher grades the written code.
"""
import math
import re

PRELUDE = "#include <bits/stdc++.h>\nusing namespace std;\n#define main bacbuddy_student_main\n#line 1\n"

# a call that works whether the output parameter is a reference (int &f) or a pointer (int *f)
OUT_CALL = """
template<class R, class A, class B> void bb_out(R (*f)(A, B), long long n) {
    typedef typename remove_cv<typename remove_pointer<typename remove_reference<B>::type>::type>::type T;
    T v{};
    if constexpr (is_pointer<B>::value) f(n, &v); else f(n, v);
    cout << v << '\\n';
}
"""


HEAD = "#include <bits/stdc++.h>\nusing namespace std;\n"


def source_for(item: dict, student: str) -> str:
    mode = item.get("mode")
    if mode == "snippet":       # only a sequence: inside our main, after the given variables
        return (HEAD + item.get("globals", "") + "\nint main() {\n" + item.get("pre", "") + "\n#line 1\n" + student
                + "\n;\n" + item.get("post", "") + "\n}\n")
    if mode == "global":        # a definition (struct + variable); our main uses it
        return HEAD + "#line 1\n" + student + "\n" + item["harness"] + "\n"
    if mode != "function":
        return student
    return PRELUDE + student + "\n#undef main\n" + (OUT_CALL if item.get("out_param") else "") + item["harness"] + "\n"


def _clean(src: str) -> str:
    """The code without comments and without the text inside quotes."""
    src = re.sub(r"//[^\n]*|/\*.*?\*/", " ", src, flags=re.S)
    return re.sub(r'"(\\.|[^"\\\n])*"|\'(\\.|[^\'\\\n])*\'', '""', src)


TYPES = r"(?:unsigned\s+|signed\s+|const\s+)*(?:int|long\s+long|long|short|char|bool|float|double|string)"


def _facts(src: str, item: dict) -> dict:
    c = _clean(src)
    files = item.get("infile") or item.get("outfile") or ""
    f = {
        "read": bool(re.search(r"\bcin\s*>>|\bscanf\s*\(|\bgetline\s*\(|\bcin\s*\.\s*(getline|get)\b|\bgets\s*\(|\bfgets\s*\(", c)),
        "write": bool(re.search(r"\bcout\s*<<|\bprintf\s*\(|\bputs\s*\(|\bputchar\s*\(", c)),
        "ifs": len(re.findall(r"\bif\b|\bswitch\b", c)) + c.count("?"),
        "loops": len(re.findall(r"\bfor\b|\bwhile\b", c)),     # a do...while has exactly one while
        "assign": bool(re.search(r"[^=!<>]=[^=]|\+\+|--|[-+*/%]=", c)),
        "array2d": bool(re.search(TYPES + r"\b[^;(){}]*\w\s*\[[^\]]*\]\s*\[", c) or re.search(r"vector\s*<\s*vector", c)),
        "string": bool(re.search(r"\bchar\b[^;(){}]*\w\s*\[", c) or re.search(r"\bstring\b", c)),
        "arrays": bool(re.search(TYPES + r"\b[^;(){}]*\w\s*\[", c) or re.search(r"\bvector\s*<", c)),
        "files": bool(files and files in src and re.search(r"\b(i|o)?fstream\b|\bfopen\s*\(|\bfreopen\s*\(", c)),
        "return": bool(re.search(r"\breturn\s+[^;\s]", c)),
    }
    # memory proportional to the file (an array as big as the whole input) is not efficient
    consts = {}
    for m in re.finditer(r"#define\s+(\w+)\s+(\d+(?:e\d+)?)\b|\bconst\s+(?:\w+\s+)+(\w+)\s*=\s*(\d+(?:e\d+)?)\b", c):
        name, value = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        consts[name] = int(float(value))
    sizes = []
    for m in re.finditer(r"\[\s*([\w.]+)\s*(?:[+-]\s*\d+\s*)?\]", c):
        v = m.group(1)
        sizes.append(int(float(v)) if re.fullmatch(r"\d+(e\d+)?", v) else consts.get(v, 0))
    f["big_array"] = any(s >= 100_000 for s in sizes)
    if item.get("mode") == "function":
        m = re.search(r"\b" + re.escape(item["func"]) + r"\s*\(([^()]*)\)\s*\{", c)
        params = [p for p in m.group(1).split(",") if p.strip() and p.strip() != "void"] if m else []
        f["header"] = bool(m)
        f["params_ok"] = len(params) == item.get("params", 1)
        f["out_ok"] = bool(params) and bool(re.search(r"[&*]", params[-1]))
    return f


def _assignments(src: str) -> int:
    c = re.sub(r"\bfor\s*\([^)]*\)", " ", _clean(src))
    return len(re.findall(r"(?<![=!<>+\-*/%])=(?!=)|\+\+|--|[-+*/%]=", c))


def rubric(item: dict, student: str, result: dict) -> dict:
    """The estimated barem points: {"lines": [{"ro", "en", "got", "max"}], "score", "max"}."""
    lines = []
    if not result.get("compiled"):
        return {"lines": [], "score": 0, "max": sum(r[2] for r in item["rubric"])}
    f = _facts(student, item)
    passed, total = result.get("passed", 0), max(1, result.get("total", 1))
    ratio = passed / total
    # no test passed (wrong output, a loop that never stops...): the structures written still get
    # their points, like a teacher would, if it is a real attempt (it reads and prints the data, or
    # has the asked subprogram). The ifs and loops then lose 1p each: the mistake is in the logic.
    attempt = passed > 0 or (f["header"] if item.get("mode") == "function" else f["read"] and f["write"])
    missed = not passed
    for ro, en, pts, check in item["rubric"]:
        if check == "compiled":
            got = pts
        elif check == "tests":
            got = math.floor(pts * ratio + 1e-9)
            # "at most k assignments" (the for headers don't count): more -> only half
            if item.get("max_assign") and _assignments(student) > item["max_assign"]:
                got = min(got, pts // 2)
        elif check.startswith("re:"):
            got = pts if re.search(check[3:], _clean(student)) else 0
        elif check == "all_novars":
            got = pts if passed == total and not re.search(r"\b(int|long|short|char|bool|float|double|unsigned|auto)\b", _clean(student)) else 0
        elif check == "all":
            got = pts if passed == total else 0
        elif check in ("ifs", "loops"):
            need = item.get("need", {}).get(check, 1)
            have = f[check] if attempt else 0
            got = pts if have >= need else (pts - 1 if have >= 1 and need > 1 else 0)
            if missed:
                got = max(0, got - 1)
        elif check == "header":
            got = int(f["header"]) + int(f["header"] and f["params_ok"]) + (
                int(f["header"] and f["out_ok"]) if item.get("out_param") else 0)
            got = min(pts, got)
        elif check == "efficient":
            got = pts if passed == total and not (f["arrays"] if item.get("no_array") else f["big_array"]) else 0
        elif check in ("read", "write", "assign", "return", "files", "array2d", "string"):
            got = pts if f[check] and (attempt or check in ("files", "array2d", "string")) else 0
        else:
            got = 0
        lines.append({"ro": ro, "en": en, "got": got, "max": pts})
    return {"lines": lines, "score": sum(x["got"] for x in lines), "max": sum(x["max"] for x in lines)}
