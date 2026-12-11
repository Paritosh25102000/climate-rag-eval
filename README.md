# Climate-tech RAG evaluation harness

How well does a fully local RAG pipeline answer technical questions about US power markets? This project measures it.

The knowledge base is the documentation for **Load Crunch**, a system dynamics simulator of a PJM-sized grid region (data center load growth, capacity prices, interconnection queues, household bills, emissions and politics, 2025–2045). A 50-question gold set with hand-marked evidence lets you score every stage of the pipeline separately and compare chunk sizes, embedding models and LLMs, all running on your Mac through Ollama.

## Results (baseline, gold set v1.1)

All models on a MacBook through Ollama, 700-character chunks, embeddinggemma, top-4. Full report: [`results/baseline-v1.1/report.html`](results/baseline-v1.1/report.html). Write-up: [paritosh25102000.github.io/rag-eval](https://paritosh25102000.github.io/rag-eval).

| Model | Correct (of 44) | 95% interval | Declined unanswerable | Median time |
|---|---|---|---|---|
| gemma4:e2b | 39 (89%) | 76–95% | 6/6 | 0.7 s |
| qwen3:4b (thinking) | 41 (93%) | 82–98% | 6/6 | 26.2 s |
| llama3.2:3b | 37 (84%) | 71–92% | 6/6 | 2.6 s |

Retrieval recall@4 was 98% at 700-character chunks with embeddinggemma, against 86–91% for other setups. Every remaining error was a generation miss: adjacent table rows confused, the wrong item picked from a long list, "how" answered instead of "why", or two facts not combined.

## What's in the folder

```
corpus/
  load_crunch_guide.md              the 23-page model guide, cleaned from PDF (tables rebuilt as markdown)
  load_crunch_project_overview.md   the variable atlas, causal chains and simulator history
data/
  eval_set.jsonl                    50 questions: answer, key facts, evidence passages, category
harness.py                          chunking, embedding, retrieval, generation, scoring
rescore.py                          re-scores a saved run against the current gold set
results/baseline-v1.1/report.html   the baseline results
report.py                           builds runs/<name>/report.html with charts and error analysis
requirements.txt
```

The 50 questions are split by type, because each type fails for a different reason:

| Category | Count | Tests | Example |
|---|---|---|---|
| lookup | 14 | finding one fact | What capacity credit does nuclear receive? |
| numeric | 6 | numbers, small calculations | At a 15% forward margin, what is the capacity price in $/MW-day? (needs 0.8 × $464) |
| mechanism | 11 | causal explanations | Why does the default run dip to about 12% in 2028? |
| scenario | 5 | reading the scenario table | 2035 bill in "Shield households" vs "Current path"? |
| multi_hop | 8 | combining passages or documents | Compare gas and storage capital costs and financing terms |
| unanswerable | 6 | saying "I don't know" | What price did PJM's last real capacity auction clear at? |

## Quick start

```bash
cd climate-rag-eval
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Check the plumbing without any models (takes about a second; the numbers are meaningless)
python harness.py --backend mock

# 2. Pull the models (you already have gemma4:e2b and embeddinggemma)
ollama pull nomic-embed-text
ollama pull qwen3:4b
ollama pull llama3.2:3b

# 3. Quick real run on 12 questions (spread across all six question types)
python harness.py --limit 12 --name smoke-test

# 4. Full run
python harness.py --name baseline
open runs/baseline/report.html
```

A full run makes about 150 answers plus about 130 judge calls. On an M-series Mac with these small models, expect roughly 15–30 minutes. Every embedding and answer is cached in `.cache/`, so if you stop and rerun, it picks up where it left off, and reruns that only change the report are instant.

## How it works

**Stage 1, retrieval sweep (fast).** For each chunk size × embedding model, the harness chunks the corpus, embeds it and retrieves the top-k chunks for every question. It scores:

- **Recall@k**: the share of gold evidence passages that appear in the top k chunks. A chunk counts if it covers at least half of an evidence passage.
- **MRR** (mean reciprocal rank): 1.0 if the first chunk always holds the evidence, 0.5 if it's usually second, and so on.

**Stage 2, generation (slow).** The best retrieval setup feeds every LLM. Each answer is scored on:

- **Correct**: every key fact is present (for example "15%", or both "85%" and "62%"). This is deterministic and needs no judge.
- **Key-fact recall**: partial credit, the share of key facts present.
- **Abstention**: on unanswerable questions, did the model say "I don't know based on the provided documents"?
- **False refusals**: did it say "I don't know" when the answer was in the context?
- **Faithfulness**: an LLM judge lists each claim in the answer and checks it against the retrieved context (the RAGAS idea, kept simple).
- **Latency** and tokens per second.

Every wrong answer is then labeled by cause:

- **retrieval miss**: the evidence never reached the model; fix chunking or embeddings.
- **generation miss**: the evidence was there and the model still got it wrong; fix the prompt or the model.
- **refused but answerable**, or **hallucinated** on a question it should have declined.

This split is the most useful part of the report, because it tells you *where* to spend effort.

## Options

```bash
python harness.py --chunk-sizes 200 400 800 1600       # characters per chunk
python harness.py --embedders embeddinggemma nomic-embed-text mxbai-embed-large
python harness.py --llms gemma4:e2b qwen3:4b llama3.2:3b
python harness.py --judge qwen3:8b                     # a different, larger judge is better
python harness.py --judge none                         # skip faithfulness (much faster)
python harness.py --top-k 6
python harness.py --full-grid                          # every LLM on every retrieval setup (slow)
python report.py runs/baseline                         # rebuild a report
python rescore.py runs/baseline baseline-v1.1          # re-score saved answers after editing the gold set (no model calls)
```

Embedding models get the task prefixes they were trained with (`embeddinggemma` uses "task: search result | query:", `nomic-embed-text` uses "search_query:"). Leaving them out is a common, silent cause of weak retrieval, and toggling them makes a good experiment.

## Experiments worth running (each one is a portfolio bullet)

1. **Chunk size.** Small chunks are precise but can split a table from its header; large chunks carry context but dilute similarity. Find the sweet spot for this corpus.
2. **Embedding model.** `embeddinggemma` vs `nomic-embed-text` vs `mxbai-embed-large`.
3. **Top-k.** Does showing the model 8 chunks instead of 4 raise recall without lowering correctness?
4. **Model size.** Add `qwen3:8b` or `gemma3:12b` if your RAM allows. Is the accuracy gain worth the latency?
5. **Judge bias.** Grade the same answers with two different judges. How often do they disagree? A model grading its own answers tends to be lenient.
6. **Prompting.** Edit `SYSTEM_PROMPT` in `harness.py` (for example, ask for citations like [1]) and compare the runs.
7. **Parsing quality.** Swap in a raw `pdftotext` dump of the guide, where tables are broken into one cell per line, and measure how much the table cleanup was worth.
8. **Hybrid retrieval.** Add BM25 keyword search alongside the vectors. Numbers like "$464" or "2.6 GW" are things keyword search finds well.

## Honest caveats (put these in your write-up)

- **50 questions is small.** The report shows 95% bootstrap intervals, usually about ±12 points. Two models within that range are a tie.
- **Key-fact matching is strict.** "Twelve percent" won't match "12%". Read the error table before claiming a model is wrong.
- **LLM judges are noisy.** Treat faithfulness as a signal, not ground truth, and spot-check 10 judgments by hand.
- **The gold set was revised once, after the baseline run (v1.1).** Four questions (q18, q24, q25, q35) marked correct answers wrong: the matcher was too literal, or the source document itself rounds a figure two ways. Each revised question has a `revision` field explaining why. Loosen a question only when the model's answer is genuinely right. Loosening it because a model got it wrong quietly tunes the test to the models.
- **The gold set was written by one person** from the same documents it tests. Adding questions written by someone else would make it stronger.

## Writing it up

A strong portfolio post follows this structure:

1. **Problem**: "Energy analysts want to query dense model documentation. Can a fully local, private RAG system answer accurately, and when does it fail?"
2. **Setup**: corpus, the 50-question gold set and its categories, models, hardware.
3. **Results**: the recall chart, the model-quality chart and the failure-cause chart, each with a one-sentence takeaway.
4. **What I changed and why**: one or two experiments with before-and-after numbers (for example, "Rebuilding PDF tables raised recall@4 from X to Y").
5. **Limits and next steps.**

Domain knowledge plus measured engineering is the combination that stands out for climate-tech AI roles.
