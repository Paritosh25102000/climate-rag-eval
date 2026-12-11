"""Re-score a finished run against the current gold set, without calling any model.

Use it after editing data/eval_set.jsonl or the scoring rules: it reads the saved
answers in runs/<run>/results.jsonl, recomputes correctness and refusals, keeps the
saved retrieval results and faithfulness grades, and writes a new run folder + report.

    python rescore.py runs/baseline                 # writes runs/baseline-rescored/
    python rescore.py runs/baseline baseline-v1.1   # or name the new folder
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from harness import RUNS, fact_recall, is_refusal, load_eval_set
from report import build_report


def rescore(src: Path, name: str | None = None) -> Path:
    src = Path(src)
    if not (src / "results.jsonl").exists():
        sys.exit(f"No results.jsonl in {src}")
    dst = RUNS / (name or src.name + "-rescored")
    if dst.resolve() == src.resolve():
        sys.exit("Choose a different name for the new folder, so the original run is kept.")
    dst.mkdir(parents=True, exist_ok=True)

    gold = {q["id"]: q for q in load_eval_set()}
    rows = [json.loads(l) for l in (src / "results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    changed = []
    for r in rows:
        if r["stage"] != "generation":
            continue
        q = gold[r["id"]]
        before = r["correct"]
        fr = fact_recall(r["answer"], q["key_facts"]) if q["answerable"] else 0.0
        refused = is_refusal(r["answer"]) and fr == 0.0
        if refused:
            fr = 0.0
        if r.get("refused") and not refused and r.get("faithfulness") is None:
            r["verdict"] = "not graded (was scored as a refusal)"
        r.update({"refused": refused, "fact_recall": fr if q["answerable"] else None,
                  "correct": (fr == 1.0) if q["answerable"] else refused,
                  "reference": q["reference_answer"]})
        if r["correct"] != before:
            changed.append((r["llm"], r["id"], before, r["correct"]))

    with open(dst / "results.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta = json.loads((src / "meta.json").read_text())
    meta["rescored_from"] = src.name
    (dst / "meta.json").write_text(json.dumps(meta, indent=2))

    print(f"Re-scored {src.name} -> {dst.name}. {len(changed)} answers changed:")
    for llm, qid, b, a in sorted(changed):
        print(f"  {llm:<14} {qid}  {'correct' if b else 'wrong'} -> {'correct' if a else 'wrong'}")
    for llm in meta["llms"]:
        g = [r for r in rows if r["stage"] == "generation" and r["llm"] == llm and r["answerable"]]
        if g:
            print(f"  {llm:<14} now {sum(r['correct'] for r in g)}/{len(g)} answerable questions correct")
    path = build_report(dst)
    print(f"Report: {path}")
    return dst


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    rescore(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
