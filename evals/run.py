"""Runs the agent's exam (evals/cases.py) through the same code the site uses and writes static/evals.json,
shown at bacbuddy.app/evals.

    python -m evals.run [--budget 0.30] [--only m01a,i03b]

Cost is the real OpenRouter figure (the API key's usage before and after), not an estimate. The run stops
before going over the budget. Cases that would go to a person (two agents disagree) are not sent anywhere:
they are counted as "a person would decide".
"""
import argparse
import json
import time
from pathlib import Path

import requests

from app import grader, llm, quiz as Q, waiting_room
from evals.cases import ANSWERS, FIXES, HUMAN_CHECKED, SOLUTIONS

OUT = Path(__file__).resolve().parent.parent / "static" / "evals.json"
SENT_TO_PERSON = []


def _usage() -> float:
    r = requests.get(f"{llm.BASE_URL}/key", headers=llm._headers(), timeout=20)
    r.raise_for_status()
    return float(r.json()["data"]["usage"])


def _no_mail(kind, reason, subject, problem, details, dedupe=""):
    SENT_TO_PERSON.append(kind)           # the eval never e-mails the owner
    return True


def _label(item_id: str) -> str:
    item = next(x for x in Q.BANK if x["id"] == item_id)
    r = item["ref"].split("/")
    return f"{'Matematică' if r[0] == 'matematica' else 'Informatică'} {r[1][3:].replace('_', ' ')} · {item['item']}"


def run_solution(case) -> dict:
    cid, item, variant, solution, (lo, hi), etype = case
    q = Q.new_quiz(item_id=item)
    before = len(SENT_TO_PERSON)
    t = time.time()
    res = Q.grade_solution(q["quiz_id"], solution)
    secs = time.time() - t
    out = {"id": cid, "kind": "solution", "label": _label(item), "variant": variant, "input": solution,
           "expected": [lo, hi], "expected_type": etype, "secs": round(secs, 1), "human": cid in HUMAN_CHECKED}
    if res.get("error") == "pending" or len(SENT_TO_PERSON) > before:
        out.update(result="person", got=None, ok=None)
        return out
    score = res["_log"]["score"] if res.get("stage") == "hint" else res.get("score")
    got_type = res.get("_etype", "") if score is not None and score < grader.PROBLEMS[item]["points"] else ""
    out.update(got=score, max=grader.PROBLEMS[item]["points"], got_type=got_type,
               ok=lo <= score <= hi, near=lo - 1 <= score <= hi + 1,
               type_ok=(got_type in etype.split("|")) if etype else None, result="graded")
    return out


def run_answer(case) -> dict:
    cid, item, variant, answer, right = case
    q = Q.new_quiz(item_id=item)
    before = len(SENT_TO_PERSON)
    t = time.time()
    res = Q.check_answer(q["quiz_id"], answer)
    secs = time.time() - t
    out = {"id": cid, "kind": "answer", "label": _label(item), "variant": variant, "input": answer,
           "expected": right, "secs": round(secs, 1), "human": cid in HUMAN_CHECKED,
           "how": res.get("method", "")}
    if res.get("pending") or len(SENT_TO_PERSON) > before:
        out.update(result="person", got=None, ok=None)
    else:
        out.update(result="graded", got=bool(res.get("correct")), ok=bool(res.get("correct")) == right)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=0.30)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = set(filter(None, a.only.split(",")))
    waiting_room.add = _no_mail
    start = _usage()
    jobs = [(run_solution, c) for c in SOLUTIONS] + [(run_answer, c) for c in ANSWERS]
    jobs = [j for j in jobs if not only or j[1][0] in only]
    results, stopped = [], ""
    for n, (fn, case) in enumerate(jobs, 1):
        if n % 5 == 1 and _usage() - start > a.budget * 0.9:
            stopped = f"stopped before the budget of ${a.budget:.2f}"
            break
        try:
            r = fn(case)
        except llm.LLMError as exc:
            r = {"id": case[0], "kind": "solution" if fn is run_solution else "answer", "result": "error",
                 "error": str(exc)[:120], "ok": False}
        results.append(r)
        print(f"{n:2}/{len(jobs)} {r['id']:5} {r.get('result'):7} got={r.get('got')!s:5} want={r.get('expected')} "
              f"ok={r.get('ok')} type={r.get('got_type', '')}/{r.get('expected_type', '')}", flush=True)
    time.sleep(3)                          # OpenRouter updates the key's usage a moment later
    cost = _usage() - start
    sol = [r for r in results if r["kind"] == "solution" and r["result"] == "graded"]
    ans = [r for r in results if r["kind"] == "answer" and r["result"] == "graded"]
    typed = [r for r in sol if r.get("type_ok") is not None]
    summary = {
        "date": time.strftime("%Y-%m-%d"), "model": llm.MODEL, "second_model": waiting_room.SECOND_MODEL,
        "cases": len(results), "stopped": stopped,
        "solutions": {"n": len(sol), "ok": sum(r["ok"] for r in sol), "near": sum(r["near"] for r in sol),
                      "type_n": len(typed), "type_ok": sum(r["type_ok"] for r in typed)},
        "answers": {"n": len(ans), "ok": sum(r["ok"] for r in ans)},
        "person": sum(1 for r in results if r["result"] == "person"),
        "errors": sum(1 for r in results if r["result"] == "error"),
        "cost": round(cost, 4), "cost_per_case": round(cost / max(1, len(results)), 5),
        "secs_per_case": round(sum(r.get("secs", 0) for r in results) / max(1, len(results)), 1),
        "human_checked": len(HUMAN_CHECKED),
    }
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() and only else None
    if old:                                # a partial rerun: keep the other cases from the last full run
        keep = {r["id"]: r for r in old["results"]}
        keep.update({r["id"]: r for r in results})
        results = list(keep.values())
        summary = old["summary"] | {"rerun": sorted(only), "rerun_cost": round(cost, 4)}
    data = {"summary": summary, "results": results, "fixes": FIXES}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
