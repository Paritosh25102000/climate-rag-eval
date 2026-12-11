"""Build a self-contained HTML report from a run folder.

    python report.py runs/<run-name>
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import numpy as np


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def _ci(bools, z=1.96):
    """95% Wilson score interval for a proportion. Unlike a bootstrap, it stays honest
    at 0% or 100%: 10 out of 10 correct gives about 72%-100%, not 100%-100%."""
    n = len(bools)
    if n == 0:
        return (None, None)
    p = sum(bool(b) for b in bools) / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def summarize(rows, meta):
    ret = [r for r in rows if r["stage"] == "retrieval"]
    gen = [r for r in rows if r["stage"] == "generation"]

    retrieval = []
    for size in meta["chunk_sizes"]:
        for em in meta["embedders"]:
            g = [r for r in ret if r["chunk_size"] == size and r["embedder"] == em and r["answerable"]]
            if g:
                retrieval.append({"chunk_size": size, "embedder": em, "recall": _mean([r["recall"] for r in g]),
                                  "mrr": _mean([r["mrr"] for r in g]),
                                  "full_hit": _mean([r["recall"] == 1 for r in g])})

    models = []
    for cfg in dict.fromkeys(r["config"] for r in gen):
        for llm in meta["llms"]:
            g = [r for r in gen if r["llm"] == llm and r["config"] == cfg]
            if not g:
                continue
            ans = [r for r in g if r["answerable"]]
            una = [r for r in g if not r["answerable"]]
            correct = [r["correct"] for r in ans]
            lo, hi = _ci(correct)
            fails = {"retrieval": 0, "generation": 0, "hallucination": 0, "false_refusal": 0}
            for r in g:
                if r["correct"]:
                    continue
                if not r["answerable"]:
                    fails["hallucination"] += 1
                elif r["refused"]:
                    fails["false_refusal"] += 1
                elif (r.get("recall") or 0) < 1:
                    fails["retrieval"] += 1
                else:
                    fails["generation"] += 1
            cats = {}
            for c in dict.fromkeys(r["category"] for r in g):
                cats[c] = _mean([r["correct"] for r in g if r["category"] == c])
            models.append({
                "config": cfg, "llm": llm, "n": len(g),
                "correct": _mean(correct), "ci": [lo, hi],
                "fact_recall": _mean([r["fact_recall"] for r in ans]),
                "abstention": _mean([r["correct"] for r in una]),
                "false_refusal": _mean([r["refused"] for r in ans]),
                "faithfulness": _mean([r.get("faithfulness") for r in g]),
                "latency": float(np.median([r["seconds"] for r in g])),
                "tok_per_s": _mean([r.get("tok_per_s") for r in g]),
                "fails": fails, "by_category": cats,
            })
    return retrieval, models, gen


CSS = """
:root{color-scheme:light;--bg:#f6f7f9;--panel:#fff;--ink:#191919;--muted:#666;--line:#e3e6ea;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--warn:#b45309}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--bg:#111417;--panel:#191919;
--ink:#efefef;--muted:#9c9c9c;--line:#2b2f34;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--warn:#f0a050}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#111417;--panel:#191919;--ink:#efefef;--muted:#9c9c9c;--line:#2b2f34;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--warn:#f0a050}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,"Segoe UI",Inter,Helvetica,Arial,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}h2{font-size:18px;margin:34px 0 4px}
.lede{color:var(--muted);max-width:75ch;margin:0 0 18px}
.banner{border:1px solid var(--warn);color:var(--warn);border-radius:8px;padding:10px 14px;margin:0 0 18px;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:18px 0}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .l{font-size:13px;color:var(--muted)}.kpi .v{font-size:30px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.15}
.kpi .d{font-size:12.5px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
@media(max-width:860px){.grid{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;min-width:0}
.card h3{margin:0;font-size:15px}.card .sub{margin:2px 0 10px;font-size:12.5px;color:var(--muted)}
.box{position:relative;height:260px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}
thead th{color:var(--muted);font-weight:500;border-top:none}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
details{margin-top:8px}details.card{margin-top:10px}details.card summary{color:var(--ink);font-size:14px}summary{cursor:pointer;color:var(--muted);font-size:13px}
.tag{display:inline-block;font-size:11.5px;border:1px solid var(--line);border-radius:4px;padding:0 5px;color:var(--muted)}
.scroll{overflow-x:auto}.foot{color:var(--muted);font-size:12.5px;margin-top:30px;max-width:80ch}
"""


def pct(x, d=0):
    return "–" if x is None else f"{x * 100:.{d}f}%"


def build_report(run_dir: Path) -> Path:
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "meta.json").read_text())
    rows = [json.loads(l) for l in (run_dir / "results.jsonl").read_text().splitlines() if l.strip()]
    retrieval, models, gen = summarize(rows, meta)
    best = meta["best_retrieval"]
    best_cfg = f"{best['chunk_size']}/{best['embedder']}"
    main_models = [m for m in models if m["config"] == best_cfg]
    top = max(main_models, key=lambda m: (m["correct"] or 0, m["faithfulness"] or 0)) if main_models else None
    e = html.escape

    # summary csv
    with open(run_dir / "summary.csv", "w") as f:
        f.write("config,llm,correct,ci_low,ci_high,fact_recall,abstention,false_refusal,faithfulness,median_latency_s\n")
        for m in models:
            f.write(",".join(str(v) for v in [m["config"], m["llm"], m["correct"], *m["ci"], m["fact_recall"],
                                                m["abstention"], m["false_refusal"], m["faithfulness"], m["latency"]]) + "\n")

    data = {"retrieval": retrieval, "models": main_models, "embedders": meta["embedders"],
            "sizes": meta["chunk_sizes"], "llms": [m["llm"] for m in main_models], "k": meta["top_k"],
            "cats": list(dict.fromkeys(r["category"] for r in gen))}

    best_ret = next((r for r in retrieval if r["chunk_size"] == best["chunk_size"] and r["embedder"] == best["embedder"]), None)
    kpis = []
    if best_ret:
        kpis.append(("Retrieval recall@%d" % meta["top_k"], pct(best_ret["recall"]),
                     f"best setup: {best['chunk_size']}-char chunks, {best['embedder']}"))
    if top:
        kpis += [("Answers fully correct", pct(top["correct"]), f"{top['llm']} · 95% CI {pct(top['ci'][0])}–{pct(top['ci'][1])}"),
                 ("Abstains when it should", pct(top["abstention"]), "unanswerable questions, " + top["llm"]),
                 ("Faithfulness", pct(top["faithfulness"]), f"claims supported by context · judge {meta['judge'] or 'off'}")]
    kpi_html = "".join(f'<div class="kpi"><div class="l">{e(l)}</div><div class="v">{e(v)}</div><div class="d">{e(d)}</div></div>'
                       for l, v, d in kpis)

    ret_table = "".join(f"<tr><td class=n>{r['chunk_size']}</td><td>{e(r['embedder'])}</td><td class=n>{pct(r['recall'],1)}</td>"
                        f"<td class=n>{r['mrr']:.2f}</td><td class=n>{pct(r['full_hit'])}</td></tr>" for r in retrieval)
    tps = lambda m: "–" if m["tok_per_s"] is None else "%.0f" % m["tok_per_s"]
    model_table = "".join(
        f"<tr><td>{e(m['config'])}</td><td>{e(m['llm'])}</td><td class=n>{pct(m['correct'])} <span class=tag>{pct(m['ci'][0])}–{pct(m['ci'][1])}</span></td>"
        f"<td class=n>{pct(m['fact_recall'])}</td><td class=n>{pct(m['abstention'])}</td><td class=n>{pct(m['false_refusal'])}</td>"
        f"<td class=n>{pct(m['faithfulness'])}</td><td class=n>{m['latency']:.1f}s</td>"
        f"<td class=n>{tps(m)}</td></tr>"
        for m in models)
    fail_table = "".join(
        f"<tr><td>{e(m['llm'])}</td><td class=n>{m['fails']['retrieval']}</td><td class=n>{m['fails']['generation']}</td>"
        f"<td class=n>{m['fails']['false_refusal']}</td><td class=n>{m['fails']['hallucination']}</td></tr>" for m in main_models)

    misses = {}
    for r in gen:
        if r["config"] != best_cfg or r["correct"]:
            continue
        kind = ("hallucinated" if not r["answerable"] else "refused" if r["refused"]
                else "retrieval miss" if (r.get("recall") or 0) < 1 else "generation miss")
        misses.setdefault(r["llm"], []).append(
            f"<tr><td>{e(r['id'])} <span class=tag>{e(r['category'])}</span><br>{e(r['question'])}</td>"
            f"<td>{e(r['reference'])}</td><td>{e(r['answer'][:400])}</td><td><span class=tag>{kind}</span></td></tr>")
    order = sorted(misses, key=lambda l: l != (top["llm"] if top else None))
    miss_blocks = "".join(
        f'<details class="card"{" open" if i == 0 else ""}><summary><strong>{e(l)}</strong>: {len(misses[l])} wrong answers</summary>'
        f'<div class="scroll"><table><thead><tr><th>Question</th><th>Expected</th><th>Got</th><th>Cause</th></tr></thead>'
        f'<tbody>{"".join(misses[l])}</tbody></table></div></details>' for i, l in enumerate(order))
    miss_html = miss_blocks or "<p>No wrong answers.</p>"

    banner = ('<div class="banner">Mock backend: these numbers test the plumbing only and say nothing about real models.</div>'
              if meta["backend"] == "mock" else "")

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RAG evaluation: Load Crunch climate-tech corpus</title><style>{CSS}</style></head><body><div class="wrap">
<h1>How well does a local RAG pipeline answer power-market questions?</h1>
<p class="lede">{meta['questions']} gold questions about the Load Crunch simulator (US power markets, data center load, capacity prices, emissions)
were answered by local models through Ollama. Retrieval is scored against hand-marked evidence passages; answers against key facts,
abstention on questions the documents can't answer, and claim-level faithfulness. Run {e(meta['created'])}.</p>
{banner}
<div class="kpis">{kpi_html}</div>

<h2>1. Retrieval: chunk size and embedding model</h2>
<p class="lede">Recall@{meta['top_k']} is the share of gold evidence passages found in the top {meta['top_k']} chunks. Only answerable questions count.</p>
<div class="grid">
 <div class="card"><h3>Recall@{meta['top_k']} by chunk size</h3><p class="sub">Share of evidence retrieved; one bar per embedding model</p><div class="box"><canvas id="c-recall"></canvas></div></div>
 <div class="card"><h3>Mean reciprocal rank by chunk size</h3><p class="sub">1.0 means the first chunk always holds the evidence</p><div class="box"><canvas id="c-mrr"></canvas></div></div>
</div>
<details><summary>Table view</summary><div class="scroll"><table><thead><tr><th>Chunk size (chars)</th><th>Embedder</th><th>Recall@{meta['top_k']}</th><th>MRR</th><th>All evidence found</th></tr></thead><tbody>{ret_table}</tbody></table></div></details>

<h2>2. Generation: which local model answers best?</h2>
<p class="lede">All models use the best retrieval setup ({best['chunk_size']}-character chunks, {e(best['embedder'])}). With {meta['questions']} questions,
a difference smaller than the bracketed 95% intervals is noise.</p>
<div class="grid">
 <div class="card"><h3>Answer quality by model</h3><p class="sub">Correct = every key fact present; abstention = says "I don't know" on unanswerable questions</p><div class="box"><canvas id="c-quality"></canvas></div></div>
 <div class="card"><h3>Correct answers by question type</h3><p class="sub">Share fully correct within each category</p><div class="box"><canvas id="c-cats"></canvas></div></div>
 <div class="card"><h3>Why answers fail</h3><p class="sub">Count of wrong answers by cause (of {meta['questions']} questions)</p><div class="box"><canvas id="c-fails"></canvas></div></div>
 <div class="card"><h3>Median answer time</h3><p class="sub">Seconds per question on this machine, including retrieval context</p><div class="box"><canvas id="c-lat"></canvas></div></div>
</div>
<details><summary>Table view</summary><div class="scroll"><table><thead><tr><th>Retrieval</th><th>Model</th><th>Correct (95% CI)</th><th>Key-fact recall</th><th>Abstention</th><th>False refusals</th><th>Faithfulness</th><th>Median time</th><th>Tokens/s</th></tr></thead><tbody>{model_table}</tbody></table></div>
<table style="margin-top:12px"><thead><tr><th>Model</th><th>Retrieval miss</th><th>Generation miss</th><th>Refused but answerable</th><th>Hallucinated</th></tr></thead><tbody>{fail_table}</tbody></table></details>

<h2>3. Error analysis</h2>
<p class="lede">Every wrong answer at the best retrieval setup. A retrieval miss means the evidence never reached the model; a generation miss means it did and the model still got it wrong.</p>
{miss_html}

<p class="foot">Method notes. Correctness uses exact key-fact matching, so a right answer phrased unusually can be marked wrong; check the error table.
Faithfulness is graded by {e(meta['judge'] or 'no judge')}; a model judging its own answers tends to be lenient, so prefer a different or larger judge.
Corpus: the Load Crunch guide and project overview. Settings: overlap {meta['overlap']}, top-k {meta['top_k']}, temperature 0.</p>
</div>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.js"></script>
<script>
const D={json.dumps(data)};
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const charts=[];
function opts(pctAxis,stacked){{const ink=css('--muted'),grid=css('--line');return{{responsive:true,maintainAspectRatio:false,animation:false,
 interaction:{{mode:'index',intersect:false}},
 plugins:{{legend:{{position:'bottom',labels:{{color:ink,boxWidth:10,boxHeight:10}}}},tooltip:{{callbacks:{{label:c=>' '+c.dataset.label+': '+(pctAxis?c.parsed.y.toFixed(0)+'%':c.parsed.y)}}}}}},
 scales:{{x:{{stacked:!!stacked,ticks:{{color:ink}},grid:{{display:false}}}},y:{{stacked:!!stacked,beginAtZero:true,max:pctAxis?100:undefined,ticks:{{color:ink,callback:v=>pctAxis?v+'%':v}},grid:{{color:grid}}}}}}}}}}
const S=['--s1','--s2','--s3'];
const bar=(label,data,i)=>({{label,data,backgroundColor:css(S[i%3]),borderRadius:4,borderSkipped:'start',borderWidth:{{top:0,left:2,right:2,bottom:0}},borderColor:css('--panel'),maxBarThickness:46}});
const stackBar=(label,data,i)=>({{label,data,backgroundColor:css(S[i%3]),borderWidth:{{top:2,bottom:0,left:0,right:0}},borderColor:css('--panel'),maxBarThickness:56}});
function draw(){{
 charts.forEach(c=>c.destroy());charts.length=0;
 const sizes=D.sizes.map(s=>s+' chars');
 const pick=(em,f)=>D.sizes.map(s=>{{const r=D.retrieval.find(x=>x.chunk_size===s&&x.embedder===em);return r&&r[f]!=null?+(r[f]*100).toFixed(1):null}});
 charts.push(new Chart(document.getElementById('c-recall'),{{type:'bar',data:{{labels:sizes,datasets:D.embedders.map((em,i)=>bar(em,pick(em,'recall'),i))}},options:opts(true)}}));
 const mo=opts(false);mo.scales.y.max=1;mo.plugins.tooltip.callbacks.label=c=>' '+c.dataset.label+': '+c.parsed.y.toFixed(2);
 charts.push(new Chart(document.getElementById('c-mrr'),{{type:'bar',data:{{labels:sizes,datasets:D.embedders.map((em,i)=>bar(em,D.sizes.map(s=>{{const r=D.retrieval.find(x=>x.chunk_size===s&&x.embedder===em);return r?+r.mrr.toFixed(3):null}}),i))}},options:mo}}));
 const M=D.models;const p=v=>v==null?null:+(v*100).toFixed(1);
 charts.push(new Chart(document.getElementById('c-quality'),{{type:'bar',data:{{labels:['Correct','Key-fact recall','Abstention','Faithfulness'],
  datasets:M.map((m,i)=>bar(m.llm,[p(m.correct),p(m.fact_recall),p(m.abstention),p(m.faithfulness)],i))}},options:opts(true)}}));
 charts.push(new Chart(document.getElementById('c-cats'),{{type:'bar',data:{{labels:D.cats.map(c=>c.replace('_',' ')),
  datasets:M.map((m,i)=>bar(m.llm,D.cats.map(c=>p(m.by_category[c])),i))}},options:opts(true)}}));
 const fk=[['retrieval','Retrieval miss'],['generation','Generation miss'],['false_refusal','Refused but answerable'],['hallucination','Hallucinated']];
 const fo=opts(false,true);
 charts.push(new Chart(document.getElementById('c-fails'),{{type:'bar',data:{{labels:M.map(m=>m.llm),
  datasets:fk.map(([k,l],i)=>{{const d=stackBar(l,M.map(m=>m.fails[k]),i);if(i===3){{d.backgroundColor=css('--s4')}}return d}})}},options:fo}}));
 const lo=opts(false);lo.plugins.legend.display=false;lo.plugins.tooltip.callbacks.label=c=>' '+c.parsed.y.toFixed(1)+' s';lo.scales.y.ticks.callback=v=>v+'s';
 charts.push(new Chart(document.getElementById('c-lat'),{{type:'bar',data:{{labels:M.map(m=>m.llm),datasets:[bar('Median seconds',M.map(m=>+m.latency.toFixed(2)),0)]}},options:lo}}));
}}
if(window.Chart){{draw();matchMedia('(prefers-color-scheme: dark)').addEventListener('change',draw);}}
</script></body></html>"""
    out = run_dir / "report.html"
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        runs = sorted((Path(__file__).parent / "runs").glob("*/meta.json"))
        if not runs:
            sys.exit("usage: python report.py runs/<run-name>")
        target = runs[-1].parent
    else:
        target = Path(sys.argv[1])
    print(build_report(target))
