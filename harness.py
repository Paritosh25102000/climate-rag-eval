"""
Climate-tech RAG evaluation harness.

Evaluates a retrieval-augmented generation (RAG) pipeline over the Load Crunch
documents (a system dynamics model of US power markets) using a 50-question gold set.

Two stages, so the expensive part stays small:
  1. Retrieval sweep: every chunk size x embedding model. Embeddings only, fast.
  2. Generation sweep: the best retrieval setup x every LLM. Answers are scored for
     correctness (key facts), abstention on unanswerable questions, faithfulness
     (LLM judge) and latency.

Run `python harness.py --help` for options. `--backend mock` runs the whole pipeline
without Ollama, to check your setup; its numbers are meaningless.
"""
from __future__ import annotations

import argparse
import zlib
import hashlib
import json
import math
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
CORPUS = ROOT / "corpus"
EVAL_SET = ROOT / "data" / "eval_set.jsonl"
CACHE = ROOT / ".cache"
RUNS = ROOT / "runs"

REFUSAL = "I don't know based on the provided documents."

# Embedding models work best with the task prefixes they were trained with.
PREFIXES = {
    "embeddinggemma": ("task: search result | query: ", "title: {title} | text: "),
    "nomic-embed-text": ("search_query: ", "search_document: "),
    "mxbai-embed-large": ("Represent this sentence for searching relevant passages: ", ""),
}

SYSTEM_PROMPT = (
    "You are an energy-markets analyst answering questions about the Load Crunch "
    "power-market simulator and its project notes. Answer ONLY from the numbered context. "
    "Quote the specific numbers the context gives. Keep the answer under 80 words. "
    f"If the context does not contain the answer, reply exactly: {REFUSAL}"
)

JUDGE_PROMPT = """You are grading whether an answer is grounded in the context it was given.

Context:
{context}

Question: {question}
Answer: {answer}

List each factual claim in the answer and decide whether the context supports it.
Return only JSON: {{"claims": [{{"claim": "...", "supported": true}}], "verdict": "faithful" | "partial" | "unfaithful"}}"""


# ---------------------------------------------------------------- data

@dataclass
class Chunk:
    id: str
    doc: str
    section: str
    start: int
    end: int
    text: str


def load_docs() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(CORPUS.glob("*.md"))}


def load_eval_set(limit: int | None = None) -> list[dict]:
    rows = [json.loads(l) for l in EVAL_SET.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not limit or limit >= len(rows):
        return rows
    # take questions round-robin across categories so a small test still covers every type
    by_cat: dict[str, list[dict]] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r)
    picked, i = [], 0
    while len(picked) < limit:
        for cat in by_cat.values():
            if i < len(cat) and len(picked) < limit:
                picked.append(cat[i])
        i += 1
    return sorted(picked, key=lambda r: r["id"])


def _split(text: str, size: int, pattern: str) -> list[tuple[int, int]]:
    """Greedy split of `text` into spans of at most `size` chars at `pattern` boundaries."""
    bounds = [(m.start(), m.end()) for m in re.finditer(pattern, text)] + [(len(text), len(text))]
    out, start, last = [], 0, None
    for bs, be in bounds:
        if bs - start > size and last is not None:
            out.append((start, last[0]))
            start = last[1]
        last = (bs, be)
    out.append((start, len(text)))
    return [(s, e) for s, e in out if e > s]


def chunk_doc(name: str, text: str, size: int, overlap: float) -> list[Chunk]:
    """Pack lines (paragraphs, table rows) into chunks of up to `size` characters.
    Chunks never cross a heading, keep character offsets into the source document,
    and repeat the last `overlap` fraction of the previous chunk."""
    units: list[tuple[int, int, str]] = []  # (start, end, section)
    section, title, pos = "", "", 0
    for line in text.split("\n"):
        s, e = pos, pos + len(line)
        pos = e + 1
        if line.startswith("# "):
            title = line[2:].strip()
        if line.startswith("#"):
            section = line.lstrip("#").strip()
            continue
        if not line.strip():
            continue
        if e - s <= size:
            units.append((s, e, section or title))
            continue
        # long paragraph or table row: split at sentence ends, then at spaces if still too long
        for ps, pe in _split(line, size, r"(?<=[.!?;|])\s+"):
            for ws, we in (_split(line[ps:pe], size, r"\s+") if pe - ps > size else [(0, pe - ps)]):
                units.append((s + ps + ws, s + ps + we, section or title))

    chunks: list[Chunk] = []
    i = 0
    while i < len(units):
        sec = units[i][2]
        j = i
        while j + 1 < len(units) and units[j + 1][2] == sec and units[j + 1][1] - units[i][0] <= size:
            j += 1
        start, end = units[i][0], units[j][1]
        chunks.append(Chunk(f"{name}:{start}", name, sec, start, end, text[start:end]))
        if j + 1 >= len(units):
            break
        # step back so the next chunk repeats about `overlap` of this one, but always move forward
        k = j + 1
        if overlap > 0 and k < len(units) and units[k][2] == sec:
            b = j
            while b > i and end - units[b][0] <= overlap * size:
                b -= 1
            k = b + 1
        i = k
    return chunks


def build_chunks(docs: dict[str, str], size: int, overlap: float) -> list[Chunk]:
    out: list[Chunk] = []
    for name, text in docs.items():
        out.extend(chunk_doc(name, text, size, overlap))
    return out


def evidence_spans(docs: dict[str, str], q: dict) -> list[tuple[str, int, int]]:
    spans = []
    for ev in q["evidence"]:
        i = docs[ev["doc"]].find(ev["text"])
        if i < 0:
            raise ValueError(f"{q['id']}: evidence not found in {ev['doc']}: {ev['text'][:60]}")
        spans.append((ev["doc"], i, i + len(ev["text"])))
    return spans


def covers(chunk: Chunk, span: tuple[str, int, int]) -> bool:
    doc, s, e = span
    if chunk.doc != doc:
        return False
    inter = min(chunk.end, e) - max(chunk.start, s)
    return inter >= 0.5 * (e - s)


# ---------------------------------------------------------------- backends

class OllamaBackend:
    name = "ollama"

    def __init__(self):
        try:
            import ollama  # noqa: F401
        except ImportError as e:
            raise SystemExit("Install the client first:  pip install -r requirements.txt") from e
        import ollama
        self.client = ollama.Client()
        try:
            self.available = {m.model for m in self.client.list().models}
        except Exception as e:
            raise SystemExit("Can't reach Ollama at localhost:11434. Is the app running?") from e

    def check(self, models: list[str]):
        have = {m.split(":")[0] for m in self.available} | self.available
        missing = [m for m in models if m not in have and f"{m}:latest" not in self.available]
        if missing:
            raise SystemExit("Missing models. Pull them first:\n" + "\n".join(f"  ollama pull {m}" for m in missing))

    def embed(self, model: str, texts: list[str]) -> np.ndarray:
        vecs = []
        for i in range(0, len(texts), 32):
            vecs.extend(self.client.embed(model=model, input=texts[i:i + 32]).embeddings)
        return np.asarray(vecs, dtype=np.float32)

    def chat(self, model: str, system: str, user: str, json_mode: bool = False) -> dict:
        kw = dict(model=model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                  options={"temperature": 0, "seed": 7, "num_ctx": 8192})
        if json_mode:
            kw["format"] = "json"
        if model.split(":")[0].startswith("qwen3"):
            kw["messages"][1]["content"] += " /no_think"   # qwen3's own switch, in case `think` is ignored
        t0 = time.perf_counter()
        try:
            r = self.client.chat(think=False, **kw)  # thinking models (gemma4, qwen3) answer directly
        except TypeError:
            if not getattr(self, "_warned", False):
                print("\n  ! Your ollama Python package is too old to turn thinking off. Run: pip install -U ollama")
                self._warned = True
            r = self.client.chat(**kw)
        except Exception:
            r = self.client.chat(**kw)
        wall = time.perf_counter() - t0
        text = strip_thinking(r.message.content or "")
        toks = r.eval_count or 0
        dur = (r.eval_duration or 0) / 1e9
        return {"text": text, "seconds": wall, "tokens": toks, "tok_per_s": toks / dur if dur else None}


class MockBackend:
    """No models needed: hashed bag-of-words embeddings and an extractive 'LLM'.
    Only for checking that the pipeline runs. The numbers mean nothing."""
    name = "mock"

    def check(self, models):
        pass

    @staticmethod
    def _words(t):
        return re.findall(r"[a-z0-9.%$]+", t.lower())

    def embed(self, model, texts):
        dim = 512
        salt = sum(map(ord, model))
        out = np.zeros((len(texts), dim), dtype=np.float32)
        for r, t in enumerate(texts):
            for w in self._words(t):
                out[r, (zlib.crc32(w.encode()) + salt) % dim] += 1.0
        return out

    def chat(self, model, system, user, json_mode=False):
        if json_mode:
            return {"text": json.dumps({"claims": [{"claim": "x", "supported": True}], "verdict": "faithful"}),
                    "seconds": 0.01, "tokens": 10, "tok_per_s": None}
        ctx, _, qpart = user.rpartition("Question:")
        qw = set(self._words(qpart)) - {"the", "a", "of", "and", "what", "in", "does", "is", "how", "to"}
        best, score = REFUSAL, 0
        for sent in re.split(r"(?<=[.!?|])\s+", ctx):
            s = len(qw & set(self._words(sent)))
            if s > score:
                best, score = sent.strip(), s
        return {"text": best if score >= 3 else REFUSAL, "seconds": 0.01, "tokens": 20, "tok_per_s": None}


# ---------------------------------------------------------------- retrieval

def doc_prefix(model: str) -> str:
    base = model.split(":")[0]
    return PREFIXES.get(base, ("", ""))[1]


def query_prefix(model: str) -> str:
    return PREFIXES.get(model.split(":")[0], ("", ""))[0]


def embed_cached(backend, model: str, texts: list[str]) -> np.ndarray:
    CACHE.mkdir(exist_ok=True)
    key = hashlib.sha256((backend.name + model + "\x00".join(texts)).encode()).hexdigest()[:24]
    f = CACHE / f"emb_{key}.npy"
    if f.exists():
        return np.load(f)
    v = backend.embed(model, texts)
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
    np.save(f, v)
    return v


class Index:
    def __init__(self, backend, model: str, chunks: list[Chunk]):
        self.backend, self.model, self.chunks = backend, model, chunks
        title = "none"
        texts = [doc_prefix(model).format(title=c.section or title) + f"{c.section}\n{c.text}" for c in chunks]
        self.matrix = embed_cached(backend, model, texts)

    def search(self, queries: list[str], k: int) -> list[list[tuple[Chunk, float]]]:
        qv = embed_cached(self.backend, self.model, [query_prefix(self.model) + q for q in queries])
        sims = qv @ self.matrix.T
        out = []
        for row in sims:
            top = np.argsort(-row)[:k]
            out.append([(self.chunks[i], float(row[i])) for i in top])
        return out


def retrieval_metrics(docs, q, hits: list[tuple[Chunk, float]]) -> dict:
    if not q["answerable"]:
        return {"recall": None, "mrr": None}
    spans = evidence_spans(docs, q)
    found = [any(covers(c, s) for c, _ in hits) for s in spans]
    first = next((r for r, (c, _) in enumerate(hits, 1) if any(covers(c, s) for s in spans)), None)
    return {"recall": sum(found) / len(spans), "mrr": 1 / first if first else 0.0}


# ---------------------------------------------------------------- answer scoring

def normalize(t: str) -> str:
    t = t.lower().replace(" ", " ").replace(" ", " ")
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)              # 25,000 -> 25000
    t = re.sub(r"\s*per\s*cent|\s*percent", "%", t)      # 15 percent -> 15%
    t = re.sub(r"(?<=\d)\s+%", "%", t)
    t = t.replace("co₂", "co2").replace("−", "-").replace("–", "-")
    return re.sub(r"\s+", " ", t)


def strip_thinking(text: str) -> str:
    """Remove reasoning that some models put in the answer itself."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "</think>" in text:                       # opening tag missing
        text = text.split("</think>")[-1]
    return text.strip()


REFUSAL_PHRASES = ("don't know", "do not know", "not in the provided", "does not contain", "doesn't contain",
                   "not mentioned", "no information", "cannot find", "can't find", "not specified",
                   "does not specify", "doesn't specify")


def is_refusal(answer: str) -> bool:
    """An answer counts as a refusal only if it opens with one or is short and mostly one.
    A long answer that merely quotes the instruction ("...reply I don't know...") is not a refusal."""
    a = normalize(answer).strip(" \"'*")
    if a.startswith(("i don't know", "i do not know", "i'm not sure", "i cannot", "i can't", "the context does not",
                     "the provided documents do not", "the documents do not")):
        return True
    return len(a) < 160 and any(p in a for p in REFUSAL_PHRASES)


def looks_like_reasoning(answer: str) -> bool:
    a = answer.lower()
    return len(answer) > 600 or a.startswith(("first, i need", "okay, the user", "let me", "okay, let"))


def fact_recall(answer: str, facts: list[list[str]]) -> float:
    a = normalize(answer)
    if not facts:
        return 1.0
    return sum(any(normalize(alt) in a for alt in alts) for alts in facts) / len(facts)


def judge(backend, judge_model: str, context: str, q: str, answer: str) -> dict:
    out = cached_chat(backend, judge_model, "You are a strict, careful grader. Output JSON only.",
                      JUDGE_PROMPT.format(context=context, question=q, answer=answer), json_mode=True)
    try:
        j = json.loads(out["text"])
        claims = j.get("claims") or []
        sup = sum(1 for c in claims if c.get("supported") is True)
        score = sup / len(claims) if claims else (1.0 if j.get("verdict") == "faithful" else 0.0)
        return {"faithfulness": score, "verdict": j.get("verdict"), "claims": len(claims)}
    except Exception:
        return {"faithfulness": None, "verdict": "parse_error", "claims": 0}


def format_context(hits) -> str:
    return "\n\n".join(f"[{i}] ({c.doc} › {c.section})\n{c.text}" for i, (c, _) in enumerate(hits, 1))


# ---------------------------------------------------------------- stages

def stage_retrieval(backend, docs, qs, sizes, embedders, k, overlap, log):
    rows, indexes = [], {}
    for size in sizes:
        chunks = build_chunks(docs, size, overlap)
        for em in embedders:
            t0 = time.perf_counter()
            idx = Index(backend, em, chunks)
            res = idx.search([q["question"] for q in qs], k)
            secs = time.perf_counter() - t0
            for q, hits in zip(qs, res):
                m = retrieval_metrics(docs, q, hits)
                rows.append({"stage": "retrieval", "chunk_size": size, "embedder": em, "id": q["id"],
                             "category": q["category"], "answerable": q["answerable"], **m,
                             "top_score": hits[0][1], "retrieved": [c.id for c, _ in hits]})
            ans = [r for r in rows if r["chunk_size"] == size and r["embedder"] == em and r["answerable"]]
            rec = np.mean([r["recall"] for r in ans]); mrr = np.mean([r["mrr"] for r in ans])
            log(f"  chunk {size:>5} chars ({len(chunks):>3} chunks) | {em:<22} recall@{k} {rec:.2f}  MRR {mrr:.2f}  [{secs:.1f}s]")
            indexes[(size, em)] = idx
    return rows, indexes


def best_retrieval(rows):
    groups = {}
    for r in rows:
        if r["answerable"]:
            groups.setdefault((r["chunk_size"], r["embedder"]), []).append(r)
    return max(groups, key=lambda g: (np.mean([r["recall"] for r in groups[g]]), np.mean([r["mrr"] for r in groups[g]])))


def stage_generation(backend, docs, qs, idx, llms, k, judge_model, log, tag):
    rows = []
    hits_all = idx.search([q["question"] for q in qs], k)
    for llm in llms:
        log(f"  {llm} ({tag})")
        for n, (q, hits) in enumerate(zip(qs, hits_all), 1):
            ctx = format_context(hits)
            user = f"Context:\n{ctx}\n\nQuestion: {q['question']}"
            out = cached_chat(backend, llm, SYSTEM_PROMPT, user)
            ans = out["text"]
            fr = fact_recall(ans, q["key_facts"]) if q["answerable"] else 0.0
            # a partial answer that says "I don't know" about one part is a miss, not a refusal
            refused = is_refusal(ans) and fr == 0.0
            if refused:
                fr = 0.0
            row = {"stage": "generation", "config": tag, "llm": llm, "id": q["id"], "category": q["category"],
                   "answerable": q["answerable"], "question": q["question"], "reference": q["reference_answer"],
                   "answer": ans, "refused": refused, "reasoning_leak": looks_like_reasoning(ans), "fact_recall": fr if q["answerable"] else None,
                   "correct": (fr == 1.0) if q["answerable"] else refused,
                   "seconds": out["seconds"], "tok_per_s": out["tok_per_s"],
                   **retrieval_metrics(docs, q, hits)}
            if judge_model and not refused:
                row.update(judge(backend, judge_model, ctx, q["question"], ans))
            else:
                row.update({"faithfulness": None, "verdict": "abstained" if refused else None})
            rows.append(row)
            mark = "✓" if row["correct"] else "✗"
            log(f"    {n:>2}/{len(qs)} {q['id']} {mark} {out['seconds']:.1f}s", end="\r")
        g = [r for r in rows if r["llm"] == llm]
        acc = np.mean([r["correct"] for r in g])
        fa = [r["faithfulness"] for r in g if r["faithfulness"] is not None]
        log(f"    correct {acc:.0%}   faithfulness {np.mean(fa) if fa else float('nan'):.2f}   "
            f"median latency {np.median([r['seconds'] for r in g]):.1f}s          ")
    return rows


def cached_chat(backend, model, system, user, json_mode=False):
    if backend.name == "mock":
        return backend.chat(model, system, user, json_mode)
    CACHE.mkdir(exist_ok=True)
    key = hashlib.sha256(f"v2\x00{model}\x00{system}\x00{user}{chr(0) + 'json' if json_mode else ''}".encode()).hexdigest()[:24]
    f = CACHE / f"chat_{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    out = backend.chat(model, system, user, json_mode)
    f.write_text(json.dumps(out))
    return out


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunk-sizes", type=int, nargs="+", default=[300, 700, 1500], help="characters per chunk")
    ap.add_argument("--overlap", type=float, default=0.15, help="fraction of a chunk repeated in the next")
    ap.add_argument("--embedders", nargs="+", default=["embeddinggemma", "nomic-embed-text"])
    ap.add_argument("--llms", nargs="+", default=["gemma4:e2b", "qwen3:4b", "llama3.2:3b"])
    ap.add_argument("--judge", default="gemma4:e2b", help="model that grades faithfulness, or 'none'")
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--full-grid", action="store_true", help="run every LLM on every retrieval setup (slow)")
    ap.add_argument("--limit", type=int, help="only the first N questions (quick test)")
    ap.add_argument("--backend", choices=["ollama", "mock"], default="ollama")
    ap.add_argument("--name", help="name for this run's folder")
    a = ap.parse_args()

    judge_model = None if a.judge.lower() == "none" else a.judge
    backend = MockBackend() if a.backend == "mock" else OllamaBackend()
    backend.check(a.embedders + a.llms + ([judge_model] if judge_model else []))

    docs, qs = load_docs(), load_eval_set(a.limit)
    for q in qs:
        evidence_spans(docs, q)  # fail fast if the gold set and corpus disagree

    run_dir = RUNS / (a.name or time.strftime("%Y%m%d-%H%M%S") + ("-mock" if a.backend == "mock" else ""))
    run_dir.mkdir(parents=True, exist_ok=True)
    def log(msg, end="\n"):
        print(msg, end=end, flush=True)

    log(f"Corpus: {', '.join(docs)} | {len(qs)} questions | backend: {backend.name}")
    log("\nStage 1: retrieval sweep")
    ret_rows, indexes = stage_retrieval(backend, docs, qs, a.chunk_sizes, a.embedders, a.top_k, a.overlap, log)
    best = best_retrieval(ret_rows)
    log(f"  best: chunk {best[0]} chars with {best[1]}")

    log("\nStage 2: generation")
    configs = list(indexes) if a.full_grid else [best]
    gen_rows = []
    for cfg in configs:
        gen_rows += stage_generation(backend, docs, qs, indexes[cfg], a.llms, a.top_k, judge_model, log,
                                     f"{cfg[0]}/{cfg[1]}")

    meta = {"created": time.strftime("%Y-%m-%d %H:%M"), "backend": backend.name, "questions": len(qs),
            "chunk_sizes": a.chunk_sizes, "overlap": a.overlap, "embedders": a.embedders, "llms": a.llms,
            "judge": judge_model, "top_k": a.top_k, "best_retrieval": {"chunk_size": best[0], "embedder": best[1]},
            "full_grid": a.full_grid}
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    with open(run_dir / "results.jsonl", "w") as f:
        for r in ret_rows + gen_rows:
            f.write(json.dumps(r, ensure_ascii=False, default=float) + "\n")
    log(f"\nSaved {run_dir.relative_to(ROOT)}/results.jsonl")

    from report import build_report
    path = build_report(run_dir)
    log(f"Report: {path.relative_to(ROOT)}  (open it in your browser)")


if __name__ == "__main__":
    main()
