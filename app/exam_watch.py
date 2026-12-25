"""Looks for new official BAC papers (Math M_mate-info, Computer Science C/C++) on the Ministry's sites.

    python -m app.exam_watch scan      # lists the archives (zip) on the official pages, downloads the new
                                       # ones and keeps the PDFs we do not have yet in data/incoming/
    python -m app.exam_watch seed      # records the hashes of the PDFs already on the site (first run)
    python -m app.exam_watch pending   # the PDFs found earlier that are not on the site yet (still to prepare)

What is "new" is decided by the file's SHA-256 (its digital fingerprint): the same PDF uploaded again
under another name is still recognised. The list of what was seen lives in data/sources.json.
Nothing here changes the site: the agent (skill bac-subiecte-noi) prepares the material, the student
checks it by e-mail, and only an approved package goes live."""
import datetime as _dt
import hashlib
import json
import re
import sys
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
STATE = DATA / "sources.json"
INCOMING = DATA / "incoming"
UA = {"User-Agent": "Mozilla/5.0 (BacBuddy exam watcher; contact via bacbuddy.app)"}

# Each school year has its own host (subiecte2026.edu.ro/2026/...); subiecte.edu.ro shows the current one.
SECTIONS = ["bacalaureat/Subiecte_si_bareme/", "bacalaureat/modeledesubiecte/probescrise/",
            "simulare/simulare_bac_XII/"]
# the archives that can hold Math (E.c) or Computer Science (E.d) papers
ZIP_WANTED = re.compile(r"(^|[_/])(e_?c|e_?d)[_]|matematic|informatic", re.I)
OTHER_SUBJECT = re.compile(r"istorie|anatomie|biologie|chimie|socio|fizica|geografie|limba|limbi", re.I)
OLD_YEAR = re.compile(r"20(0\d|1\d|2[0-3])")          # archives of 2023 and before: not used
# the files inside: Romanian version (LRO), the M_mate-info paper and the C/C++ Computer Science paper
PDF_KINDS = [
    ("matematica", "subiect", re.compile(r"matematica_M_mate-info_.*_var_.*\.pdf$", re.I)),
    ("matematica", "barem", re.compile(r"matematica_M_mate-info_.*_bar_.*\.pdf$", re.I)),
    ("informatica", "subiect", re.compile(r"informatica_.*_MI_C_var_.*\.pdf$", re.I)),
    ("informatica", "barem", re.compile(r"informatica_.*_MI_bar_.*\.pdf$", re.I)),
]
OTHER_LANGUAGE = re.compile(r"_L(?!RO)[A-Z]{2}\.pdf$")     # _LMA, _LGE ... : translations, not needed


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def _get(url: str, timeout: int = 60) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def _size(url: str):
    """The archive's size from a HEAD request (None when the server does not say)."""
    try:
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            n = r.headers.get("Content-Length")
            return int(n) if n and n.isdigit() else None
    except Exception:
        return None


def _load() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"zips": {}, "pdfs": {}}


def _save(state: dict) -> None:
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def seed() -> int:
    """Marks every PDF already in data/ (the ones on the site) as known."""
    state = _load()
    n = 0
    for f in sorted(DATA.glob("*/*.pdf")):
        if f.parent.name in ("incoming", "en"):
            continue
        h = _sha(f.read_bytes())
        if h not in state["pdfs"]:
            state["pdfs"][h] = {"name": f.name, "used_as": f.relative_to(DATA).as_posix()}
            n += 1
    _save(state)
    return n


def _years() -> list:
    """The school years to look at: this one and the next (models of the next session appear in autumn)."""
    y = _dt.date.today().year
    return [y, y + 1]


def list_archives() -> list:
    """[(url, page)] of every archive on the official pages that may hold Math or CS papers."""
    found, seen = [], set()
    for y in _years():
        for host in (f"http://subiecte{y}.edu.ro/{y}/", f"https://subiecte.edu.ro/{y}/"):
            for section in SECTIONS:
                page = host + section
                try:
                    html = _get(page, 30).decode("utf-8", "replace")
                except Exception:
                    continue
                p = _Links()
                p.feed(html)
                for href in p.links:
                    if not href.lower().endswith((".zip", ".pdf")) or not ZIP_WANTED.search(href) \
                            or OTHER_SUBJECT.search(href):
                        continue
                    if OLD_YEAR.search(href) and not re.search(r"202[4-9]", href):
                        continue
                    url = urljoin(page, href)
                    name = url.rsplit("/", 1)[-1]
                    if name in seen:          # the same archive on both hosts: keep the first
                        continue
                    seen.add(name)
                    found.append((url, page))
    return found


def _zip_name(info: zipfile.ZipInfo) -> str:
    n = info.filename
    if not info.flag_bits & 0x800:            # names not marked UTF-8 are cp437-decoded by Python
        try:
            n = n.encode("cp437").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return n


def pending() -> list:
    """PDFs downloaded by an earlier scan and not prepared for the site yet ("used_as" still empty)."""
    out = []
    for h, p in _load()["pdfs"].items():
        if p.get("status") == "incoming" and not p.get("used_as"):
            kind = next(((s, k) for s, k, rx in PDF_KINDS if rx.search(p["name"])), ("?", "?"))
            out.append({"subject": kind[0], "kind": kind[1], "file": p["name"], "archive": p.get("from", "")})
    return out


def scan(limit: int = 40) -> dict:
    """Downloads the archives not checked yet and keeps the new Math/CS PDFs in data/incoming/."""
    state = _load()
    if not state["pdfs"]:
        seed()
        state = _load()
    report = {"checked": 0, "skipped_known": 0, "new": [], "errors": []}
    for url, page in list_archives()[:limit]:
        if url in state["zips"]:
            # the Ministry sometimes replaces an archive under the same name: look again only if its size changed
            size = _size(url)
            if size is None or size == state["zips"][url].get("size"):
                report["skipped_known"] += 1
                continue
            report.setdefault("changed", []).append(url)
        try:
            blob = _get(url, 300)
        except Exception as exc:
            report["errors"].append(f"{url}: {exc}")
            continue
        report["checked"] += 1
        entry = {"sha256": _sha(blob), "size": len(blob), "page": page,
                 "checked": _dt.date.today().isoformat(), "new_pdfs": []}
        files = []
        if url.lower().endswith(".zip"):
            try:
                z = zipfile.ZipFile(__import__("io").BytesIO(blob))
                files = [(_zip_name(i), z.read(i)) for i in z.infolist() if not i.is_dir()]
            except zipfile.BadZipFile:
                report["errors"].append(f"{url}: not a zip")
        else:
            files = [(url.rsplit("/", 1)[-1], blob)]
        for name, data in files:
            base = name.rsplit("/", 1)[-1]
            kind = next(((s, k) for s, k, rx in PDF_KINDS if rx.search(base)), None)
            if not kind or OTHER_LANGUAGE.search(base):
                continue
            h = _sha(data)
            if h in state["pdfs"]:
                report["skipped_known"] += 1
                continue
            folder = INCOMING / re.sub(r"\.zip$", "", url.rsplit("/", 1)[-1], flags=re.I)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / base).write_bytes(data)
            state["pdfs"][h] = {"name": base, "used_as": "", "from": url, "status": "incoming"}
            entry["new_pdfs"].append(base)
            report["new"].append({"subject": kind[0], "kind": kind[1], "file": (folder / base).relative_to(ROOT).as_posix(),
                                  "archive": url})
        state["zips"][url] = entry
        _save(state)
    # found by an earlier scan but never prepared: still new for the site, so the agent works on them too
    seen_now = {n["file"].rsplit("/", 1)[-1] for n in report["new"]}
    report["pending"] = [p for p in pending() if p["file"] not in seen_now]
    return report


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if cmd == "seed":
        print(f"{seed()} PDF-uri marcate ca existente")
    elif cmd == "pending":
        print(json.dumps(pending(), ensure_ascii=False, indent=1))
    elif cmd == "list":
        for u, _ in list_archives():
            print(u)
    else:
        print(json.dumps(scan(), ensure_ascii=False, indent=1))
