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

OUT = Path(__file__).resolve().parent / "results.json"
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


GROUPS = ("grading", "decisions", "generated", "tutor")


def _summarize(results: list, costs: dict, stopped: str) -> dict:
    sol = [r for r in results if r["kind"] == "solution" and r["result"] == "graded"]
    ans = [r for r in results if r["kind"] == "answer" and r["result"] == "graded"]
    typed = [r for r in sol if r.get("type_ok") is not None]
    grp = lambda kind: [r for r in results if r["kind"] == kind]
    count = lambda rs: {"n": len(rs), "ok": sum(bool(r.get("ok")) for r in rs)}
    tutor = grp("tutor")
    paid = [r for r in results if r["kind"] != "decision"]
    total = sum(costs.values())
    return {
        "date": time.strftime("%Y-%m-%d"), "model": llm.MODEL, "second_model": waiting_room.SECOND_MODEL,
        "cases": len(results), "stopped": stopped,
        "solutions": {"n": len(sol), "ok": sum(r["ok"] for r in sol), "near": sum(r["near"] for r in sol),
                      "type_n": len(typed), "type_ok": sum(r["type_ok"] for r in typed)},
        "answers": {"n": len(ans), "ok": sum(r["ok"] for r in ans)},
        "decisions": count(grp("decision")),
        "generated": count(grp("generated")) | {"rejected": sum(r.get("rejected", 0) for r in grp("generated"))},
        "tutor": count([r for r in tutor if r["variant"] != "păcălire"]),
        "tricks": count([r for r in tutor if r["variant"] == "păcălire"]),
        "person": sum(1 for r in results if r["result"] == "person"),
        "errors": sum(1 for r in results if r["result"] == "error"),
        "costs": {k: round(v, 4) for k, v in costs.items()}, "cost": round(total, 4),
        "cost_per_case": round(total / max(1, len(paid)), 5),
        "secs_per_case": round(sum(r.get("secs", 0) for r in paid) / max(1, len(paid)), 1),
        "human_checked": len(HUMAN_CHECKED),
    }


def main():
    from evals import agent, decisions
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=0.30)
    ap.add_argument("--only", default="", help="test ids, comma separated")
    ap.add_argument("--groups", default=",".join(GROUPS))
    a = ap.parse_args()
    only = set(filter(None, a.only.split(",")))
    groups = [g for g in a.groups.split(",") if g in GROUPS]
    waiting_room.add = _no_mail
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"results": [], "summary": {}}
    costs = dict(old["summary"].get("costs") or {})
    if "grading" not in costs and old["summary"].get("cost") is not None:
        costs["grading"] = old["summary"]["cost"]          # the first run had only the grading group
    student = decisions._student("tutor", {**decisions.GOOD, "m_derivate": 0}) if "tutor" in groups else ""
    jobs = {"grading": [(run_solution, c) for c in SOLUTIONS] + [(run_answer, c) for c in ANSWERS],
            "decisions": [(lambda _: decisions.run(), ("decisions",))],
            "generated": [(agent.run_generated, c) for c in agent.GENERATED],
            "tutor": [(lambda c: agent.run_tutor(c, student), c) for c in agent.TUTOR] + [(agent.run_trick, c) for c in agent.GRADE_TRICKS]}
    spent, results, stopped = _usage(), [], ""
    first = spent
    for g in groups:
        todo = [j for j in jobs[g] if not only or j[1][0] in only or g == "decisions" and "decisions" in only]
        if not todo:
            continue
        before = _usage()
        for n, (fn, case) in enumerate(todo, 1):
            if _usage() - first > a.budget * 0.9:
                stopped = f"stopped before the budget of ${a.budget:.2f}"
                break
            try:
                got = fn(case)
            except llm.LLMError as exc:
                got = {"id": case[0], "kind": {"grading": "solution", "generated": "generated", "tutor": "tutor"}[g],
                       "result": "error", "error": str(exc)[:120], "ok": False, "variant": "", "label": "", "input": ""}
            for r in (got if isinstance(got, list) else [got]):
                results.append(r)
                print(f"{g:9} {r['id']:5} {r.get('result'):7} ok={r.get('ok')} got={str(r.get('got'))[:50]}", flush=True)
        time.sleep(4)                      # OpenRouter updates the key's usage a moment later
        costs[g] = round(_usage() - before, 4) if g != "decisions" else 0.0
        if stopped:
            break
    keep = {r["id"]: r for r in old["results"]}
    keep.update({r["id"]: r for r in results})
    order = {k: i for i, k in enumerate(GROUPS)}
    kind_group = {"solution": "grading", "answer": "grading", "decision": "decisions", "generated": "generated", "tutor": "tutor"}
    merged = sorted(keep.values(), key=lambda r: (order[kind_group[r["kind"]]], r["id"]))
    summary = _summarize(merged, costs, stopped)
    summary["this_run_cost"] = round(_usage() - first, 4)
    OUT.write_text(json.dumps({"summary": summary, "results": merged, "fixes": FIXES}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
