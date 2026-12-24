"""A small C++ pretty-printer for our own reference solutions (shown as the model solution).

It only has to handle the code we wrote in app/programs_build.py and app/programs_iii.py: one
statement per line, braces on their own lines indented by 4 spaces, `} else` and `} while(...)`.
"""


def pretty(code: str) -> str:
    lines, cur, depth, paren, i = [], "", 0, 0, 0

    def push():
        nonlocal cur
        text = " ".join(cur.split())
        if text:
            lines.append("    " * depth + text)
        cur = ""

    while i < len(code):
        ch = code[i]
        if ch in "\"'":                                # copy a string or char literal as it is
            j = i + 1
            while j < len(code) and code[j] != ch:
                j += 2 if code[j] == "\\" else 1
            cur += code[i:j + 1]
            i = j + 1
            continue
        if ch == "#" and not cur.strip():              # #include / #define: a line of its own
            j = code.find("\n", i)
            j = len(code) if j < 0 else j
            cur = code[i:j]
            push()
            i = j
            continue
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        if ch == "{" and paren == 0 and cur.rstrip().endswith("="):    # an initializer: s[21]={0}
            j = code.find("}", i)
            cur = cur.rstrip() + code[i:j + 1]
            i = j + 1
            continue
        if ch == "{" and paren == 0:
            cur += " {"
            push()
            depth += 1
        elif ch == "}" and paren == 0:
            push()
            depth = max(0, depth - 1)
            rest = code[i + 1:].lstrip()
            if rest.startswith("else") or (rest.startswith("while") and _do_while(code, i)):
                cur = "} "                             # "} else ..." / "} while(...);" on the same line
            else:
                cur = "}"
                push()
        elif ch == ";" and paren == 0:
            cur += ";"
            push()
        elif ch == "\n":
            cur += " "
        else:
            cur += ch
        i += 1
    push()
    out = "\n".join(lines)
    return out.replace("( ", "(").replace(" )", ")")


def _do_while(code: str, close: int) -> bool:
    """Is the '}' at `close` the end of a do { ... } block?"""
    depth = 0
    for k in range(close, -1, -1):
        if code[k] == "}":
            depth += 1
        elif code[k] == "{":
            depth -= 1
            if depth == 0:
                return code[:k].rstrip().endswith("do")
    return False
